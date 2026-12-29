"""Settings every file shares: the key, the model, the prices and the folders."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY", "")
MODEL_NAME = "gemini-3.5-flash-lite"


PRICES_USD_PER_MILLION = {
    "gemini-3.5-flash-lite": {"input": 0.30, "output": 2.50},
    "gemini-3.6-flash": {"input": 0.75, "output": 3.75},
}

PROJECT_ROOT = next(
    folder for folder in Path(__file__).resolve().parents if (folder / "shoplite").is_dir()
)
SHOPLITE_REPO = PROJECT_ROOT / "shoplite"
WORK_ROOT = PROJECT_ROOT / ".work"
RUNS_DIR = PROJECT_ROOT / "runs"

RETRY_STATUS_CODES = [408, 500, 502, 503, 504]
RETRY_ATTEMPTS = 3
REQUEST_TIMEOUT_S = 60
MAX_RATE_LIMIT_WAIT_S = 60
MAX_OUTPUT_TOKENS = 4096