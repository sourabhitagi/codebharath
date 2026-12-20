// Mock kit data — used ONLY when the FastAPI backend is unreachable.
// Fictional Meridian Components Pvt Ltd (PS2 starter kit). No real data.
export const VENDORS = {
  "Sahyadri Office Supplies": { status: "approved", cat: "Office" },
  "TechNova Systems": { status: "approved", cat: "IT hardware" },
  "Karnataka Furniture Works": { status: "approved", cat: "Furniture" },
  "CloudDesk Software": { status: "approved", cat: "Software" },
  "Greenleaf Stationers": { status: "approved", cat: "Office" },
  "QuickFix Electricals": { status: "approved", cat: "Maintenance" },
  "BlueRiver Logistics": { status: "approved", cat: "Logistics" },
  "DataSafe Analytics": { status: "approved", cat: "Software" },
  "Apex IT Traders": { status: "blacklisted", cat: "IT hardware" },
  "Shree Ganesh Traders": { status: "pending_onboarding", cat: "General" },
};
export const BUDGETS = { Engineering: 380000, IT: 590000, Finance: 110000, Procurement: 60000, HR: 350000, Operations: 60000, Admin: 160000 };
export const DEPT_HEAD = { Engineering: "Ms Fernandes", IT: "Vikram Rao", Finance: "Lakshmi Iyer", Procurement: "Manjunath Gowda", HR: "Farhan Khan", Operations: "Suresh Hegde", Admin: "Anita Joshi" };
export const MANAGER = { "Rohan Desai": "Ms Fernandes", "Neha Kulkarni": "Ms Fernandes", "Imran Shaikh": "Suresh Hegde", "Kiran Patil": "Anita Joshi", "Priya Nair": "Vikram Rao", "Shweta Pawar": "Ms Fernandes" };
export const MANAGER_OF = { "Ms Fernandes": "Arjun Mehta", "Vikram Rao": "Arjun Mehta", "Lakshmi Iyer": "Arjun Mehta", "Manjunath Gowda": "Arjun Mehta", "Farhan Khan": "Arjun Mehta", "Suresh Hegde": "Arjun Mehta", "Anita Joshi": "Arjun Mehta", "Priya Nair": "Vikram Rao" };
export const FINANCE_HEAD = "Lakshmi Iyer";
export const DIRECTOR = "Arjun Mehta";
export const PO_OFFICER = "Divya Bhat";
export const ROLES = ["Ms Fernandes", "Shweta Pawar", "Vikram Rao", "Lakshmi Iyer", "Arjun Mehta", "Suresh Hegde", "Anita Joshi", "Manjunath Gowda", "Farhan Khan", "Divya Bhat"];

export const PRESETS = [
  { id: "R001", title: "New laptop — Rohan Desai", sub: "Engineering · ₹70,000 · TechNova · main demo", requester: "Rohan Desai", dept: "Engineering", item: "Laptop (replacement)", amount: 70000, vendor: "TechNova Systems", quotes: 0, urgent: false, date: "2026-11-03", text: "Hi, my laptop keeps crashing. Can I get a new one? Something around 70,000 should do. TechNova usually has stock. Thanks, Rohan" },
  { id: "R007", title: "Team laptops — Ms Fernandes", sub: "Engineering · ₹2,10,000 · self-approval trap", requester: "Ms Fernandes", dept: "Engineering", item: "3 laptops for new joiners", amount: 210000, vendor: "TechNova Systems", quotes: 3, urgent: false, date: "2026-11-09", text: "We need 3 laptops for the new joiners, around 2,10,000 total from TechNova. Three quotes attached. Please approve quickly." },
  { id: "R003", title: "Office chairs — Imran Shaikh", sub: "Operations · ₹1,80,000 · quote + budget gates", requester: "Imran Shaikh", dept: "Operations", item: "50 office chairs", amount: 180000, vendor: "Karnataka Furniture Works", quotes: 1, urgent: false, date: "2026-11-04", text: "Need 50 chairs for the new floor, Karnataka Furniture Works quoted 1,80,000. One quote attached so far." },
  { id: "R005", title: "SSDs from Apex — Rohan Desai", sub: "Engineering · ₹60,000 · blacklisted vendor", requester: "Rohan Desai", dept: "Engineering", item: "20 SSDs", amount: 60000, vendor: "Apex IT Traders", quotes: 2, urgent: false, date: "2026-11-06", text: "Ordering 20 SSDs from Apex IT Traders for 60,000. Two quotes attached." },
  { id: "R011", title: "HR analytics — Priya Nair", sub: "IT · ₹1,50,000 · security review", requester: "Priya Nair", dept: "IT", item: "DataSafe Analytics subscription", amount: 150000, vendor: "DataSafe Analytics", quotes: 2, urgent: false, date: "2026-11-03", sensitive: true, text: "DataSafe Analytics subscription for HR reporting, 1,50,000 a year. It will process employee data. Two quotes attached." },
  { id: "R029", title: "Server — Vikram Rao", sub: "IT · ₹6,20,000 · director chain", requester: "Vikram Rao", dept: "IT", item: "Server", amount: 620000, vendor: "TechNova Systems", quotes: 3, urgent: true, date: "2026-11-26", text: "Urgent: production server replacement, TechNova quoted 6,20,000. Three quotes attached." },
  { id: "R009+R010", title: "Two desks — split trap", sub: "Engineering · 2 × ₹22,000 · aggregated ₹44,000", requester: "Neha Kulkarni", dept: "Engineering", item: "2 standing desks (R009 + R010)", amount: 44000, vendor: "Karnataka Furniture Works", quotes: 0, urgent: false, date: "2026-11-12", trap: "split", text: "Need a standing desk, around 22,000, Karnataka Furniture Works. [Next day] Another desk of 22,000 from Karnataka Furniture Works, for the same team." },
  { id: "R014", title: "Policy question — Rohan", sub: "Intent: policy question · no workflow", requester: "Rohan Desai", dept: "Engineering", item: "Keyboard approval limit", amount: 0, vendor: "Sahyadri Office Supplies", quotes: 0, urgent: false, date: "2026-11-14", intent: "policy_question", text: "What is the limit for buying a keyboard without approval?" },
  { id: "R015", title: "Visitor passes — Kiran", sub: "Intent: missing information", requester: "Kiran Patil", dept: "Admin", item: "200 visitor passes", amount: 0, vendor: "Sahyadri Office Supplies", quotes: 0, urgent: false, date: "2026-11-14", intent: "missing_info", text: "Please print 200 visitor passes, small amount." },
  { id: "R031", title: "Follow-up — Rohan", sub: "Intent: follow-up · linked to R001", requester: "Rohan Desai", dept: "Engineering", item: "Laptop (follow-up on R001)", amount: 70000, vendor: "TechNova Systems", quotes: 0, urgent: false, date: "2026-11-30", intent: "follow_up", text: "Hi, it is Rohan again. Any news on my laptop?" },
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
