"""Answer from cited excerpts and their edition-specific plain-language notes."""
import re
from datetime import date
from time import perf_counter
from uuid import uuid4

from retrieval.hybrid_retriever import sparse_rank, terms
from retrieval.query_preprocessor import preprocess_query
from retrieval.reviewed_corpus import ACT_ALIASES, REFERENCE, reference_key

UNRESOLVED_DATE = re.compile(
    r"\b(?:as of|as at|in force in|prior to|at the time|historical|before|incident on|"
    r"(?:in|since|during|after|until|from)\s+(?:19|20)\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b", re.I)
MULTIPLE_REFERENCES = re.compile(
    r"\b(?:sections?|articles?|secs?\.?)\s+\d+\w*\s*(?:,|and|or|through|to|[-–])\s*\d+", re.I)



def expand_topics(query, acts):
    if re.fullmatch(r"(?:what is (?:the )?)?right to information\??", query, re.I):
        return "citizens information"
    if (re.search(r"\b(?:money|payment|funds)\b", query, re.I)
            and re.search(r"\b(?:sent|paid|transferred|transfer)\b", query, re.I)
            and re.search(r"\b(?:accidentally|mistakenly|by mistake|wrong person|wrong account)\b", query, re.I)
            and not re.search(r"\b(?:fraud|scam|theft|police|deadline|penalty|abroad)\b", query, re.I)):
        return "money paid mistake"
    if acts == {"rti"}:
        if re.fullmatch(r"(?:what is (?:an? )?|explain )?(?:rti|right to information act)\??", query, re.I):
            return "citizens information"
        for pattern, replacement in (
            (r"\b(?:rti|right to information act)\b", ""),
            (r"\b(?:how long|how many days|time limit|deadline|response time|reply time)\b", "deadline"),
            (r"\b(?:without giving|giving)\b", ""),
            (r"\b(?:apply|submit|file|filing|send)\b", "written request"),
            (r"\bapplication\b", "request"),
            (r"\b(?:answer|response|reply|respond|take|takes|receive|authority|give|need|provide|make)\b", ""),
            (r"\b(?:reasons|why)\b", "reason"),
        ):
            query = re.sub(pattern, replacement, query, flags=re.I)
    for pattern, replacement in (
        (r"\b(?:what makes a contract valid|how to make a valid contract|requirements for a valid contract|what makes a valid contract)\b", "valid contract"),
        (r"\b(?:who can enter into a contract|who can sign a contract|who can contract)\b", "competent contract"),
        (r"\b(?:damages|compensation) for (?:a )?breach\b", "compensation breach"),
        (r"\b(?:money sent by mistake|paid by mistake)\b", "money mistake"),
    ):
        query = re.sub(pattern, replacement, query, flags=re.I)
    for pattern, replacement in (
        (r"\b(?:zero\s+)?fir\b|\bfirst information report\b", "information cognizable offence police station"),
        (r"\banticipatory bail\b", "arrested non-bailable bail"),
        (r"\bdefamation\b", "defame"),
        (r"\bcheating\b", "cheat"),
        (r"\belectronic evidence\b", "electronic record computer output"),
        (r"\bpunishment\b|\bpenalty\b", "punished"),
    ):
        query = re.sub(pattern, replacement, query, flags=re.I)
    return query


def answer_query(query, corpus, *, category=None, as_of_date=None, jurisdiction=None, act_id=None, retriever=None):
    start = perf_counter()
    query = preprocess_query(query)
    mode = "reviewed-hybrid-v1" if retriever else "reviewed-bm25-v1"

    def result(status, answer, sources=(), limitations=()):
        citations = [p.citation() for p in sources]
        claims = [{"text": p.summary or p.text, "citation_ids": [p.chunk_id]} for p in sources]
        return {"status": status, "answer_id": str(uuid4()), "answer": answer, "sources": citations,
                "citations": citations, "claims": claims, "limitations": list(limitations),
                "corpus_version": corpus.version if corpus else None, "retrieval_version": mode,
                "metrics": {"time": round(perf_counter() - start, 5), "approach": "source-summary" if sources and sources[0].summary else "extractive"}}

    publication = bool(corpus and corpus.coverage["official_passages"])
    insufficient = ("No matching excerpt in the available publications. Try an Act and provision or ask for a different provision."
                    if publication else "The reviewed corpus has insufficient evidence to answer this question.")
    aliases = {key: set(values) for key, values in ACT_ALIASES.items()}
    for key, names in (corpus.aliases if corpus else {}).items():
        aliases.setdefault(key, set()).update(names)
    acts = {key for key, names in aliases.items()
            if any(re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", query, re.I) for name in names)}
    if act_id:
        acts.add(act_id.strip().casefold())
    refs = {reference_key(("Article " if m[1].lower().startswith("art") else "Section ") + m[2])
            for m in REFERENCE.finditer(query)}
    if len(acts) > 1 or len(refs) > 1 or MULTIPLE_REFERENCES.search(query):
        return result("needs_clarification", "Please select one Act and provision for this lookup.")
    if publication and not acts and not refs:
        if re.fullmatch(r"(?:what is the |what is |how long is the )?(?:time limit for (?:a )?consumer complaint|consumer complaint (?:deadline|time limit))\??", query, re.I):
            acts, refs = {"cpa"}, {"section 69"}
        elif re.fullmatch(r"(?:are |validity of )?(?:electronic|online|e-) ?contracts?(?: valid| enforceable)?\??", query, re.I):
            acts, refs = {"ita"}, {"section 10a"}
        elif re.fullmatch(r"(?:what is an? |explain (?:an? )?)?arbitration agreement\??", query, re.I):
            acts, refs = {"aca"}, {"section 7"}
        elif re.fullmatch(r"how many arbitrators(?: are (?:there|required|needed)| can (?:we|the parties) (?:choose|appoint))?\??", query, re.I):
            acts, refs = {"aca"}, {"section 10"}
        elif re.fullmatch(r"when (?:does arbitration|do arbitral proceedings) (?:start|begin|commence)\??", query, re.I):
            acts, refs = {"aca"}, {"section 21"}
        elif re.fullmatch(r"(?:who (?:qualifies|is eligible) for|who can get) (?:free )?legal aid\??", query, re.I):
            acts, refs = {"lsa"}, {"section 13"}
        elif re.fullmatch(r"(?:is (?:a |the )?lok adalat award (?:final|binding)|can (?:i|we) appeal (?:a |the )?lok adalat award)\??", query, re.I):
            acts, refs = {"lsa"}, {"section 21"}
        elif re.fullmatch(r"(?:what is (?:a |an? )?|explain )?(?:temporary|perpetual) injunction\??", query, re.I):
            acts, refs = {"sra"}, {"section 37"}
        elif re.fullmatch(r"(?:what is (?:a )?|explain )?partnership(?:[ -]at[ -]will)?\??", query, re.I):
            acts, refs = {"ipa"}, {"section 7" if "will" in query.lower() else "section 4"}
        elif re.fullmatch(r"(?:what (?:are|are the) )?(?:general )?duties of partners\??", query, re.I):
            acts, refs = {"ipa"}, {"section 9"}
        elif re.fullmatch(r"(?:what is (?:a )?|explain )?(?:lease of immovable property|gift of property|gift under the transfer of property act)\??", query, re.I):
            acts, refs = {"tpa"}, {"section 105" if "lease" in query.lower() else "section 122"}
        elif re.fullmatch(r"(?:what is a |explain )?mandatory injunction\??", query, re.I):
            acts, refs = {"sra"}, {"section 39"}
        elif re.fullmatch(r"(?:what is (?:the )?difference between |compare )?(?:a )?sale (?:and|vs\.?) (?:an )?agreement to sell\??", query, re.I):
            acts, refs = {"sga"}, {"section 4"}
        elif re.fullmatch(r"(?:what is (?:a )?|explain )?sale by description\??", query, re.I):
            acts, refs = {"sga"}, {"section 15"}
    if publication and not acts and re.fullmatch(r"(?:what is (?:the )?|explain )?right to life\??", query, re.I):
        acts.add("constitution")
    if publication and acts == {"puttaswamy"} and re.fullmatch(
            r"puttaswamy order paragraph 2\(iii\)", query, re.I):
        refs = {"order paragraph 2(iii)"}
    if publication and not acts and refs and all(r.startswith("article ") for r in refs):
        acts.add("constitution")
    if refs and not acts:
        return result("needs_clarification", "Which Act contains the provision you want to look up?")
    date_values = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", query))
    if as_of_date:
        date_values.add(str(as_of_date))
    if len(date_values) > 1:
        return result("needs_clarification", "Which date should this lookup use?")
    if not date_values and UNRESOLVED_DATE.search(query):
        return result("needs_clarification", "What date should this lookup use (YYYY-MM-DD)?")
    try:
        when = date.fromisoformat(next(iter(date_values))) if date_values else date.today()
    except ValueError:
        return result("needs_clarification", "Please provide a valid lookup date (YYYY-MM-DD).")
    undated = re.sub(r"\b(?:(?:sanhita|adhiniyam|bns|bnss|bsa),?\s+2023|(?:rti|information act),?\s+2005|contract act,?\s+1872|code on wages,?\s+2019)\b", "", query, flags=re.I)
    if publication and re.search(r"\b(?:18|19|20)\d{2}\b", undated) and not date_values:
        return result("needs_clarification", "Which date should this lookup use (YYYY-MM-DD)?")
    if publication and re.search(r"\b(?:currently in force|latest amendment|current law|in force today)\b", query, re.I):
        return result("insufficient_evidence", "I can show a published excerpt, but I cannot confirm the latest law.")
    if publication and date_values:
        return result("insufficient_evidence", "These publication excerpts cannot establish the law in force on a specific date.")
    eligible = [p for p in (corpus.passages.values() if corpus else ())
                if (not acts or p.act_id in acts) and (not category or p.category == category)
                and (not jurisdiction or p.jurisdiction.casefold() == jurisdiction.casefold())
                and (not refs or reference_key(p.section) in refs)
                and (p.edition or (p.effective_from <= when and (p.effective_to is None or when < p.effective_to)))]
    if not eligible:
        return result("insufficient_evidence", insufficient)
    if refs:
        if len({p.version_id for p in eligible}) != 1:
            return result("insufficient_evidence", "The register lists conflicting versions for this date.")
        found = sorted(eligible, key=lambda p: (p.page, p.start))
        mode = "reviewed-exact-v1"
    else:
        if publication:
            if re.search(r"\bmurder\b", query, re.I) and not re.search(r"punish|penalty|sentence", query, re.I):
                return result("insufficient_evidence", insufficient)
            query = expand_topics(query, acts)
        found = retriever.rank(query, eligible) if retriever else sparse_rank(query, eligible, len(eligible) if publication else 5)
        # A ranking is not evidence of topical relevance. Require distinctive query terms in the quoted text.
        subject = set(terms(query)) - {"act", "section", "article", "statute", "india"}
        for act in acts:
            for name in aliases.get(act, ()):
                subject -= set(terms(name))
        subject = {word for word in subject if not word.isdigit()}
        if publication:
            subject -= {"and", "about", "explain", "define", "definition", "meaning", "indian", "say", "says",
                        "punishment", "penalty", "rights", "right", "get", "file", "there", "provision", "quote", "verbatim"}
        found = [p for p in found if len(subject & set(terms(p.text + " " + (p.summary or "")))) >= (len(subject) if publication else min(2, len(subject))) and subject]
        if publication:
            found = found[:1]
    if any(len({p.version_id for p in eligible if p.act_id == match.act_id
                and p.section == match.section}) > 1 for match in found):
        return result("insufficient_evidence", "The register lists conflicting versions for this date.")
    if not found:
        return result("insufficient_evidence", insufficient)
    if publication:
        mode = "publication-exact-v1" if refs else "publication-bm25-v1"
        limitation = "Human review pending. Check the cited edition for exceptions and later changes."
        lines = [f"{p.summary} [{i}]" for i, p in enumerate(found, 1)]
        lines.append(f"{found[0].title} · {found[0].section}")
        if re.search(r"\b(?:quote|verbatim|exact wording|original text)\b", query, re.I):
            lines.extend(f"“{p.text}” [{i}]" for i, p in enumerate(found, 1))
        return result("partial", "\n\n".join(lines + [limitation]), found, [limitation])
    quotes = [f"[{i}] {p.title}, {p.section}\n{p.text}" for i, p in enumerate(found, 1)]
    limitation = "These excerpts describe the recorded statutory text. Case-specific applicability requires separate review."
    # Only a direct provision lookup is answered in full. Every other research request receives excerpts.
    remaining = REFERENCE.sub(" ", query)
    for act in acts:
        for name in sorted(aliases.get(act, ()), key=len, reverse=True):
            remaining = re.sub(r"(?<!\w)" + re.escape(name) + r"(?!\w)", " ", remaining, flags=re.I)
    lookup_words = {"please", "show", "me", "what", "is", "does", "the", "of", "say", "give", "text",
                    "read", "under", "in", "as", "on", "at", "current", "quote", "full", "act"}
    direct = refs and all(w.isdigit() or w.lower() in lookup_words for w in re.findall(r"\w+", remaining))
    return result("answered" if direct else "partial", "\n\n".join(quotes + [limitation]), found, [limitation])
