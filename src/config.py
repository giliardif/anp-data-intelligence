"""Load local configuration before consumers read environment variables."""
from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)


def database_url():
    """Select the PostgreSQL driver included in requirements explicitly."""
    url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/anp_pipeline")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url
