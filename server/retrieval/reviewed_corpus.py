"""Admit reviewer-approved UTF-8 statutory spans from a trusted source register."""
from dataclasses import dataclass
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTER = ROOT / "server/ingestion/source_register.json"
OFFICIAL_DOMAINS = ("indiacode.nic.in", "legislative.gov.in", "egazette.gov.in")
REFERENCE = re.compile(r"\b(section|sec\.?|article|art\.?)\s+(\d+[a-z]*(?:\(\w+\))*)(?![\w(])", re.I)
ACT_ALIASES = {
    "ipa": ("ipa", "indian partnership act", "partnership act"),
    "tpa": ("tpa", "transfer of property act"),
    "sga": ("sga", "sale of goods act"),
    "sra": ("sra", "specific relief act"),
    "aca": ("aca", "arbitration act", "arbitration and conciliation act"),
    "lsa": ("lsa", "legal services authorities act", "lsa act"),
    "ita": ("ita", "it act", "information technology act"),
    "cpa": ("cpa", "consumer protection act"),
    "wages": ("code on wages", "wage code"),
    "puttaswamy": ("puttaswamy",),
    "bns": ("bns", "bharatiya nyaya sanhita"),
    "bnss": ("bnss", "bharatiya nagarik suraksha sanhita"),
    "bsa": ("bsa", "bharatiya sakshya adhiniyam"),
    "rti": ("rti", "right to information act"),
    "ica": ("ica", "indian contract act", "contract act"),
    "ipc": ("ipc", "indian penal code"),
    "crpc": ("crpc", "code of criminal procedure"),
    "iea": ("iea", "indian evidence act"),
    "constitution": ("constitution of india", "constitution"),
}


def digest(value):
    return hashlib.sha256(value).hexdigest()


def reference_key(text):
    return " ".join(text.lower().split()).replace("sec. ", "section ").replace("art. ", "article ")


@dataclass(frozen=True)
class Passage:
    chunk_id: str
    version_id: str
    act_id: str
    title: str
    section: str
    text: str
    url: str
    start: int
    end: int
    category: str
    jurisdiction: str
    effective_from: date | None
    effective_to: date | None
    locator: str
    aliases: tuple
    edition: str | None = None
    summary: str | None = None
    hi: str | None = None
    hinglish: str | None = None

    @property
    def page(self):
        return int(self.url.split("#page=")[-1]) if self.edition else 0

    def citation(self):
        return {"citation_id": self.chunk_id, "version_id": self.version_id, "act_id": self.act_id,
                "title": self.title, "type": "judgment" if self.category == "judgment" else "statute", "section": self.section, "text": self.text,
                "source_url": self.url, "source_span": {"start": self.start, "end": self.end},
                "locator": self.locator, "jurisdiction": self.jurisdiction,
                "review_status": "publication" if self.edition else "approved",
                "edition": self.edition,
                "effective_from": self.effective_from.isoformat() if self.effective_from else None,
                "effective_to": self.effective_to.isoformat() if self.effective_to else None}


class ReviewedCorpus:
    def __init__(self, passages, version):
        self.passages = {p.chunk_id: p for p in passages}
        self.version = version
        self.statutes = sorted({p.title for p in passages})
        self.aliases = {}
        for p in passages:
            self.aliases.setdefault(p.act_id, set()).update((p.act_id, p.title, *p.aliases))

    @property
    def coverage(self):
        official = sum(bool(p.edition) for p in self.passages.values())
        return {"official_passages": official, "approved_passages": len(self.passages) - official}

    @classmethod
    def for_workspace(cls):
        reviewed = cls.load()
        if (reviewed.passages or os.getenv("SOURCE_REGISTER_PATH") or os.getenv("DATASET_PATH")
                or os.getenv("HUMAN_REVIEW_ONLY", "").lower() in {"1", "true", "yes"}):
            return reviewed
        return cls.publications()

    @classmethod
    def publications(cls):
        raw = DEFAULT_REGISTER.with_name("publications.json").read_bytes().replace(b"\r\n", b"\n")
        version = digest(raw)
        if version != "aa1923626009d6c85eca940f436c8f20bbf8d0b584cf17e8ab6e50c84a0b909e":
            raise ValueError("Publication catalog checksum mismatch")
        passages = []
        categories = {"ipa": "contract", "tpa": "civil", "sga": "contract", "sra": "civil", "aca": "arbitration", "lsa": "legal aid", "ita": "technology", "cpa": "consumer", "constitution": "constitutional", "ica": "contract", "rti": "information",
                      "wages": "labour", "puttaswamy": "judgment"}
        for act, doc in json.loads(raw).items():
            for item in doc["excerpts"]:
                page, last = item["page"], item["last"]
                section = {"constitution": "Article ", "puttaswamy": "Order paragraph "}.get(act, "Section ") + item["number"]
                locator = f"PDF p. {page}" if page == last else f"PDF pp. {page}-{last}"
                locator += f" · Edition {doc['edition']} · Official excerpt, pending human review"
                cid = digest(f"{doc['sha256']}:{page}:{item['offset']}:{item['text']}".encode())
                start = item["offset"]
                passages.append(Passage(cid, doc["sha256"], act, doc["title"], section,
                                        item["text"], f"{doc['url']}#page={page}", start,
                                        start + len(item["text"]), categories.get(act, "criminal"), "India",
                                        None, None, locator, (), doc["edition"], item["summary"],
                                        item["hi"], item["hinglish"]))
        return cls(passages, version)

    @classmethod
    def load(cls, register_path=None, dataset_path=None):
        register = Path(register_path or os.getenv("SOURCE_REGISTER_PATH", DEFAULT_REGISTER))
        root = (ROOT / (dataset_path or os.getenv("DATASET_PATH", "SamvidhanAI Dataset"))).resolve()
        manifest = json.loads(register.read_text(encoding="utf-8-sig"))
        if manifest["schema_version"] != 1 or not isinstance(manifest["documents"], list):
            raise ValueError("Unsupported source register")
        passages = []
        approved = []
        seen = set()
        for doc in manifest["documents"]:
            if doc["review_status"] != "approved":
                continue
            for key in ("act_id", "title", "source_url", "access_terms", "publisher", "reviewer_id",
                        "reviewed_at", "retrieved_at", "jurisdiction", "category", "sha256", "effective_from"):
                if not isinstance(doc.get(key), str) or not doc[key].strip():
                    raise ValueError(f"Missing approved source field {key}")
            url = urlsplit(doc["source_url"])
            if (doc.get("document_type") != "statute" or url.scheme != "https" or
                    not any(url.hostname == d or (url.hostname or "").endswith("." + d) for d in OFFICIAL_DOMAINS)
                    or not url.path.strip("/")):
                raise ValueError("Expected an authoritative statute URL")
            path = (root / doc["path"]).resolve()
            if not path.is_relative_to(root):
                raise ValueError("Document path outside dataset")
            raw = path.read_bytes()
            if digest(raw) != doc["sha256"]:
                raise ValueError("Approved source checksum mismatch")
            text = raw.decode("utf-8")
            start_date = date.fromisoformat(doc["effective_from"])
            end_date = date.fromisoformat(doc["effective_to"]) if doc.get("effective_to") else None
            if end_date and end_date <= start_date:
                raise ValueError("Invalid effective interval")
            version_id = digest((doc["act_id"] + ":" + doc["sha256"]).encode())
            if not doc["spans"]:
                raise ValueError("Approved source needs reviewed spans")
            for span in doc["spans"]:
                start, end = span["start"], span["end"]
                if (type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text)
                        or end - start > 8000 or not text[start:end].strip()
                        or not span["locator"].strip() or not span["section"].strip()):
                    raise ValueError("Invalid reviewed provision span")
                cid = digest(f"{version_id}:{span['section']}:{start}:{end}".encode())
                if cid in seen:
                    raise ValueError("Duplicate provision span")
                seen.add(cid)
                passages.append(Passage(cid, version_id, doc["act_id"], doc["title"], span["section"],
                                        text[start:end], doc["source_url"], start, end, doc["category"],
                                        doc["jurisdiction"], start_date, end_date, span["locator"],
                                        tuple(doc.get("aliases", []))))
            approved.append(doc)
        version = digest(json.dumps(approved, sort_keys=True, ensure_ascii=False).encode())
        return cls(passages, version)

