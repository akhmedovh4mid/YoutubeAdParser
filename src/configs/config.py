from pathlib import Path

# Конфигурация путей
VENV_PATH = Path(".venv")
MAIN_SCRIPT_PATH = Path("main.py")
REQUIREMENTS_PATH = Path("requirements.txt")

# Конфигурация логирования
LOGS_DIR = Path("logs")
LOG_FILE = LOGS_DIR / "youtube_parser.log"

# 
CONFIG_DIR = Path("configs")
API_FILE = CONFIG_DIR / "api.json"
SCHEDULE_FILE = CONFIG_DIR / "schedule.json"

