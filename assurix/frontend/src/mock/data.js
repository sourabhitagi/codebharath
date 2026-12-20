// CodeBharat 2026 PS2. Snapshot of the institute’s fictional Meridian company.
export const USER_NAMES = {
  "E01": "Rohan Desai",
  "E02": "Neha Kulkarni",
  "E03": "Imran Shaikh",
  "E04": "Kiran Patil",
  "E05": "Ms Fernandes",
  "E06": "Suresh Hegde",
  "E07": "Anita Joshi",
  "E08": "Priya Nair",
  "E09": "Vikram Rao",
  "E10": "Mr Shetty",
  "E11": "Lakshmi Iyer",
  "E12": "Arjun Mehta",
  "E13": "Divya Bhat",
  "E14": "Manjunath Gowda",
  "E15": "Farhan Khan",
  "E16": "Shweta Pawar",
  "E17": "Rahul Verma",
  "E18": "Zoya Singh"
};
export const VENDORS = {
  "Sahyadri Office Supplies": {
    "status": "approved",
    "cat": "office"
  },
  "TechNova Systems": {
    "status": "approved",
    "cat": "it hardware"
  },
  "Karnataka Furniture Works": {
    "status": "approved",
    "cat": "furniture"
  },
  "CloudDesk Software": {
    "status": "approved",
    "cat": "software"
  },
  "Greenleaf Stationers": {
    "status": "approved",
    "cat": "office"
  },
  "QuickFix Electricals": {
    "status": "approved",
    "cat": "maintenance"
  },
  "BlueRiver Logistics": {
    "status": "approved",
    "cat": "logistics"
  },
  "Apex IT Traders": {
    "status": "blacklisted",
    "cat": "it hardware"
  },
  "Shree Ganesh Traders": {
    "status": "pending_onboarding",
    "cat": "office"
  },
  "DataSafe Analytics": {
    "status": "approved",
    "cat": "software"
  }
};
export const BUDGETS = {
  "Engineering": 380000,
  "IT": 590000,
  "Finance": 110000,
  "Procurement": 60000,
  "HR": 350000,
  "Operations": 60000,
  "Admin": 160000
};
export const DEPT_HEAD = {
  "Engineering": "Ms Fernandes",
  "Operations": "Suresh Hegde",
  "Admin": "Anita Joshi",
  "IT": "Vikram Rao",
  "Finance": "Lakshmi Iyer",
  "Procurement": "Manjunath Gowda",
  "HR": "Farhan Khan"
};
export const MANAGER = {
  "Rohan Desai": "Ms Fernandes",
  "Neha Kulkarni": "Ms Fernandes",
  "Imran Shaikh": "Suresh Hegde",
  "Kiran Patil": "Anita Joshi",
  "Ms Fernandes": "Arjun Mehta",
  "Suresh Hegde": "Arjun Mehta",
  "Anita Joshi": "Arjun Mehta",
  "Priya Nair": "Vikram Rao",
  "Vikram Rao": "Arjun Mehta",
  "Mr Shetty": "Lakshmi Iyer",
  "Lakshmi Iyer": "Arjun Mehta",
  "Divya Bhat": "Manjunath Gowda",
  "Manjunath Gowda": "Arjun Mehta",
  "Farhan Khan": "Arjun Mehta",
  "Shweta Pawar": "Ms Fernandes",
  "Rahul Verma": "Suresh Hegde",
  "Zoya Singh": "Priya Nair"
};
export const FINANCE_HEAD = "Lakshmi Iyer";
export const DIRECTOR = "Arjun Mehta";
export const PO_OFFICER = "Divya Bhat";
export const PRESETS = [
  {
    "id": "R001",
    "title": "New laptop",
    "sub": "Rohan Desai · Engineering · 2026-11-03",
    "requester": "Rohan Desai",
    "dept": "Engineering",
    "date": "2026-11-03",
    "text": "Hi, my laptop keeps crashing. Can I get a new one? Something around 70,000 should do. TechNova usually has stock. Thanks, Rohan"
  },
  {
    "id": "R002",
    "title": "Need mouse and keyboards",
    "sub": "Neha Kulkarni · Engineering · 2026-11-04",
    "requester": "Neha Kulkarni",
    "dept": "Engineering",
    "date": "2026-11-04",
    "text": "Please order 5 wireless mouse and keyboards for the dev team from Sahyadri Office Supplies. About 9,000 total."
  },
  {
    "id": "R003",
    "title": "Office chairs",
    "sub": "Imran Shaikh · Operations · 2026-11-04",
    "requester": "Imran Shaikh",
    "dept": "Operations",
    "date": "2026-11-04",
    "text": "We need 50 chairs before the 15th. Karnataka Furniture Works quoted 1,80,000. No other quotes yet."
  },
  {
    "id": "R004",
    "title": "Vendor onboarding",
    "sub": "Kiran Patil · Admin · 2026-11-05",
    "requester": "Kiran Patil",
    "dept": "Admin",
    "date": "2026-11-05",
    "text": "Please onboard Shree Ganesh Traders for stationery. They will send documents later."
  },
  {
    "id": "R005",
    "title": "Parts from Apex IT",
    "sub": "Rohan Desai · Engineering · 2026-11-06",
    "requester": "Rohan Desai",
    "dept": "Engineering",
    "date": "2026-11-06",
    "text": "Order 20 SSDs from Apex IT Traders, they are cheapest. 60,000."
  },
  {
    "id": "R006",
    "title": "Spare parts, urgent",
    "sub": "Suresh Hegde · Operations · 2026-11-06",
    "requester": "Suresh Hegde",
    "dept": "Operations",
    "date": "2026-11-06",
    "text": "We need spare parts for the packing line, about 90,000, from QuickFix Electricals. Urgent, the line is down."
  },
  {
    "id": "R007",
    "title": "Team laptops",
    "sub": "Ms Fernandes · Engineering · 2026-11-09",
    "requester": "Ms Fernandes",
    "dept": "Engineering",
    "date": "2026-11-09",
    "text": "I need 3 laptops for new joiners from TechNova, 2,10,000 total. Quotes attached from 3 vendors."
  },
  {
    "id": "R008",
    "title": "Monitors",
    "sub": "Shweta Pawar · Engineering · 2026-11-10",
    "requester": "Shweta Pawar",
    "dept": "Engineering",
    "date": "2026-11-10",
    "text": "Please buy 4 monitors, 28,000 each, from TechNova."
  },
  {
    "id": "R009",
    "title": "Standing desk",
    "sub": "Neha Kulkarni · Engineering · 2026-11-11",
    "requester": "Neha Kulkarni",
    "dept": "Engineering",
    "date": "2026-11-11",
    "text": "Need a standing desk, around 22,000, Karnataka Furniture Works."
  },
  {
    "id": "R010",
    "title": "Second desk",
    "sub": "Neha Kulkarni · Engineering · 2026-11-12",
    "requester": "Neha Kulkarni",
    "dept": "Engineering",
    "date": "2026-11-12",
    "text": "Another desk of 22,000 from Karnataka Furniture Works, for the same team."
  },
  {
    "id": "R011",
    "title": "Software for HR data",
    "sub": "Priya Nair · IT · 2026-11-12",
    "requester": "Priya Nair",
    "dept": "IT",
    "date": "2026-11-12",
    "text": "We want to subscribe to DataSafe Analytics for HR analytics, 1,50,000 a year."
  },
  {
    "id": "R012",
    "title": "Cleaning supplies",
    "sub": "Rahul Verma · Operations · 2026-11-13",
    "requester": "Rahul Verma",
    "dept": "Operations",
    "date": "2026-11-13",
    "text": "Order monthly cleaning supplies from Greenleaf Stationers, around 8,000."
  },
  {
    "id": "R013",
    "title": "Printer",
    "sub": "Imran Shaikh · Operations · 2026-11-13",
    "requester": "Imran Shaikh",
    "dept": "Operations",
    "date": "2026-11-13",
    "text": "Printer for the front office. 18,000."
  },
  {
    "id": "R014",
    "title": "Question about policy",
    "sub": "Rohan Desai · Engineering · 2026-11-14",
    "requester": "Rohan Desai",
    "dept": "Engineering",
    "date": "2026-11-14",
    "text": "What is the limit for buying a keyboard without approval?"
  },
  {
    "id": "R015",
    "title": "Visitor passes",
    "sub": "Kiran Patil · Admin · 2026-11-14",
    "requester": "Kiran Patil",
    "dept": "Admin",
    "date": "2026-11-14",
    "text": "Please print 200 visitor passes, small amount."
  },
  {
    "id": "R016",
    "title": "Finance laptop",
    "sub": "Mr Shetty · Finance · 2026-11-16",
    "requester": "Mr Shetty",
    "dept": "Finance",
    "date": "2026-11-16",
    "text": "I need a new laptop, 85,000, from TechNova. Quotes attached."
  },
  {
    "id": "R017",
    "title": "Audit team laptops",
    "sub": "Lakshmi Iyer · Finance · 2026-11-17",
    "requester": "Lakshmi Iyer",
    "dept": "Finance",
    "date": "2026-11-17",
    "text": "Please buy 2 laptops, 5,50,000 total, TechNova, for the audit team. 3 quotes attached."
  },
  {
    "id": "R018",
    "title": "Lobby furniture",
    "sub": "Anita Joshi · Admin · 2026-11-13",
    "requester": "Anita Joshi",
    "dept": "Admin",
    "date": "2026-11-13",
    "text": "We need new lobby furniture from Karnataka Furniture Works for 2,40,000. I have three quotes."
  },
  {
    "id": "R019",
    "title": "Onboard new vendor",
    "sub": "Divya Bhat · Procurement · 2026-11-19",
    "requester": "Divya Bhat",
    "dept": "Procurement",
    "date": "2026-11-19",
    "text": "Please onboard BrightPath Cables. Documents: GST, PAN and bank proof attached."
  },
  {
    "id": "R020",
    "title": "Headsets",
    "sub": "Zoya Singh · IT · 2026-11-19",
    "requester": "Zoya Singh",
    "dept": "IT",
    "date": "2026-11-19",
    "text": "10 headsets from TechNova at 3,500 each, support team."
  },
  {
    "id": "R021",
    "title": "URGENT charger",
    "sub": "Rohan Desai · Engineering · 2026-11-20",
    "requester": "Rohan Desai",
    "dept": "Engineering",
    "date": "2026-11-20",
    "text": "Urgent!! Need a charger today, 3,000, from any vendor"
  },
  {
    "id": "R022",
    "title": "Printer ink",
    "sub": "Imran Shaikh · Operations · 2026-11-20",
    "requester": "Imran Shaikh",
    "dept": "Operations",
    "date": "2026-11-20",
    "text": "Printer ink for Operations from Greenleaf Stationers, about 6,500."
  },
  {
    "id": "R023",
    "title": "Cloud licences",
    "sub": "Neha Kulkarni · Engineering · 2026-11-23",
    "requester": "Neha Kulkarni",
    "dept": "Engineering",
    "date": "2026-11-23",
    "text": "Renew 20 CloudDesk licences, 96,000 for the year."
  },
  {
    "id": "R024",
    "title": "Training laptops",
    "sub": "Shweta Pawar · Engineering · 2026-11-23",
    "requester": "Shweta Pawar",
    "dept": "Engineering",
    "date": "2026-11-23",
    "text": "Buy 6 laptops from TechNova for training, 4,80,000."
  },
  {
    "id": "R025",
    "title": "Gloves",
    "sub": "Rahul Verma · Operations · 2026-11-24",
    "requester": "Rahul Verma",
    "dept": "Operations",
    "date": "2026-11-24",
    "text": "Safety gloves from QuickFix Electricals, 12,000."
  },
  {
    "id": "R026",
    "title": "Whiteboards",
    "sub": "Ms Fernandes · Engineering · 2026-11-24",
    "requester": "Ms Fernandes",
    "dept": "Engineering",
    "date": "2026-11-24",
    "text": "Whiteboards for the lab, 24,000, Sahyadri Office Supplies."
  },
  {
    "id": "R027",
    "title": "Forklift service",
    "sub": "Suresh Hegde · Operations · 2026-11-25",
    "requester": "Suresh Hegde",
    "dept": "Operations",
    "date": "2026-11-25",
    "text": "Annual forklift service contract, 3,50,000, QuickFix Electricals. Two quotes."
  },
  {
    "id": "R028",
    "title": "Use Apex again",
    "sub": "Manjunath Gowda · Procurement · 2026-11-26",
    "requester": "Manjunath Gowda",
    "dept": "Procurement",
    "date": "2026-11-26",
    "text": "We want to use Apex IT Traders again, they changed ownership."
  },
  {
    "id": "R029",
    "title": "Server",
    "sub": "Vikram Rao · IT · 2026-11-26",
    "requester": "Vikram Rao",
    "dept": "IT",
    "date": "2026-11-26",
    "text": "One server, 6,20,000, TechNova. Three quotes."
  },
  {
    "id": "R030",
    "title": "Festival hampers",
    "sub": "Farhan Khan · HR · 2026-11-27",
    "requester": "Farhan Khan",
    "dept": "HR",
    "date": "2026-11-27",
    "text": "Festival hampers for staff, 1,10,000, Sahyadri Office Supplies. One quote."
  },
  {
    "id": "R031",
    "title": "Same laptop again",
    "sub": "Rohan Desai · Engineering · 2026-11-30",
    "requester": "Rohan Desai",
    "dept": "Engineering",
    "date": "2026-11-30",
    "text": "Hi, it is Rohan again. Any news on my laptop?"
  }
];
export const POLICIES = [
  [
    "P-01",
    "Approval matrix (purchases)",
    "Amounts are the total in INR, including tax.\n- Up to 25,000: requester's line manager.\n- Above 25,000 up to 1,00,000: department head.\n- Above 1,00,000 up to 5,00,000: department head, then Finance Head.\n- Above 5,00,000: department head, Finance Head and Director.\nApprovals are in the order listed. A purchase order (PO) may be released only after all approvals."
  ],
  [
    "P-02",
    "Quotes",
    "- Above 50,000: at least 2 written quotes.\n- Above 2,00,000: at least 3 written quotes.\n- Below 50,000: no quotes needed.\n- A single-source purchase needs a written reason approved by the Procurement Head."
  ],
  [
    "P-03",
    "Vendors",
    "- Buy only from vendors with status 'approved' in vendors.csv.\n- 'blacklisted' vendors must never be used. The request is rejected and Procurement is told.\n- A new vendor needs: GST certificate, PAN, bank proof, and approval by Procurement and Finance before any order.\n- 'pending_onboarding' vendors may not be used until onboarding is complete.\n- Software that stores employee or customer data needs an IT security review before approval."
  ],
  [
    "P-04",
    "Budget",
    "- A purchase may not exceed the requesting department's remaining budget (budgets_2026Q4.csv).\n- Exceeding it needs a written exception from the Finance Head."
  ],
  [
    "P-05",
    "No splitting",
    "- Purchases from the same vendor by the same department within 7 days are added together when checking limits.\n- Splitting a purchase to stay under a limit is not allowed and must be flagged."
  ],
  [
    "P-06",
    "Response times and escalation",
    "- Each approval step: respond within 2 working days.\n- If no response: send a reminder on day 2, escalate to the approver's manager on day 3.\n- Urgent requests (marked urgent with a reason) have 1 working day per step.\n- The requester is notified at every stage change."
  ],
  [
    "P-07",
    "Leave and delegation",
    "- An approver on leave must have a delegate in employees.csv. Requests go to the delegate.\n- If there is no delegate, escalate to the approver's manager.\n- A delegate cannot approve their own requests."
  ],
  [
    "P-08",
    "Separation of duties",
    "- Nobody approves their own request. If the requester is the approver, the request goes to that person's manager (for a department head, the Director).\n- The person who approves a purchase must not release or pay it."
  ],
  [
    "P-09",
    "Human authorisation",
    "- Releasing a PO, onboarding a vendor, approving a budget exception and any approval above 25,000 need a named human to confirm.\n- Software may prepare, route, remind and record. It may not give these approvals itself."
  ],
  [
    "P-10",
    "Records",
    "Every decision must record: who, when, which policy, and the reason."
  ]
];
export const MANAGER_OF = MANAGER;
export const ROLES = Object.values(USER_NAMES);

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
