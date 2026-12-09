import uuid
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.job import Job
from app.services.rag.embeddings import cosine_similarity
from app.services.rag.models import DocumentChunk, RetrievalConfidence


class VectorStore:
    """Authorization-aware vector store indexing and querying chunks strictly scoped to authenticated users."""

    def __init__(self) -> None:
        # In-memory fast cache keyed by user_id -> dict[source_id, list[DocumentChunk]]
        self._user_cache: dict[uuid.UUID, dict[str, list[DocumentChunk]]] = {}

    def index_chunks(self, user_id: uuid.UUID, source_id: str, chunks: Sequence[DocumentChunk]) -> None:
        """Store chunk embeddings in user-scoped cache."""
        if user_id not in self._user_cache:
            self._user_cache[user_id] = {}
        self._user_cache[user_id][source_id] = list(chunks)

    def remove_source(self, user_id: uuid.UUID, source_id: str) -> None:
        """Remove source chunks from user cache."""
        if user_id in self._user_cache and source_id in self._user_cache[user_id]:
            del self._user_cache[user_id][source_id]

    async def load_user_chunks_from_db(self, user_id: uuid.UUID, db: AsyncSession) -> list[DocumentChunk]:
        """Load all chunks for a specific user from persisted Job records."""
        stmt = select(Job).where(Job.user_id == user_id)
        result = await db.execute(stmt)
        jobs = result.scalars().all()

        user_chunks: list[DocumentChunk] = []
        if user_id not in self._user_cache:
            self._user_cache[user_id] = {}

        for job in jobs:
            parsed = job.parsed_requirements or {}
            rag_data = parsed.get("rag", {})
            raw_chunks = rag_data.get("chunks", [])
            source_id = str(job.id)

            loaded_chunks = [DocumentChunk.from_dict(c) for c in raw_chunks]
            self._user_cache[user_id][source_id] = loaded_chunks
            user_chunks.extend(loaded_chunks)

        return user_chunks

    async def search(
        self,
        user_id: uuid.UUID,
        query_vector: Sequence[float],
        db: AsyncSession | None = None,
        top_k: int = 4,
        min_relevance_threshold: float = 0.25,
        source_id: str | None = None,
    ) -> tuple[list[tuple[DocumentChunk, float]], RetrievalConfidence]:
        """Search user-scoped chunks by semantic similarity against query vector.
        
        Guarantees strict candidate data isolation: Candidate A's query NEVER accesses Candidate B's chunks.
        """
        # Ensure user chunks are loaded if cache is empty and db session is provided
        if user_id not in self._user_cache and db is not None:
            await self.load_user_chunks_from_db(user_id, db)

        user_sources = self._user_cache.get(user_id, {})
        candidate_chunks: list[DocumentChunk] = []

        if source_id:
            candidate_chunks = user_sources.get(source_id, [])
        else:
            for source_chunk_list in user_sources.values():
                candidate_chunks.extend(source_chunk_list)

        if not candidate_chunks:
            return [], RetrievalConfidence.INSUFFICIENT_CONTEXT

        # Compute cosine similarity for each chunk
        scored_chunks: list[tuple[DocumentChunk, float]] = []
        for chunk in candidate_chunks:
            if not chunk.embedding:
                continue
            sim = cosine_similarity(query_vector, chunk.embedding)
            if sim >= min_relevance_threshold:
                scored_chunks.append((chunk, sim))

        # Sort descending by relevance score
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        top_chunks = scored_chunks[:top_k]

        if not top_chunks:
            return [], RetrievalConfidence.INSUFFICIENT_CONTEXT

        best_score = top_chunks[0][1]
        if best_score >= 0.45 and len(top_chunks) >= 2:
            confidence = RetrievalConfidence.HIGH
        elif best_score >= 0.28:
            confidence = RetrievalConfidence.MEDIUM
        else:
            confidence = RetrievalConfidence.LOW

        return top_chunks, confidence
