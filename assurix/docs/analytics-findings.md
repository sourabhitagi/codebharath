# Analytics findings (Vikas) — where intent actually waits

Computed from the kit's `data/past_cases.csv`: **300 cases, 2,475 step
rows**. Wait = became_ready → work_started (sitting in an inbox).
Work = work_started → completed (someone actually doing it).
Reproduce with `python -m unittest tests.test_analytics` or the backend's
`GET /analytics/bottlenecks`. Numbers below were verified by running the
calculation, not copied from the deck.

## Headline

- **98.7% of total process time is waiting**, not working
  (48,978 wait-hours vs 649 work-hours).
- Median case: **145.9 hours ≈ 6.1 days** end to end (p90: 299.2h).
- **Finance approval is the bottleneck**: median wait **61.8h** (~2.6 days),
  p90 **147.5h**, **58.3%** of Finance approvals wait over 48h — for a
  median of **16 minutes** of actual work.
- Delivery waits a median 54.4h, but that is external vendor lead time,
  not an internal queue ASSURIX can fix.

## Median wait by step

| Step | Cases | Median wait | p90 wait | Median work | >48h |
|---|---|---|---|---|---|
| Finance approval | 103 | **61.8h** | 147.5h | 16 min | **58.3%** |
| Delivery (vendor) | 300 | 54.4h | 180.0h | — | 54.0% |
| Director approval | 34 | 20.0h | 81.2h | 18 min | 26.5% |
| Quote collection | 178 | 13.8h | 41.6h | 20 min | 7.3% |
| Dept head approval | 214 | 11.5h | 36.0h | 22 min | 3.3% |
| Stock check | 146 | 8.8h | 63.4h | 19 min | 15.8% |
| Budget check | 300 | 5.6h | 22.6h | 20 min | 1.3% |
| Manager approval | 300 | 5.0h | 17.2h | 20 min | 0.3% |
| PO created | 300 | 4.9h | 13.6h | 20 min | 0.0% |
| Closed | 300 | 2.8h | 9.5h | 6 min | 0.0% |
| Request received | 300 | 0.1h | 0.2h | 19 min | 0.0% |

## Suggestion (respects P-01 — approvals stay sequential)

The work is tiny; the waiting is the problem. Fix the queue, not the people:

1. Complete quote + budget preparation **before** the request reaches
   Finance (already the workflow order — see `workflow-design.md`).
2. Reminder after 1 working day, escalation on day 3 (P-06), earlier than
   the current drift.
3. Named Finance delegate / pre-check for peak periods and leave (P-07).
4. Do **not** claim parallel approval — that would be a future policy
   change, not current P-01.

**Judge line:** "Intent is not waiting for work. It is waiting for people.
ASSURIX makes that waiting visible, explainable and actionable — without
removing human authorisation."
