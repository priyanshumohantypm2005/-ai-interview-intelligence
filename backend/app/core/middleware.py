import re
import uuid
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

REQUEST_ID_HEADER = "X-Request-ID"
SAFE_ID_REGEX = re.compile(r"^[a-zA-Z0-9_-]{8,64}$")


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware attaching a traceable X-Request-ID header to every request/response cycle."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        incoming_id = request.headers.get(REQUEST_ID_HEADER)

        if incoming_id and SAFE_ID_REGEX.match(incoming_id):
            request_id = incoming_id
        else:
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        response: Response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response
