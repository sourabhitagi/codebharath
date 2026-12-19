"""Read-only policy examples against the configured database."""
from pathlib import Path
import sys
from datetime import date

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import SessionLocal
from app.services.policy_engine import PolicyInput, evaluate_policy
from app.services.reference_data import load


def main():
    with SessionLocal() as session:
        ref = load(session)
    for label, inp in [
        ("R001 example", PolicyInput(70000, "TechNova Systems", requester_id="E01",
                                     department="Engineering", item="laptop", as_of=date(2026, 12, 20))),
        ("Budget exception", PolicyInput(620000, "TechNova Systems", quote_count=2,
                                         department="Engineering")),
    ]:
        print(label, evaluate_policy(inp, ref).model_dump_json(indent=2))


if __name__ == "__main__":
    main()