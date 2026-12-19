# Vikas's work — ASSURIX (CodeBharat 2026, PS2, Team CB26-009)

Per the Architecture & Workflow Blueprint (section 2), Vikas owns:
**workflow design, trap rules, analytics + tests**, and the `tests/` folder.
This folder is that work, complete and runnable on its own.

## What's here

| Path | What it is |
|---|---|
| `docs/workflow-design.md` | Step order, owners, SLA, branches, state machine |
| `docs/trap-rules.md` | Split / self-approval / duplicate / vendor / bypass rules + alert contract |
| `docs/analytics-findings.md` | Bottleneck numbers from 300 past cases (verified by calculation) |
| `tests/reference_rules.py` | Executable specification: P-01/P-02/P-03/P-04, traps, sandbox, state machine (pure, no DB/LLM) |
| `tests/test_policies.py` | Approval tiers, quotes, vendor gate, budget, sandbox, transitions |
| `tests/test_traps.py` | R009+R010 split, self-approval, bypass text, R031 follow-up, inbox fixtures |
| `tests/test_analytics.py` | 98.7% waiting, Finance 61.8h / 58.3% >48h, 6.1-day median |
| `tests/expected_outputs.md` | Expected decision for **all 31** inbox requests |
| `tests/demo_cases.md` | Demo script in run order, with judge lines |
| `data/` | Mock-kit data (unchanged, read-only) so tests run standalone |

## Run the tests (no install needed, offline)

```powershell
cd $HOME\Desktop\codebharath\assurix
python -m unittest discover -s tests -v
```

Stdlib only — no pytest, no pip install. (If pytest is installed,
`python -m pytest tests/` also works.)

## How this merges into the team monorepo

- Branch: `vikas-tests`. Copy `tests/` and `docs/` into the repo root;
  `data/` already exists there as the shared mock kit — do not overwrite
  the team's copy with edits, it must stay byte-for-byte the provided kit.
- `reference_rules.py` is the specification. When Kiran's backend
  `evaluate_policy()` is in place, point the tests at it: same inputs must
  give the same decisions, or the test failure is the bug report.
- Nobody changes a shared JSON contract alone: change the contract in
  `docs/` first, tell the owner on the other side, then change code.

## Definition of done for this part

- [x] Workflow step order / owners / SLA / branches written and pinned by tests
- [x] Trap rules written, alert format fixed, demo cases pass as tests
- [x] Analytics computed from the 300 cases, headline numbers test-verified
- [x] Expected outputs for all 31 requests
- [x] Demo script in run order with judge lines
- [ ] Merged into team repo on `vikas-tests` and tests re-pointed at backend
