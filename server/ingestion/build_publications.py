"""Rebuild the limited publication catalog offline from local government PDFs in data/."""
import hashlib
import json
import re
from pathlib import Path

import pypdfium2 as pdf

HERE = Path(__file__).resolve().parent
MHA = "https://bprd.mha.gov.in/uploads/pdf/"
DOCS = {
    "ipa": ("Indian Partnership Act, 1932", "Government copy, consolidation date unverified",
            "https://cdnbbsr.s3waas.gov.in/s36a4cbdaedcbda0fa8ddc7ea32073c475/uploads/2025/02/20250210305301303.pdf", {7: "4 7 8", 8: "9 10"}),
    "tpa": ("Transfer of Property Act, 1882", "L&DO copy, consolidation date unverified",
            "https://ldo.mohua.gov.in/administrator/storage/officedocs_eng/The_Transfer_Of_Property_Act_1882.pdf", {20: "54", 37: "105", 43: "122 123 125"}),
    "sga": ("Sale of Goods Act, 1930", "Andhra Pradesh High Court copy, consolidation date unverified",
            "https://aphc.gov.in/docs/6_20241202112129.pdf",
            {5: "4 5", 6: "9", 7: "15", 9: "31 32 33"}),
    "sra": ("Specific Relief Act, 1963", "Supreme Court Legal Services Committee copy, consolidation date unverified",
            "https://sclsc.gov.in/theme/front/pdf/ACTS%20FINAL/THE%20SPECIAL%20RELIEF%20ACT%2C%201963.pdf",
            {4: "4 5", 13: "31", 14: "36 37 39"}),
    "lsa": ("Legal Services Authorities Act, 1987", "Government copy, consolidation date unverified",
            "https://cdnbbsr.s3waas.gov.in/s3ac70f62ecaf8111d5a9fca8847934477/uploads/2025/06/202506191675730372.pdf", {15: "12", 16: "13", 21: "21"}),
    "aca": ("Arbitration and Conciliation Act, 1996", "Bombay High Court copy, consolidation date unverified",
            "https://bombayhighcourt.gov.in/bhc/libweb/legislation/actc/1996.26.pdf", {7: "5 6 7", 9: "10", 13: "18 19 20 21 22", 21: "35"}),
    "ita": ("Information Technology Act, 2000", "Puducherry copy, consolidation date unverified",
            "https://py.gov.in/sites/default/files/information-technology-act-20003.pdf",
            {9: "4 5", 10: "7A", 11: "10A 11", 12: "14 15"}),
    "cpa": ("Consumer Protection Act, 2019", "2019 Gazette",
            "https://wbconsumers.gov.in/writereaddata/ACT%20%26%20RULES/Act%20%26%20Rules/Consumer%20Protection%20Act%202019.pdf",
            {10: "5", 11: "7 9", 13: "17", 16: "24", 22: "40", 28: "68 69"}),
    "wages": ("Code on Wages, 2019", "2019-08-08",
              "https://www.labour.gov.in/static/uploads/2025/06/c328da14bbb15fc4ad571dc33e7a4ab3.pdf",
              {5: "3", 6: "5", 8: "14", 9: "16 17 18", 20: "45"}),
    "puttaswamy": ("K.S. Puttaswamy v. Union of India, W.P. (C) 494/2012", "2017-08-24",
                   "https://api.sci.gov.in/supremecourt/2012/35071/35071_2012_Judgement_24-Aug-2017.pdf",
                   {546: "2(iii)" }),
    "constitution": ("Constitution of India", "2026-09-10",
                     "https://www.legislative.gov.in/static/uploads/2025/08/b9a933fb88c0a5afba254256bc55a3f0.pdf",
                     {37: "14 15", 39: "16", 40: "17 19", 42: "20 21 21A 22",
                      45: "23 24 25", 50: "32", 53: "39A", 54: "44"}),
    "bns": ("Bharatiya Nyaya Sanhita, 2023", "2023-12-25", MHA + "1706692028_eeccb6a2701f4c13ac9b.pdf",
            {12: "22", 26: "69", 28: "80", 34: "103", 38: "115", 78: "303", 79: "303",
             80: "304", 86: "318", 97: "351", 99: "356"}),
    "bnss": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "2023-12-25", MHA + "1706692115_3dc6c3da9f188c3dd856.pdf",
             {15: "38", 17: "47 48", 19: "58", 52: "173", 146: "482"}),
    "bsa": ("Bharatiya Sakshya Adhiniyam, 2023", "2023-12-25", MHA + "1706692128_8f492ecc039016415853.pdf",
            {20: "57", 21: "58 59", 22: "60 61 62 63", 32: "104"}),
    "rti": ("Right to Information Act, 2005", "2011-02-01",
            "https://cic.gov.in/sites/default/files/RTI-Act_English.pdf",
            {8: "3", 10: "6", 11: "7", 13: "9"}),
    "ica": ("Indian Contract Act, 1872", "CAG copy, consolidation date unverified",
            "https://cag.gov.in/uploads/media/Indian-Contract-Act-1872-20200816140128.pdf",
            {12: "5 7 8 9 10", 13: "11 12 13 14", 16: "20 22", 18: "26", 19: "29",
             20: "31 32 33", 21: "37", 22: "39 41", 23: "46", 25: "56", 27: "62 63",
             29: "70 71 72 73"}),
}


def page_text(doc, page):
    sheet = doc[page - 1]
    text = sheet.get_textpage().get_text_bounded()
    sheet.close()
    return " ".join(text.split())


def extract(doc, act, number, page):
    text = page_text(doc, page)
    last = page
    marker = number + ". "
    if act == "puttaswamy":
        marker = "(iii) The right to privacy"
    if act == "rti":
        marker = {"3": "Subject to the provisions of this Act, all citizens",
                  "6": "A person, who desires", "7": "Subject to the proviso to sub-section",
                  "9": "9. Grounds for rejection"}[number]
    if (act, page) == ("bns", 79):
        marker = "(2) Whoever commits theft"
    start = text.index("63. (1)" if (act, number) == ("bsa", "63") else marker)
    if (act, number) == ("bnss", "173"):
        text = text[:text.index(" Local inquiry.", start)] + " " + page_text(doc, 53).removeprefix("53 ")
        last = 53
    if (act, number) == ("bsa", "63"):
        text = text[:text.index(" Cases in which", start)] + " " + page_text(doc, 23).removeprefix("23 ")
        text = text[:text.index(" Sec. 1]", start)] + " " + page_text(doc, 24).removeprefix("24 ")
        last = 24
    end_marker = {
        ("ipa", "4"): " 5. The relation",
        ("tpa", "122"): " 123. Transfer",
        ("tpa", "123"): " 124. Gift",
        ("sga", "4"): " Formalities of the contract",
        ("sga", "5"): " Subject-matter of contract",
        ("sga", "9"): " 10. Agreement",
        ("sra", "31"): " 32. What",
        ("sra", "37"): " CHAPTER VIII",
        ("lsa", "12"): " (d) a mentally",
        ("lsa", "13"): " CHAPTER V",
        ("aca", "7"): " (4) An arbitration",
        ("aca", "10"): " 11. Appointment",
        ("aca", "19"): " 20. Place",
        ("aca", "20"): " 21. Commencement",
        ("aca", "35"): " 2 [",
        ("ita", "4"): " 5. Legal",
        ("ita", "5"): " 6. Use",
        ("ita", "7A"): "] 8. Publication",
        ("ita", "10A"): "] CHAPTER IV",
        ("ita", "11"): " 12. Acknowledgment",
        ("ita", "14"): " 2 [15.",
        ("ita", "15"): " 16. Security",
        ("cpa", "69"): " 70. (1)",
        ("wages", "3"): " 4. Where",
        ("wages", "16"): " 17. (1)",
        ("wages", "17"): " 18. (1)",
        ("wages", "45"): " (5) Subject to",
        ("rti", "3"): " 4. Obligations",
        ("rti", "6"): " (3) Where an application",
        ("rti", "7"): " (2) If the Central",
        ("rti", "9"): " 10. Severability",
        ("ica", "5"): " Illustrations",
        ("ica", "7"): " 8. Acceptance",
        ("ica", "9"): " CHAPTER",
        ("ica", "12"): " Illustrations",
        ("ica", "14"): " 15. ",
        ("ica", "20"): " Illustrations",
        ("ica", "32"): " Illustrations",
        ("ica", "37"): " Illustrations",
        ("ica", "73"): " Compensation for failure",
        ("constitution", "19"): " (b) to assemble",
        ("constitution", "20"): " 21. Protection",
        ("bnss", "173"): " 174. ",
        ("bsa", "63"): " 64. ",
        ("bns", "103"): " 104. ",
        ("bns", "304"): " 305. ",
        ("bnss", "47"): " 48. ",
        ("bsa", "60"): " 61. ",
    }.get((act, number))
    if (act, number) in {("lsa", "21"), ("aca", "22")}:
        end = len(text)
    elif end_marker:
        end = text.index(end_marker, start)
    else:
        body = text.index("—", start) if act in ("constitution", "ica", "aca", "sga", "sra", "tpa") else start + len(marker)
        end = text.index(".", body) + 1
    quote = text[start:end]
    if len(quote) < 40 or re.search(r"[\x00-\x1f]|GAZETTE|___", quote):
        raise ValueError((act, number, quote[:60]))
    return dict(number=number, page=page, last=last, offset=start, text=quote)


def build():
    catalog = {}
    translations = json.loads((HERE / "translations.json").read_text("utf8"))
    notes = json.loads((HERE / "plain_language.json").read_text("utf8"))
    for act, (title, edition, url, pages) in DOCS.items():
        path = HERE.parents[1] / "data" / url.split("/")[-1]
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        with pdf.PdfDocument(str(path)) as doc:
            excerpts = [extract(doc, act, n, p) for p, numbers in pages.items() for n in numbers.split()]
        for item in excerpts:
            key = item["number"] + ("b" if (act, item["page"]) == ("bns", 79) else "")
            item["summary"] = notes[act][key]
            item["hi"], item["hinglish"] = translations[act][key]
        catalog[act] = dict(title=title, edition=edition, url=url, sha256=sha, excerpts=excerpts)
    raw = json.dumps(catalog, ensure_ascii=False, indent=2).encode()
    (HERE / "publications.json").write_bytes(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    build()
