# ASSURIX frontend handoff

This is a local synthetic procurement demo. Use http://127.0.0.1:8000 for the API and
http://127.0.0.1:8000/docs for Swagger. The separate local tools server runs on port 9000.
Only the backend invokes it. The browser may use localhost or 127.0.0.1 on port 5173.

## API inventory

| Method | Path | Usage |
|---|---|---|
| GET | /health | Database connectivity, policy count and kit directory check |
| GET | /users | Employee IDs, names, roles, department IDs, reporting and leave fields |
| GET | /departments | Live balances, department names and head IDs |
| GET | /vendors | Vendor IDs, names, categories and status |
| GET | /policies | Policy text and structured rules, ordered by code |
| GET | /requests | Filter by status, requester_id and intent |
| GET | /requests/{request_id} | Request, current policy, all steps, approvals, alerts, audit and tool calls |
| POST | /requests/parse | Send source_id or raw_text, never both. An inbox parse saves suggestions |
| POST | /requests | Confirm reviewed fields and create the applicable plan |
| GET | /inbox | Filter by user_id or role. Use user_id for delegated assignments |
| POST | /steps/{step_id}/complete | Named human task owner with action data |
| POST | /steps/{step_id}/approve | Assigned approver and reason |
| POST | /steps/{step_id}/reject | Assigned approver and reason |
| POST | /steps/{step_id}/requestchanges | Assigned approver and reason |
| POST | /requests/{request_id}/resubmit | Revised purchase fields with X-User-Id set to original requester |
| POST | /requests/{request_id}/retry-execution | Resume after tool failure. No request body required |
| GET | /audit/{request_id} | Chronological append-only history |
| POST | /sandbox/evaluate | Read-only preview. No workflow, audit or tool writes |
| GET | /analytics/bottlenecks | Historical statistics and separate live activity. Rates are fractions |
| POST | /system/escalation-scan | One live scan. Optional ISO now parameter changes the effective time |

## Integration sequence

1. Load the reference lists and select a demo user. These IDs are unauthenticated.
2. Send {"source_id":"R001"} to the parse route. Display the returned fields for review.
3. Submit just the reviewed fields. For manual entry use raw_text and X-User-Id.
4. Fetch the assigned user's inbox and use the returned numeric step ID. Never infer the next owner.
5. Refresh request details after every change, including partial quote submissions and tool failures.
6. Show the most recent plan using request.confirmed_json.plan_start_id as the minimum current step ID.
   Keep prior decisions and superseded steps in history. Other open purchases can trigger replanning.
7. After the final approval, EXECUTING means delivery is still pending. The requester confirms receipt.

### Example confirmation

```json
{"source_id":"R001","intent":"purchase","item":"replacement laptop","estimated_cost":70000,"quantity":1,"vendor":"TechNova Systems"}
```

| Action | Example request body |
|---|---|
| Collect quotes | `{"actor_id":"E06","data":{"quotes_received":2}}` |
| Check budget | `{"actor_id":"E04"}` |
| Approve | `{"actor_id":"E02","reason":"Specification and quotes verified"}` |
| Confirm delivery | `{"actor_id":"E01"}` |
| Security review | `{"actor_id":"E07","data":{"outcome":"pass"}}` or fail |
| Vendor onboarding | `{"actor_id":"E06","data":{"outcome":"approved"}}` or rejected |
| Sandbox | `{"amount":620000,"vendor":"V01","department":"D01","quote_count":2,"approver_on_leave":false}` |

HTTP errors include error and message. A 422 may also include missing_fields, policy_code or detail.fields.
Quotes are additive. A 422 quotes_insufficient saves the partial count, so submit only new quotes.
A 409 signals a stale or conflicting action. A 502 tool_failure records failure and holds the budget
reservation. Retry execution instead of approving again. The sandbox decision workflow_created
is hypothetical. There is no background scanner, authentication or real vendor communication.