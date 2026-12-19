# tests/ — Vikas

Workflow design, trap rules, analytics + tests. Tests judge the build;
they do not change product logic.

```
tests/
  test_policies.py     P-01 tiers, P-02 quotes, vendor/budget gates, sandbox
  test_traps.py        split, self-approval, duplicate, blacklisted, bypass
  test_analytics.py    bottleneck numbers from the 300 past cases
  expected_outputs.md  expected decision for all 31 inbox requests
  demo_cases.md        demo script in run order, with judge lines
```

Definition of done: R001 executes to PO, traps fire with evidence, sandbox
changes policy results without DB writes, analytics shows the Finance
bottleneck, offline mode still completes the demo, and every decision
displays its policy code.
