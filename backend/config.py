"""
Configuration settings for Ecliptic photo gallery.
"""

from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
DATA_DIR = BASE_DIR / "data"
FRONTEND_DIR = BASE_DIR / "frontend"

# Ensure directories exist
UPLOADS_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

# Database settings
SQLITE_DB_PATH = DATA_DIR / "photos.db"
CHROMA_PERSIST_DIR = DATA_DIR / "chroma"

# CLIP model settings
# Using the ViT-B/32 model - good balance of speed and quality
# Other options: "clip-ViT-L-14" (better but slower), "clip-ViT-B-16"
CLIP_MODEL_NAME = "clip-ViT-B-32"

# Upload settings
MAX_UPLOAD_SIZE_MB = 50
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff"}

# Server settings
HOST = "127.0.0.1"
PORT = 8000

# Search settings
DEFAULT_SEARCH_LIMIT = 20
MAX_SEARCH_LIMIT = 100
