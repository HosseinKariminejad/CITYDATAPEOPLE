from pathlib import Path

APP_NAME = "CITYDATAPEOPLE"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
BACKUP_DIR = BASE_DIR / "backups"
LOG_DIR = BASE_DIR / "logs"
DB_PATH = DATA_DIR / "citydata.db"
AUTH_PATH = DATA_DIR / "auth.json"

for folder in (DATA_DIR, BACKUP_DIR, LOG_DIR):
    folder.mkdir(parents=True, exist_ok=True)
