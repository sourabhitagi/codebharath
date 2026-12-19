"""ASSURIX AI module (Sourabh's part).

Principle: AI reads and explains. Rules decide. Humans approve.
The workflow engine executes. Nothing here approves money, invents a
policy, writes workflow state, or calls the PO tool.
"""
from .duplicate_match import find_duplicate_or_followup
from .explainer import explain_decision, explain_policy
from .fallback_parser import parse_fallback
from .intake import llm_configured, parse_request
from .intent import detect_intent
from .policy_rag import answer_policy_question, load_policies_from_dir, search_policies

__all__ = [
    "parse_request", "parse_fallback", "detect_intent", "search_policies",
    "answer_policy_question", "load_policies_from_dir", "explain_policy",
    "explain_decision", "find_duplicate_or_followup", "llm_configured",
]
