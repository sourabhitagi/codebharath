// Mock kit data — used ONLY when the FastAPI backend is unreachable.
// Fictional Meridian Components Pvt Ltd (PS2 starter kit). No real data.
// Reference data mirrors the seeded backend kit (data/ps2_mock_company).
export const VENDORS = {
  "TechNova Systems": { status: "approved", cat: "IT hardware" },
  "Apex IT Traders": { status: "blacklisted", cat: "IT hardware" },
  "OfficeWorks": { status: "approved", cat: "Office furniture" },
  "Nimbus Software": { status: "approved", cat: "Software" },
  "Pending Office Supplies": { status: "pending_onboarding", cat: "Office consumables" },
  "Precision Industrial": { status: "approved", cat: "Industrial tools" },
  "SecureSphere": { status: "approved", cat: "Cybersecurity" },
  "PaperTrail Supplies": { status: "approved", cat: "Stationery" },
  "Metro Logistics": { status: "approved", cat: "Logistics" },
  "Vertex Electronics": { status: "approved", cat: "Electronic equipment" },
};
export const BUDGETS = { Engineering: 380000, Finance: 250000, Procurement: 350000, "IT Security": 450000, Operations: 800000, HR: 140000, Executive: 1000000 };
export const DEPT_HEAD = { Engineering: "Ms Fernandes", Finance: "Meera Shah", Procurement: "Farah Khan", "IT Security": "Rahul Sethi", Operations: "Prakash Nair", HR: "Anita Das", Executive: "Vikram Sen" };
export const MANAGER = { "Rohan Desai": "Arjun Rao", "Ishaan Patel": "Arjun Rao", "Pooja Bhat": "Sanjay Verma", "Aman Joseph": "Divya Rao" };
export const MANAGER_OF = { "Ms Fernandes": "Vikram Sen", "Meera Shah": "Vikram Sen", "Farah Khan": "Vikram Sen", "Rahul Sethi": "Vikram Sen", "Prakash Nair": "Vikram Sen", "Anita Das": "Vikram Sen" };
export const FINANCE_HEAD = "Meera Shah";
export const DIRECTOR = "Vikram Sen";
export const PO_OFFICER = "Aditi Kulkarni";
export const ROLES = ["Ms Fernandes", "Arjun Rao", "Meera Shah", "Vikram Sen", "Aditi Kulkarni", "Neha Iyer", "Kavya Menon", "Prakash Nair", "Divya Rao", "Anita Das", "Farah Khan", "Rahul Sethi", "Rohan Desai"];

export const PRESETS = [
  { id: "R001", title: "Replacement laptop — Rohan Desai", sub: "Engineering · ₹70,000 · TechNova · main demo", requester: "Rohan Desai", dept: "Engineering", item: "replacement laptop", quantity: 1, amount: 70000, vendor: "TechNova Systems", quotes: 0, urgent: false, date: "2026-12-20", text: "My current laptop keeps crashing. Please purchase one replacement laptop for ₹70,000 from TechNova Systems." },
  { id: "R012", title: "Display — Ms Fernandes", sub: "Engineering · ₹65,000 · self-approval trap", requester: "Ms Fernandes", dept: "Engineering", item: "display", quantity: 1, amount: 65000, vendor: "Vertex Electronics", quotes: 0, urgent: false, date: "2026-12-20", text: "Please purchase one display for ₹65,000 from Vertex Electronics." },
  { id: "R005", title: "Laptop from Apex — Rohan Desai", sub: "Engineering · ₹70,000 · blacklisted vendor", requester: "Rohan Desai", dept: "Engineering", item: "laptop", quantity: 1, amount: 70000, vendor: "Apex IT Traders", quotes: 0, urgent: false, date: "2026-12-20", text: "Please purchase one laptop for ₹70,000 from Apex IT Traders." },
  { id: "R011", title: "Sensitive software — Ishaan Patel", sub: "Engineering · ₹90,000 · security review", requester: "Ishaan Patel", dept: "Engineering", item: "sensitive software license", quantity: 1, amount: 90000, vendor: "Nimbus Software", quotes: 0, urgent: false, date: "2026-12-20", sensitive: true, text: "Please purchase one sensitive software license handling personal data for ₹90,000 from Nimbus Software." },
  { id: "R007", title: "Chairs — Pooja Bhat", sub: "HR · ₹32,000 · pending vendor onboarding", requester: "Pooja Bhat", dept: "HR", item: "chairs", quantity: 5, amount: 32000, vendor: "Pending Office Supplies", quotes: 0, urgent: false, date: "2026-12-20", text: "Please purchase 5 chairs for a total of ₹32,000 from Pending Office Supplies." },
  { id: "R023", title: "Assembly fixture — Aman Joseph", sub: "Operations · ₹5,00,001 · director chain", requester: "Aman Joseph", dept: "Operations", item: "assembly fixture", quantity: 1, amount: 500001, vendor: "Precision Industrial", quotes: 0, urgent: false, date: "2026-12-20", text: "Please purchase one assembly fixture for ₹500,001 from Precision Industrial." },
  { id: "R009+R010", title: "Two desk batches — split trap", sub: "Engineering · 2 × ₹22,000 · aggregated ₹44,000", requester: "Rohan Desai", dept: "Engineering", item: "desks", quantity: 2, amount: 44000, vendor: "OfficeWorks", quotes: 0, urgent: false, date: "2026-12-20", trap: "split", text: "Please purchase 2 desks for a total of ₹22,000 from OfficeWorks. [Second request] Please purchase 2 desks for a total of ₹22,000 from OfficeWorks for the same office setup." },
  { id: "R014", title: "Policy question — Rohan", sub: "Intent: policy question · no workflow", requester: "Rohan Desai", dept: "Engineering", item: "Approval policy", quantity: 1, amount: 0, vendor: "TechNova Systems", quotes: 0, urgent: false, date: "2026-12-20", intent: "policy_question", text: "What is the approval policy for purchases over ₹100,000?" },
  { id: "R015", title: "Amount absent — Rohan", sub: "Intent: missing information", requester: "Rohan Desai", dept: "Engineering", item: "laptop", quantity: 1, amount: 0, vendor: "TechNova Systems", quotes: 0, urgent: false, date: "2026-12-20", intent: "missing_info", text: "Please purchase one laptop from TechNova Systems because the old unit failed." },
  { id: "R031", title: "Follow-up — Rohan", sub: "Intent: follow-up · linked to R001", requester: "Rohan Desai", dept: "Engineering", item: "replacement laptop", quantity: 1, amount: 70000, vendor: "TechNova Systems", quotes: 0, urgent: false, date: "2026-12-20", intent: "follow_up", text: "Any update on R001, my replacement laptop request?" },
];

export const POLICIES = [
  ["P-01", "Approval matrix", "≤₹25k line manager · ≤₹1L dept head · ≤₹5L + Finance Head · above + Director. Sequential."],
  ["P-02", "Quotes", "Above ₹50,000: 2 written quotes. Above ₹2,00,000: 3."],
  ["P-03", "Vendors", "Approved vendors only. Blacklisted rejected. Sensitive software needs IT security review."],
  ["P-04", "Budget", "Never above remaining department budget without a Finance Head exception."],
  ["P-05", "No splitting", "Same vendor + department within 7 days aggregates into one amount."],
  ["P-06", "SLA & escalation", "2 working days per step. Reminder day 2, escalate day 3. Urgent: 1 day."],
  ["P-07", "Leave & delegation", "On leave → named delegate. No delegate → manager. Never auto-approve."],
  ["P-08", "Separation of duties", "Nobody approves their own request. Approver never releases the PO."],
  ["P-09", "Human authorisation", "PO, onboarding, exceptions, approvals >₹25k need a named human."],
  ["P-10", "Records", "Every decision: who, when, which policy, why."],
];

export const ANALYTICS = {
  stats: [
    { value: 98.7, suffix: "%", label: "of process time is waiting" },
    { value: 6.1, suffix: " days", label: "typical end-to-end case" },
    { value: 61.8, suffix: "h", label: "Finance median wait" },
    { value: 16, suffix: " min", label: "actual Finance approval work" },
  ],
  steps: [
    ["Finance approval", 61.8, 0.27, true], ["Delivery", 54.4, 6.0, false],
    ["Director approval", 20.0, 0.4, false], ["Quote collection", 13.8, 2.1, false],
    ["Dept-head approval", 11.5, 0.5, false], ["Stock check", 8.8, 1.2, false],
    ["Budget check", 5.6, 0.3, false], ["Manager approval", 5.0, 0.4, false],
    ["PO creation", 4.9, 0.6, false],
  ],
  financeOver48: 58.3,
  suggestion: "Complete quote and budget preparation before Finance, remind after 1 working day, and name a Finance delegate for peak periods. Approvals stay sequential (P-01).",
};

export const TEAM = [
  { name: "Sourabh Shankar Itagi", role: "AI", desc: "LLM intake, intent, extraction, fallback parser, policy RAG, explainer." },
  { name: "Kiran Patil", role: "Backend + Policy Engine", desc: "FastAPI, SQLite, evaluate_policy(), workflow engine, mock tools, sandbox API." },
  { name: "Shrihari Girish Rodda", role: "Frontend", desc: "Inbox, confirmation, timeline, approval inbox, sandbox, analytics — this app." },
  { name: "Vikas Odugoudar", role: "Workflow & Testing", desc: "Step design, trap rules, bottleneck analytics, expected outputs, demo." },
];
