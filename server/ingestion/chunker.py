"""
Legal-Aware Chunker — Splits documents into retrievable chunks
while respecting legal document structure (Sections, Articles, Rules).
"""
import re
import hashlib
import logging

logger = logging.getLogger(__name__)

# ── Patterns that indicate legal section boundaries ──
LEGAL_BOUNDARY_PATTERNS = [
    # Major divisions
    r"^(?:PART|CHAPTER|SCHEDULE)\s+[IVXLCDM\d]+",
    # Sections & Articles
    r"^(?:Section|SECTION|Art(?:icle)?\.?)\s+\d+[A-Z]?[\.\:\-]",
    # Rules & Orders
    r"^(?:Rule|ORDER|Order)\s+\d+",
    # Judgment sections
    r"^(?:HELD|RATIO|OBITER|PER CURIAM|JUDGMENT|ORDER|FACTS|ISSUES?)\s*[\:\-]",
    # Numbered provisions
    r"^\d+\.\s+[A-Z]",
]

BOUNDARY_RE = re.compile("|".join(LEGAL_BOUNDARY_PATTERNS), re.MULTILINE)


def _extract_section_ref(text: str) -> str | None:
    """Extract section/article reference from the start of a chunk."""
    patterns = [
        r"(Section\s+\d+[A-Z]?(?:\(\d+\))?)",
        r"(Article\s+\d+[A-Z]?(?:\(\d+\))?)",
        r"(Rule\s+\d+)",
        r"(Order\s+[IVXLCDM]+)",
        r"(CHAPTER\s+[IVXLCDM\d]+)",
        r"(PART\s+[IVXLCDM\d]+)",
    ]
    for pat in patterns:
        match = re.search(pat, text[:200], re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def chunk_document(
    text: str,
    metadata: dict,
    chunk_size: int = 512,
    chunk_overlap: int = 128,
    min_chunk_size: int = 50,
    tokenizer=None,
) -> list[dict]:
    """Prepare candidate spans without joining provisions or discarding short exceptions.

    A fast tokenizer supplies exact offset mappings when available. The reviewer
    confirms source locations before a candidate can enter the source register.
    """
    if chunk_size < 1 or not 0 <= chunk_overlap < chunk_size:
        raise ValueError("Expected a positive chunk size and a smaller overlap")
    if not text.strip():
        return []
    boundaries = sorted({0, len(text), *(m.start() for m in BOUNDARY_RE.finditer(text))})
    chunks = []
    version = metadata.get("version_id") or hashlib.sha256(text.encode()).hexdigest()
    for left, right in zip(boundaries, boundaries[1:]):
        provision = text[left:right]
        if tokenizer:
            offsets = tokenizer(provision, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
        else:
            offsets = [m.span() for m in re.finditer(r"\S+", provision)]
        pos = 0
        while pos < len(offsets):
            stop = min(pos + chunk_size, len(offsets))
            start = left + offsets[pos][0]
            end = left + offsets[stop - 1][1]
            chunk_id = hashlib.sha256(f"{metadata['doc_id']}:{version}:{start}:{end}".encode()).hexdigest()
            chunks.append({
                "chunk_id": chunk_id, "doc_id": metadata["doc_id"], "version_id": version,
                "text": text[start:end], "start": start, "end": end, "chunk_index": len(chunks),
                "section_ref": _extract_section_ref(provision), "token_count": stop - pos if tokenizer else None,
                "metadata": {key: metadata.get(key) for key in
                             ("title", "doc_type", "year", "category", "jurisdiction", "file_name")},
                "review_status": "pending",
            })
            if stop == len(offsets):
                break
            pos = stop - chunk_overlap
    return chunks
