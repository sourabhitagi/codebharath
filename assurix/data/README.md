# data/ — shared, read-only

The mock-company kit lives in `ps2_mock_company/` **exactly as provided**.
Nobody edits seed data to make a test pass. `backend/app/seed.py` loads it
into SQLite once (idempotent upserts, stable IDs); after seeding, runtime
reads and writes go to SQLite, not back into these files.

```
data/ps2_mock_company/
  org/       company, employees (leave + delegates), budgets, vendors
  policies/  P-01 to P-10 policy files
  requests/  31 inbox requests (trap cases included)
  history/   300 past cases for analytics
  tools/     mock tools service (email / notify / PO on :9000)
```
