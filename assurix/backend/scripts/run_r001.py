"""R001 HTTP smoke test. Use --isolated for a disposable local backend and real kit tools."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
from threading import Thread

import uvicorn
import sys
import tempfile
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def drive(url):
    with httpx.Client(base_url=url, timeout=30, trust_env=False) as client:
        def post(path, body):
            response = client.post(path, json=body)
            require(response.is_success, f"{path}: {response.status_code} {response.text[:400]}")
            return response.json()

        def current(result, key):
            return next(s for s in result["steps"] if s["key"] == key)

        def act(result, key, actor, action="complete", **data):
            step = current(result, key)
            require(step["owner_user_id"] == actor, f"Unexpected owner for {key}")
            result = post(f"/steps/{step['id']}/{action}", {
                "actor_id": actor, "reason": "Synthetic R001 smoke test", "data": data})
            print(key, actor, result["status"])
            return result

        source = client.get("/requests/R001").raise_for_status().json()
        require(source["status"] == "SUBMITTED", "Use --isolated or a fresh R001")
        parsed = post("/requests/parse", {"source_id": "R001"})
        require(parsed["estimated_cost"] == 70000 and parsed["quantity"] == 1
                and parsed["vendor"] == "TechNova Systems", "R001 fields differ")
        print("PARSED", parsed["parsed_by"])
        result = post("/requests", dict(source_id="R001", item="replacement laptop",
                                        estimated_cost=70000, quantity=1, vendor="TechNova Systems"))
        require(len(result["steps"]) == 6, "Unexpected plan")
        result = act(result, "quote_collection", "E13", quotes_received=2)
        result = act(result, "budget_check", "E11")
        require(result["status"] == "WAITING_APPROVAL" and not result["tool_calls"], "Early call")
        result = act(result, "approval_1", "E05", "approve")
        require(result["status"] == "EXECUTING", "Missing execution")
        require([(c["tool"], c["status"]) for c in result["tool_calls"]] ==
                [(t, "success") for t in ("notify", "email", "po")], "Tool order mismatch")
        po = result["tool_calls"][-1]
        require(po["payload_summary"]["approved_by"] == ["E05"], "Missing approver")
        print("notify -> email -> po", po["result"]["po_id"], "approved_by=E05")
        result = act(result, "delivery_confirmation", "E01")
        require(result["status"] == "COMPLETED" and all(s["status"] == "COMPLETED"
                for s in result["steps"]), "Incomplete delivery")
        require(len(result["approvals"]) == 1 and result["audit"], "Decision evidence missing")
        print("PASS R001", len(result["audit"]), "audit events")


def serve(stack, app, port):
    listener = stack.enter_context(socket.socket())
    listener.bind(("127.0.0.1", port))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
    thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)

    def stop():
        server.should_exit = True
        thread.join(timeout=10)

    stack.callback(stop)
    thread.start()
    for _ in range(150):
        if server.started:
            return f"http://127.0.0.1:{listener.getsockname()[1]}"
        require(thread.is_alive(), "Server failed to start")
        time.sleep(0.1)
    raise RuntimeError("Server startup timed out")


def isolated(driver=drive, check_log=None):
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    # Bind our own sockets so the smoke test never drives an existing service.
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        root = Path(tmp)
        log = root / "tools_log.jsonl"
        os.environ.update(DATABASE_URL="sqlite:///" + (root / "test.db").as_posix(),
                          MOCK_TOOLS_DB=str(root / "tools.sqlite3"), MOCK_TOOLS_LOG=str(log),
                          LLM_API_KEY="")
        os.environ["MERIDIAN_APP_DB"] = str(root / "test.db")
        sys.dont_write_bytecode = True
        os.environ["TOOLS_BASE_URL"] = "http://127.0.0.1:9000"
        from app import config, db, seed
        from app.main import app
        sys.path.insert(0, str(config.DATA_DIR / "tools"))
        from mock_server import app as tools
        stack.callback(db.engine.dispose)
        seed.seed()
        try:
            config.TOOLS_BASE_URL = serve(stack, tools, 9000)
        except OSError:
            config.TOOLS_BASE_URL = serve(stack, tools, 0)
        print("Isolated tools", config.TOOLS_BASE_URL)
        driver(serve(stack, app, 0))
        calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        if check_log:
            check_log(calls)
            return
        require([c["tool"] for c in calls] == ["notify", "email", "po"]
                and calls[-1]["payload"]["approved_by"] == ["E05"], "Tool log mismatch")
        print("PASS tools_log.jsonl: 3 simulated calls and one named PO")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    parser = argparse.ArgumentParser()
    parser.add_argument("--isolated", action="store_true")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    options = parser.parse_args()
    isolated() if options.isolated else drive(options.url)