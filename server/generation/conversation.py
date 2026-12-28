"""Resolve conversational phrasing before retrieval. Never accept model-supplied citations."""
import re
from retrieval.reviewed_corpus import ACT_ALIASES


def language_for(req):
    if req.language != "auto":
        return req.language
    if re.search(r"[\u0900-\u097f]|\bin hindi\b", req.query, re.I):
        return "hi"
    if re.search(r"\b(hinglish|kya|kaise|kitne|jawab|milega|kab|batao|samjhao|hai|hain|chahiye)\b", req.query, re.I):
        return "hinglish"
    return "en"


def normalize_question(text):
    text = text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    for native, label in (("अनुच्छेद", "Article"), ("धारा", "Section"), ("आरटीआई", "RTI"),
                          ("बीएनएसएस", "BNSS"), ("बीएनएस", "BNS"), ("बीएसए", "BSA"),
                          ("संविधान", "constitution"), ("सूचना का अधिकार अधिनियम", "RTI Act"),
                          ("भारतीय साझेदारी अधिनियम", "IPA"), ("संपत्ति अंतरण अधिनियम", "TPA"),
                          ("भारतीय संविदा अधिनियम", "Indian Contract Act")):
        text = text.replace(native, label)
    if not re.search(r"\d", text):
        for pattern, topic in (
            (r"RTI (?:ka )?(?:jawab|reply) (?:kitne din mein|kab) (?:aata hai|milega|aayega)", "RTI deadline"),
            (r"RTI (?:का )?(?:जवाब|उत्तर) (?:कितने दिन में|कब) (?:मिलेगा|आता है|आएगा)", "RTI deadline"),
            (r"RTI (?:kaise (?:file karu|lagaye|kare)|कैसे (?:करें|लगाएं|लगाएँ))", "RTI Section 6"),
            (r"(?:चोरी क्या है|chori kya hai)", "what is theft"),
            (r"(?:चोरी की सजा क्या है|chori ki saza kya hai)", "punishment for theft"),
            (r"(?:शिक्षा का अधिकार|shiksha ka adhikar)", "right to education"),
        ):
            if re.fullmatch(pattern + r"[?।. ]*", text, re.I):
                return topic
    return text


def clarify_act(question, chat):
    """Complete an ambiguous provision only from the immediately preceding turn."""
    history = chat.get("messages", []) if chat else []
    if len(history) < 2 or not all(isinstance(m, dict) for m in history[-2:]):
        return question
    before, reply = history[-2:]
    if (before.get("role") != "user" or reply.get("role") != "assistant"
            or reply.get("status") != "needs_clarification"
            or not isinstance(before.get("content"), str)):
        return question
    prior = normalize_question(before["content"][:4000])
    if not re.fullmatch(r"(?:show |explain |what is )?(?:section|sec\.?)\s*\d+[a-z]?[? .]*", prior, re.I):
        return question
    for act, names in ACT_ALIASES.items():
        if question.lower().strip(". ") in (*names, act + " act"):
            return f"{prior} {act}"
    return question


def check_sources(result, corpus, *, composed=False):
    citations = result["citations"]
    if not citations:
        return result
    for citation in citations:
        source = corpus.passages.get(citation["citation_id"])
        if not source or source.citation() != citation:
            raise ValueError("Unresolved publication reference")
    citation_for = {s["citation_id"]:s for s in citations}
    ids = set(citation_for)
    for claim in result["claims"]:
        if not claim["citation_ids"] or not set(claim["citation_ids"]) <= ids:
            raise ValueError("Unresolved claim reference")
        for key in claim["citation_ids"]:
            source = corpus.passages[key]
            if composed and claim.get("kind") == "model_explanation":
                from generation.grounded_answer import checked_rendering
                if not source.summary or not checked_rendering(claim["text"],citation_for[key],source.summary):
                    raise ValueError("Invalid explanation")
            elif not claim["text"] or claim["text"] not in {source.text, source.summary, source.hi, source.hinglish}:
                raise ValueError("Unrecognised source wording")
        if claim["text"] not in result["answer"]:
            raise ValueError("Unrendered claim")
    return result


def localize(result, req, corpus):
    lang = language_for(req)
    result["language"] = lang
    if lang == "en":
        return result
    hi = lang == "hi"
    if not result["citations"]:
        if result["status"] == "insufficient_evidence":
            preface = "उपलब्ध अंशों में पर्याप्त जानकारी नहीं मिली।" if hi else "Available excerpts se pakka jawab nahi mila."
        elif result["answer"].startswith("Which Act"):
            preface = "किस अधिनियम की धारा पूछ रहे हैं?" if hi else "Aap kis Act ka section pooch rahe hain?"
        else:
            preface = "कृपया अपना सवाल थोड़ा और स्पष्ट करें।" if hi else "Apna sawaal thoda aur clear karein."
        result["answer"] = preface + "\n\n" + result["answer"]
        return result
    sources = [corpus.passages[c["citation_id"]] for c in result["citations"]]
    if not all(getattr(p, lang) for p in sources):
        return result
    lines = [f"{getattr(p, lang)} [{i}]" for i,p in enumerate(sources, 1)]
    notice = ("यह समझने के लिए अनुवाद है। मूल अंग्रेज़ी पाठ और संशोधन जाँचें।"
              if hi else "Yeh unofficial translation hai. Original English text aur amendments check karein.")
    lines.append(notice)
    result["answer"] = "\n\n".join(lines) + "\n\n" + result["answer"]
    result["claims"] = [{"text": getattr(p, lang), "citation_ids": [p.chunk_id]} for p in sources] + result["claims"]
    return result


def assemble(query, req, corpus):
    """Combine separately resolved references. Fail the whole comparison if either side is absent."""
    from generation.extractive_summarizer import answer_query, UNRESOLVED_DATE
    if (not corpus.coverage["official_passages"] or req.as_of_date or UNRESOLVED_DATE.search(query)
            or re.search(r"\b(?:18|19|20)\d\d\b|\b(?:latest|today|current|historical|amended)\b", query, re.I)):
        return None
    explicit = {act for act, aliases in ACT_ALIASES.items() for alias in aliases
                if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", query, re.I)}
    parts = None
    comparison = re.fullmatch(r"(?:compare|difference between) (.+?) (?:and|with|vs\.?|versus) (.+?)[?.]*", query, re.I)
    if comparison:
        parts = list(comparison.groups())
        codes = "|".join(re.escape(act) for act in ACT_ALIASES if act != "puttaswamy")
        # Inherit only an explicit statute identifier in a paired comparison.
        first = re.fullmatch(rf"({codes}) (?:section )?([0-9]+[a-z]?)", parts[0], re.I)
        if first and first[1].lower() != "constitution" and re.fullmatch(r"(?:section )?[0-9]+[a-z]?",parts[1],re.I):
            parts = [first[1]+" Section "+first[2], first[1]+" Section "+parts[1].split()[-1]]
        if not all(re.fullmatch(rf"(?:(?:{codes}) )?(?:(?:section|article) )?\d+[A-Za-z]?", v, re.I)
                   and not v.isdigit() for v in parts):
            return None
    elif re.search(r"\b(?:salary|wage|wages|paycheck|overtime)\b", query, re.I) and not re.search(
            r"\b(?:income tax|divorce|loan|garnish|pension|bonus|freelance|notice period|tax|GST|section|article)\b", query, re.I):
        if explicit - {"wages"}:
            return None
        if re.search(r"not paid|hasn.t paid|didn.t pay|unpaid|pending|delayed|late salary|salary delay|haven.t been paid|withheld|not received", query, re.I):
            parts = ["wages Section 17", "wages Section 45"]
        elif re.search(r"\b(?:overtime|extra hours)\b", query, re.I):
            parts = ["wages Section 14"]
        elif re.search(r"\bminimum\b", query, re.I):
            parts = ["wages Section 5"]
        elif re.search(r"\bdeductions?\b", query, re.I):
            parts = ["wages Section 18"]
        elif re.search(r"\b(?:equal pay|gender|discrimination)\b", query, re.I):
            parts = ["wages Section 3"]
        elif re.search(r"\b(?:monthly|due|deadline|when)\b", query, re.I):
            parts = ["wages Section 17"]
    elif re.search(r"\b(?:privacy|puttaswamy)\b", query, re.I) and not explicit - {"puttaswamy","constitution"}:
        if re.search(r"\b(?:data protection|policy|fees|damages|company|GDPR)\b", query, re.I):
            return None
        if re.search(r"\b(?:article|section)\s*\d", query, re.I) and not re.fullmatch(
                r"(?:what is |explain )?(?:right to )?privacy under article 21\??", query, re.I):
            return None
        parts = ["puttaswamy Order paragraph 2(iii)"]
        if "article 21" in query.lower():
            parts.append("Article 21")
    if not parts:
        return None
    results = [answer_query(q, corpus, category=req.category, jurisdiction=req.jurisdiction,
                            act_id=req.act_id) for q in parts]
    if not all(r["citations"] for r in results):
        return answer_query("", corpus)
    combined = results[0]
    claims = [claim for r in results for claim in r["claims"]]
    citations = [c for r in results for c in r["citations"]]
    if len({c["citation_id"] for c in citations}) != len(citations):
        return None
    lines = []
    for i, (claim, source) in enumerate(zip(claims, citations, strict=True), 1):
        lines.append(f"{claim['text']} [{i}]\n{source['title']} · {source['section']}")
    lines.extend(combined["limitations"])
    if len(parts) == 2 and parts[0] == "wages Section 17":
        lines.append("Are you paid monthly, fortnightly, weekly or daily? I can explain the general rule, but I cannot confirm local deadlines from this edition.")
    return {**combined, "citations": citations, "sources": citations, "claims": claims,
            "answer": "\n\n".join(lines), "retrieval_version": "publication-composite-v1"}


# Prompts are scoped to a cited source. The new turn runs through the full eligibility checks.
RELATED = {
    ("ipa","Section 4"): [("What is a partnership at will?", "IPA 7"), ("What duties do partners have?", "IPA 9")],
    ("ipa","Section 9"): [("What if a partner commits fraud?", "IPA 10")],
    ("tpa","Section 122"): [("How is a gift transferred?", "TPA 123"), ("What if one recipient declines?", "TPA 125")],
    ("tpa","Section 123"): [("What counts as a gift?", "TPA 122")],
    ("sra","Section 37"): [("What is a mandatory injunction?", "SRA 39"), ("What is preventive relief?", "SRA 36")],
    ("sga","Section 4"): [("How is a sale contract made?", "SGA 5"), ("How is the price fixed?", "SGA 9")],
    ("sga","Section 31"): [("When is payment due?", "SGA 32"), ("What counts as delivery?", "SGA 33")],
    ("aca","Section 7"): [("How many arbitrators?", "ACA 10"), ("When does arbitration start?", "ACA 21")],
    ("aca","Section 10"): [("Who chooses the place?", "ACA 20"), ("Which language can we use?", "ACA 22")],
    ("aca","Section 21"): [("How is the procedure chosen?", "ACA 19"), ("What is equal treatment?", "ACA 18")],
    ("lsa","Section 13"): [("See some eligibility categories", "LSA 12")],
    ("lsa","Section 12"): [("How is eligibility assessed?", "LSA 13")],
    ("rti","Section 6"): [("When should I get a reply?", "RTI 7"), ("Who can ask?", "RTI 3")],
    ("rti","Section 7"): [("How do I file?", "RTI 6"), ("What about copyright?", "RTI 9")],
    ("wages","Section 17"): [("Who can file a claim?", "wages 45"), ("What about deductions?", "wages 18")],
    ("wages","Section 45"): [("When is salary due?", "wages 17")],
    ("ica","Section 10"): [("What is free consent?", "ICA 14"), ("Who can enter a contract?", "ICA 11")],
    ("ica","Section 14"): [("What counts as consent?", "ICA 13"), ("What if both parties are mistaken?", "ICA 20")],
    ("bnss","Section 38"): [("How long can police hold someone?", "BNSS 58"), ("Must the family be told?", "BNSS 48")],
    ("bnss","Section 58"): [("Can I meet a lawyer?", "BNSS 38"), ("What are the grounds for arrest?", "BNSS 47")],
    ("bns","Section 303"): [("What is snatching?", "BNS 304"), ("What is the penalty?", "punishment for theft")],
    ("constitution","Article 21"): [("What about privacy?", "privacy under Article 21"), ("What about arrest?", "Article 22")],
    ("puttaswamy","Order paragraph 2(iii)"): [("Read Article 21", "Article 21")],
    ("bsa","Section 57"): [("Compare primary and secondary evidence", "Compare BSA 57 and BSA 58")],
}


def related_questions(sources):
    options = []
    for s in sources:
        for label, query in RELATED.get((s["act_id"],s["section"]), []):
            if not any(o["query"] == query for o in options):
                options.append({"label":label,"query":query})
    return options[:3]


def followup_query(question, previous):
    if not previous or re.search(r"\d", question):
        return question
    q = question.lower().strip(" ?.!")
    options = related_questions([p.citation() for p in previous])
    for option in options:
        if q == option["label"].lower().strip(" ?.!"):
            return option["query"]
    if {p.act_id for p in previous} == {"rti"}:
        if re.fullmatch(r"(?:what about |and |what is )?(?:the )?(?:deadline|response time|time limit|life or liberty|urgent requests|emergencies)", q):
            return "RTI Section 7"
        if re.fullmatch(r"(?:do i (?:have|need) to |must i )?(?:give|provide) (?:any |a )?reasons?", q):
            return "RTI Section 6"
    if {p.act_id for p in previous} == {"wages"}:
        if re.fullmatch(r"(?:i am paid |i get paid |paid )?(daily|weekly|fortnightly|monthly)(?: in [a-z ]{2,30})?", q):
            return "Quote wages Section 17"
        if re.fullmatch(r"(?:who|where|how) (?:do i|can i|can) (?:file|claim|apply|complain)(?: a claim| it)?", q):
            return "wages Section 45"
    return question


def canonical_history(messages, corpus):
    """Treat user-supplied chat metadata as untrusted even on reload or export."""
    safe = []
    for message in messages:
        if not isinstance(message, dict):
            continue
        m = dict(message)
        if "sources" in m:
            resolved = []
            for candidate in m["sources"] if isinstance(m["sources"],list) else []:
                key = candidate.get("citation_id") if isinstance(candidate,dict) else None
                p = corpus.passages.get(key) if corpus and isinstance(key,str) else None
                if p and m.get("role") == "assistant":
                    resolved.append(p.citation())
            m["sources"] = resolved
        if "suggestions" in m:
            m["suggestions"] = related_questions(m.get("sources",[]))
        safe.append(m)
    return safe
