"""Policy retrieval (RAG) over P-01..P-10 with stdlib TF-IDF + cosine.

Retrieval only finds the policy text used for explanations. The backend's
deterministic rule engine makes every actual decision.

Improvements over plain TF-IDF: light stemming, synonym/query expansion for
procurement concepts, title and policy-code boosts, relevance thresholding
(irrelevant policies are dropped, not padded into the answer), and a cached
index so repeated searches do not rebuild vectors.
"""
import functools
import hashlib
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

# Concise bundled copies of the kit policies so search works standalone.
# The backend may pass the real policy documents instead.
BUNDLED_POLICIES = [
    {"code": "P-01", "title": "Approval matrix",
     "text": "Approval limit who approves threshold amount. Up to 25000: requester's line manager. "
             "Above 25000 up to 100000: department head. Above 100000 up to 500000: department head "
             "then Finance Head. Above 500000: department head, Finance Head and Director. "
             "Approvals in order. PO only after all approvals."},
    {"code": "P-02", "title": "Quotes",
     "text": "Written quotes required. Above 50000 at least 2 quotes. Above 200000 at least 3 quotes. "
             "Below 50000 no quotes needed. Single-source needs written reason approved by Procurement Head."},
    {"code": "P-03", "title": "Vendors",
     "text": "Buy only from approved vendors. Blacklisted vendors must never be used, reject and notify "
             "Procurement. Pending onboarding vendors cannot be used until onboarding completes. New vendor "
             "needs GST certificate, PAN, bank proof, Procurement and Finance approval. Software storing "
             "employee or customer data needs IT security review before approval."},
    {"code": "P-04", "title": "Budget",
     "text": "Purchase may not exceed requesting department remaining budget. Exceeding budget needs "
             "written exception from Finance Head."},
    {"code": "P-05", "title": "No splitting",
     "text": "Split purchases anti-splitting. Purchases from same vendor by same department within 7 days "
             "are added together aggregated when checking limits. Splitting to stay under a limit is "
             "not allowed and must be flagged."},
    {"code": "P-06", "title": "Response times and escalation",
     "text": "SLA waiting escalation reminder. Each approval step respond within 2 working days, reminder "
             "day 2, escalate to approver manager day 3. Urgent requests with a reason: 1 working day per "
             "step. Requester notified at every stage change."},
    {"code": "P-07", "title": "Leave and delegation",
     "text": "Approver on leave: requests go to delegate. No delegate: escalate to approver manager. "
             "Delegate cannot approve their own requests."},
    {"code": "P-08", "title": "Separation of duties",
     "text": "Nobody approves their own request self-approval. If requester is the approver, route to that "
             "person manager, for a department head the Director. Approver must not release or pay the purchase."},
    {"code": "P-09", "title": "Human authorisation",
     "text": "Named human confirmation required for releasing a PO, onboarding a vendor, approving a budget "
             "exception, and any approval above 25000. Software may prepare route remind record, never approve."},
    {"code": "P-10", "title": "Records",
     "text": "Audit record history. Every decision records who acted, when, which policy applied, and the reason."},
]

_STOP = set(
    "the a an and or of to in for is are be with from by on at it this that "
    "i we you my our me do does what who how when can".split())

# Query/document synonym expansion for procurement concepts.
_SYNONYMS = {
    "approve": ["approval", "approver", "authorisation"],
    "approval": ["approve", "approver"],
    "approver": ["approval", "approve"],
    "limit": ["threshold", "amount", "matrix"],
    "threshold": ["limit", "amount"],
    "quote": ["quotes", "quotation", "written"],
    "quotes": ["quote", "quotation", "written"],
    "quotation": ["quote", "quotes"],
    "vendor": ["vendors", "supplier"],
    "supplier": ["vendor", "vendors"],
    "blacklist": ["blacklisted", "reject", "never"],
    "blacklisted": ["blacklist", "reject"],
    "split": ["splitting", "aggregate", "aggregated", "together"],
    "splitting": ["split", "aggregate"],
    "aggregate": ["split", "together", "added"],
    "leave": ["delegate", "delegation", "absent"],
    "delegate": ["leave", "delegation"],
    "budget": ["remaining", "exceed", "exception"],
    "exceed": ["budget", "exception", "above"],
    "human": ["named", "confirm", "authorisation", "software"],
    "authorisation": ["human", "confirm", "named"],
    "authorization": ["authorisation", "human", "confirm"],
    "record": ["audit", "history", "records", "decision"],
    "audit": ["record", "history"],
    "history": ["record", "audit"],
    "sla": ["response", "reminder", "escalation", "waiting", "days"],
    "reminder": ["escalate", "response", "days"],
    "escalation": ["escalate", "reminder", "manager"],
    "urgent": ["response", "days", "reason"],
    "self": ["own", "separation", "duties", "nobody"],
    "own": ["self", "nobody", "separation"],
    "po": ["purchase", "order", "release", "releasing"],
    "release": ["po", "releasing", "human"],
    "onboarding": ["vendor", "documents", "gst", "pan", "pending"],
    "documents": ["gst", "pan", "bank", "proof"],
    "waiting": ["sla", "reminder", "escalation"],
    "respond": ["response", "reminder", "days"],
    "response": ["respond", "reminder", "days"],
}


_STEM_PREFIXES = (
    ("approv", "approv"), ("authoris", "authoris"), ("authoriz", "authoris"),
    ("quot", "quot"), ("vendor", "vendor"), ("delegat", "delegat"),
    ("escalat", "escalat"), ("split", "split"), ("record", "record"),
    ("respond", "respond"), ("respons", "respond"), ("leav", "leav"),
    ("onboard", "onboard"), ("aggregat", "aggregat"),
)


@functools.lru_cache(maxsize=4096)
def _stem(token: str) -> str:
    """Very light stemming: approve/approves/approval all map to approv."""
    for prefix, canonical in _STEM_PREFIXES:
        if token.startswith(prefix):
            return canonical
    for suffix in ("isation", "ization", "ing", "edly", "ed", "es", "s", "e"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token


_SYNONYMS_BY_STEM: Dict[str, List[str]] = {}
for _key, _values in _SYNONYMS.items():
    _SYNONYMS_BY_STEM.setdefault(_stem(_key), _values)


def _tokens(text, expand: bool = False) -> List[str]:
    raw = [t for t in re.findall(r"[a-z0-9]+", str(text).lower())
           if t not in _STOP]
    tokens = [_stem(t) for t in raw]
    if expand:
        extra = []
        for token in raw:
            synonyms = _SYNONYMS.get(token) or _SYNONYMS_BY_STEM.get(
                _stem(token), [])
            for synonym in synonyms:
                extra.append(_stem(synonym))
        tokens.extend(extra)
    return tokens


def _normalize_policy(policy) -> Dict[str, str]:
    if isinstance(policy, dict):
        code = str(policy.get("code") or policy.get("id") or "").upper()
        text = str(policy.get("text") or policy.get("body")
                   or policy.get("content") or "")
        title = str(policy.get("title") or "")
    else:
        code, title, text = "", "", str(policy)
    if code and not code.startswith("P-"):
        digits = re.sub(r"\D", "", code)
        code = "P-" + digits.zfill(2) if digits else code
    return {"code": code, "title": title, "text": text}


def load_policies_from_dir(path=None) -> List[Dict[str, str]]:
    """Load P*.md policy files from a directory (env ASSURIX_POLICY_DIR)."""
    folder = Path(path or os.environ.get("ASSURIX_POLICY_DIR", ""))
    policies = []
    if str(folder) and folder.is_dir():
        for file in sorted(folder.glob("P*.md")):
            text = file.read_text(encoding="utf-8", errors="ignore")
            code_match = re.search(r"P-(\d{2})", text) or re.search(
                r"P(\d{2})", file.name)
            title_match = re.search(r"^#\s*P-\d{2}\s*(.+)$", text, re.MULTILINE)
            policies.append({
                "code": "P-" + code_match.group(1) if code_match else "",
                "title": title_match.group(1).strip() if title_match else file.stem,
                "text": text,
            })
    return policies or [dict(p) for p in BUNDLED_POLICIES]


_INDEX_CACHE: Dict[str, Dict] = {}


def _index(docs: List[Dict[str, str]]) -> Dict:
    key = hashlib.sha256(
        "|".join(d["code"] + d["title"] + d["text"] for d in docs)
        .encode("utf-8")).hexdigest()
    cached = _INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    # Title tokens count triple: "Quotes" in the title is a strong signal.
    doc_tokens = [
        _tokens(d["title"]) * 3 + _tokens(d["text"]) for d in docs
    ]
    total = len(docs) or 1
    df: Counter = Counter()
    for tokens in doc_tokens:
        df.update(set(tokens))
    idf = {t: math.log((total + 1) / (count + 1)) + 1.0
           for t, count in df.items()}

    def vector(tokens):
        counts = Counter(tokens)
        return {t: (1 + math.log(c)) * idf.get(t, 0.15)
                for t, c in counts.items()}

    doc_vectors = []
    for tokens in doc_tokens:
        vec = vector(tokens)
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        doc_vectors.append((vec, norm))
    index = {"idf": idf, "doc_vectors": doc_vectors, "vector": vector}
    if len(_INDEX_CACHE) > 8:
        _INDEX_CACHE.clear()
    _INDEX_CACHE[key] = index
    return index


# Strong concept phrases that identify one policy almost by name.
_CONCEPT_BOOSTS = [
    (re.compile(r"\bwho approves\b|\bapproval (limit|matrix|threshold)\b|"
                r"\bapprover for\b", re.IGNORECASE), "P-01", 0.30),
    (re.compile(r"\bhow many quotes\b|\bquotes? (needed|required)\b|"
                r"\bsingle[ -]source\b", re.IGNORECASE), "P-02", 0.18),
    (re.compile(r"\bblacklisted\b|\bpending onboarding\b|"
                r"\bsecurity review\b", re.IGNORECASE), "P-03", 0.18),
    (re.compile(r"\bbudget\b.*\b(exceed|exception|remaining)\b|"
                r"\bexceed.*budget\b", re.IGNORECASE), "P-04", 0.18),
    (re.compile(r"\bsplit|\b7 days\b|\bstay under\b", re.IGNORECASE),
     "P-05", 0.18),
    (re.compile(r"\bsla\b|\breminder\b|\bworking days\b|"
                r"\bnot responding\b", re.IGNORECASE), "P-06", 0.18),
    (re.compile(r"\bon leave\b|\bdelegate\b", re.IGNORECASE), "P-07", 0.18),
    (re.compile(r"\bown request\b|\bself[ -]approv|\bseparation of duties\b",
                re.IGNORECASE), "P-08", 0.18),
    (re.compile(r"\bhuman authori|\bnamed human\b|\bsoftware.*approve\b",
                re.IGNORECASE), "P-09", 0.18),
    (re.compile(r"\baudit\b|\brecord.*(who|when|reason)\b",
                re.IGNORECASE), "P-10", 0.18),
]


def search_policies(query, policies=None, top_k=3) -> List[Dict]:
    """Return [{code, title, text, score}] ranked by TF-IDF cosine.

    Results below a relevance floor are dropped instead of padded, so a
    focused query returns only genuinely relevant policies.
    """
    docs = [_normalize_policy(p) for p in (policies or BUNDLED_POLICIES)]
    index = _index(docs)
    query_vec = index["vector"](_tokens(query, expand=True))
    query_norm = math.sqrt(sum(v * v for v in query_vec.values())) or 1.0
    query_lower = str(query).lower()
    boosts = {code: boost for pattern, code, boost in _CONCEPT_BOOSTS
              if pattern.search(str(query))}
    results = []
    for doc, (doc_vec, doc_norm) in zip(docs, index["doc_vectors"]):
        dot = sum(query_vec.get(t, 0.0) * v for t, v in doc_vec.items())
        score = dot / (query_norm * doc_norm)
        if doc["code"] and doc["code"].lower() in query_lower:
            score += 1.0  # exact policy-code mention wins
        score += boosts.get(doc["code"], 0.0)
        results.append({**doc, "score": round(score, 4)})
    results.sort(key=lambda r: r["score"], reverse=True)
    if not results:
        return []
    top_score = results[0]["score"]
    floor = max(0.04, 0.30 * top_score) if top_score < 1.0 else 0.04
    relevant = [r for r in results if r["score"] >= floor]
    return relevant[:max(1, int(top_k))]


def answer_policy_question(question, policies=None) -> Dict:
    """Grounded answer from the top retrieved policy only; invents nothing.

    Only policies passing the relevance threshold are cited, so a keyboard
    limit question cites P-01 alone instead of dragging in P-05.
    """
    hits = search_policies(question, policies=policies, top_k=3)
    if not hits or hits[0]["score"] <= 0.04:
        return {"answer": "I could not find a matching policy. Please ask Procurement.",
                "policy_codes": [], "sources": []}
    top = hits[0]
    # Keep secondary sources only when they are nearly as relevant.
    sources = [h for h in hits if h["score"] >= 0.65 * top["score"]]
    title = f" ({top['title']})" if top["title"] else ""
    answer = f"Under {top['code']}{title}: {top['text']}"
    return {"answer": answer,
            "policy_codes": [h["code"] for h in sources],
            "sources": sources}
