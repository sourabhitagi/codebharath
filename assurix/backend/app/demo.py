"""Local presentation entry point. The normal app.main entry keeps policy time."""
import os

from . import config

if "DEMO_APPROVAL_SECONDS" not in os.environ:
    config.DEMO_APPROVAL_SECONDS = 30
if config.DEMO_APPROVAL_SECONDS > 0 and "ESCALATION_SCAN_SECONDS" not in os.environ:
    config.ESCALATION_SCAN_SECONDS = 0.25
if "TOOLS_BASE_URL" not in os.environ:
    config.TOOLS_BASE_URL = "http://127.0.0.1:9000"

from .main import app as app
