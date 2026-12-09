from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_alembic_configuration_and_migration_discovery():
    """Verify that Alembic discovers the initial schema migration cleanly."""
    ini_path = Path(__file__).parent.parent / "alembic.ini"
    assert ini_path.exists(), "alembic.ini not found"

    alembic_cfg = Config(str(ini_path))
    script = ScriptDirectory.from_config(alembic_cfg)

    # Verify head revision
    heads = script.get_heads()
    assert len(heads) == 1
    assert heads[0] == "0002_add_last_login_at"

    # Verify initial migration script details
    initial_rev = script.get_revision("0001_initial_schema")
    assert initial_rev is not None
    assert initial_rev.down_revision is None
    assert "Initial schema" in initial_rev.doc

    # Verify latest migration script details
    head_rev = script.get_revision("0002_add_last_login_at")
    assert head_rev is not None
    assert head_rev.down_revision == "0001_initial_schema"
    assert "Add last_login_at" in head_rev.doc
