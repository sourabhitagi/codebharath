# Meridian Components · CodeBharat 2026 PS2

The institute supplied the fictional company in `ps2_mock_company_kit.zip`. The 19 source files in `ps2_mock_company/` are unchanged. See `README.txt` there for the event description. The additional mock_server.py, test_mock_server.py and requirements.txt in tools support the ASSURIX receipt and retry protocol.

The company has 120 people, with 18 named employee records in the kit. Seven departments have Q4 budgets. The Director belongs to Management and has no separate budget. The 31 messages are an unprocessed inbox. Historical analytics use the 2,475 steps in 300 cases, independent of live decisions.

Run START-ASSURIX.bat from the project root. Open http://localhost:5173/inbox for the institute messages. The app seeds backend/meridian.db and uses a separate local tool ledger. Repeating the seed preserves workflow state. An explicit demo reset clears it.

The policy texts are the ten supplied Markdown files. The interpreted parameters are in backend/app/meridian.py. Department IDs follow company.json order. The employee hierarchy supplies department heads and the single leave delegation. Procurement Officer handles quotes and IT Manager handles security reviews. Times without offsets are interpreted in IST. The Q4 snapshot uses 1 December 2026 for undated previews. Approval deadlines use Monday to Friday without holidays, with a one-working-day urgent deadline when a reason is present. Exactly ₹50,000 falls in the zero-quote band.

R001 exercises procurement, Finance and department approval. Confirm R009 followed by R010 for the split check. R005 and R028 test both blacklist paths. R004 and R019 require document verification and independent Finance confirmation. R031 needs an existing R001 purchase.
