"""Normalize provision notation without inferring legal propositions or Act identity."""
import re


def preprocess_query(query: str) -> str:
    text = re.sub(r"\b(?:u/s(?:ec)?\.?|s\.|sec\.?|s(?=\s+\d))\s*(?=\d)", "Section ", query, flags=re.I)
    text = re.sub(r"\bart\.?\s*(?=\d)", "Article ", text, flags=re.I)
    text = re.sub(r"\b(BNS|BNSS|BSA|RTI|ICA|ITA|SGA|SRA|TPA|IPA|ACA|LSA|CPA|IT ACT|WAGES|IPC|CrPC|IEA)\s+(\d{1,3}[a-z]?(?:\(\w+\))*)(?!\w)",
                  r"\1 Section \2", text, flags=re.I)
    text = re.sub(r"^\s*(\d{1,3})\s+(BNS|BNSS|BSA|RTI|ICA|ITA|SGA|SRA|TPA|IPA|ACA|LSA|CPA|IT ACT|WAGES)\b", r"\2 Section \1", text, flags=re.I)
    return " ".join(text.split())


def extract_query_section_ref(query: str) -> str | None:
    from retrieval.reviewed_corpus import REFERENCE
    match = REFERENCE.search(preprocess_query(query))
    return match.group(0) if match else None
