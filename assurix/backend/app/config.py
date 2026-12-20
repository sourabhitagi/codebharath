import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATABASE_URL = make_url(os.getenv("DATABASE_URL", "sqlite:///assurix.db"))
if DATABASE_URL.database and DATABASE_URL.database != ":memory:":
    DATABASE_URL = DATABASE_URL.set(database=str(ROOT / DATABASE_URL.database))
DATA_DIR = (ROOT / os.getenv("DATA_DIR", "../data/ps2_mock_company")).resolve()
TOOLS_BASE_URL = os.getenv("TOOLS_BASE_URL", "http://localhost:9000").rstrip("/")
TOOLS_TIMEOUT_SECONDS = float(os.getenv("TOOLS_TIMEOUT_SECONDS", "5"))
LLM_API_KEY = os.getenv("LLM_API_KEY")
DEMO_NOW = date.fromisoformat(os.environ["DEMO_NOW"]) if os.getenv("DEMO_NOW") else None
# Demo deadline: approvals escalate automatically after this many seconds.
# Default 30s for the hackathon demo; set 0 to use the P-06 policy hours.
DEMO_APPROVAL_SECONDS = float(os.getenv("DEMO_APPROVAL_SECONDS", "0"))
ESCALATION_SCAN_SECONDS = float(os.getenv("ESCALATION_SCAN_SECONDS", "2"))
