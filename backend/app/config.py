import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(
    dotenv_path=ENV_FILE,
    override=False,
    interpolate=False,
)


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if value is None or not value.strip():
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            "Check your .env file."
        )

    return value


DB_HOST = os.getenv("INSPECTION_DB_HOST", "127.0.0.1")

DB_PORT = int(os.getenv("INSPECTION_DB_PORT", "5432"))

DB_NAME = os.getenv(
    "INSPECTION_DB_NAME",
    "sheet_metal_inspection",
)

DB_USER = os.getenv(
    "INSPECTION_DB_USER",
    "inspection_app",
)

DB_PASSWORD = get_required_env(
    "INSPECTION_DB_PASSWORD"
)


# Image upload settings
MAX_UPLOAD_BYTES = 10_000_000

ALLOWED_IMAGE_FORMATS = {
    ".bmp": "BMP",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
}

# Local inspection storage
STORAGE_ROOT = PROJECT_ROOT / "storage"

INSPECTION_STORAGE_DIR = STORAGE_ROOT / "inspections"


# Active detector version
MODEL_VERSION = "epoch26_edge_weight_3"

# Frontend / CORS configuration
_raw_cors = os.getenv(
    "CORS_ORIGINS",
    "http://127.0.0.1:5173,http://localhost:5173",
)
CORS_ORIGINS = [
    origin.strip()
    for origin in _raw_cors.split(",")
    if origin.strip()
]

# OpenAI configuration (optional; detection works without it)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()
OPENAI_EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small",
).strip()

# SOP knowledge base directory
SOP_DIR = PROJECT_ROOT / "sops"

# Auth configuration
AUTH_SECRET_KEY = os.getenv(
    "AUTH_SECRET_KEY",
    "dev-only-insecure-surfaceiq-secret-change-in-env",
).strip()
AUTH_TOKEN_TTL_SECONDS = int(os.getenv("AUTH_TOKEN_TTL_SECONDS", "86400"))