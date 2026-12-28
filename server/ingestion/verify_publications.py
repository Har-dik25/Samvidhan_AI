"""Independent PDF check. Requires pypdf and the original PDFs under data/."""
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from pypdf import PdfReader


def normalize(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text))


def matches(doc, excerpt):
    remaining = normalize(excerpt["text"])
    for index in range(excerpt["page"] - 1, excerpt["last"]):
        page = normalize(doc.pages[index].extract_text())
        if remaining in page:
            return index + 1 == excerpt["last"]
        # Skip headers and marginal notes at a page break only.
        start = page.find(remaining[:12])
        if start < 0:
            return False
        size = 0
        while start + size < len(page) and size < len(remaining) and page[start + size] == remaining[size]:
            size += 1
        remaining = remaining[size:]
    return False


def verify():
    here = Path(__file__).resolve().parent
    for act, source in json.loads((here / "publications.json").read_text("utf8")).items():
        path = here.parents[1] / "data" / source["url"].split("/")[-1]
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"{act} PDF digest mismatch")
        reader = PdfReader(path)
        for item in source["excerpts"]:
            if not matches(reader, item):
                raise ValueError(f"{act} {item['number']} mismatch on page {item['page']}")
        print(act, len(source["excerpts"]), "excerpts matched")


if __name__ == "__main__":
    verify()
