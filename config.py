# config.py
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/retail.db")

# App settings
DEBUG = os.getenv("DEBUG", "True") == "True"
APP_NAME = "ABFRL AI Assistant"
SESSION_TIMEOUT_HOURS = 24
MAX_CONVERSATION_HISTORY = 20

print(f"✅ Config loaded. Database: {DATABASE_URL}")
