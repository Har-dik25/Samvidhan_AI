"""
Statutory Transmutation Matrix and Landmark Judicial Precedents Data.
Maps IPC/CrPC/IEA to BNS/BNSS/BSA 2023 with legislative diffs, penalties,
and constitutional precedent nodes/edges for visual knowledge graphs.
"""
from typing import List, Dict, Any, Optional

ENHANCED_LEGAL_COMPARISONS: List[Dict[str, Any]] = [
    # ─── BNS vs IPC (Substantive Criminal Law) ───
    {
        "category": "Criminal (Offences against Human Body)",
        "oldCode": "IPC § 302",
        "newCode": "BNS § 103(1)",
        "oldTitle": "Punishment for Murder",
        "newTitle": "Punishment for Murder & Mob Lynching",
        "oldText": "Whoever commits murder shall be punished with death, or imprisonment for life, and shall also be liable to fine.",
        "newText": "(1) Whoever commits murder shall be punished with death or imprisonment for life, and shall also be liable to fine.\n(2) When a group of five or more persons acting in concert commits murder on the ground of race, caste, community, sex, place of birth, language, or personal belief, each member shall be punished with death or imprisonment for life and fine.",
        "changes": "Introduced explicit capital offence for mob lynching and group hate crimes under Section 103(2).",
        "severity": "Capital / Life Imprisonment",
    },
    {
        "category": "Criminal (Offences against Human Body)",
        "oldCode": "IPC § 304",
        "newCode": "BNS § 105",
        "oldTitle": "Culpable Homicide not amounting to Murder",
        "newTitle": "Punishment for Culpable Homicide",
        "oldText": "Punished with imprisonment for life, or imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine.",
        "newText": "Whoever commits culpable homicide not amounting to murder shall be punished with imprisonment for life or imprisonment of either description up to ten years, and fine.",
        "changes": "Renumbered from 304 to 105. Retained two-tier penalty structure based on intention vs knowledge.",
        "severity": "Life Imprisonment / 10 Years",
    },
    {
        "category": "Criminal (Negligence & Rash Acts)",
        "oldCode": "IPC § 304A",
        "newCode": "BNS § 106",
        "oldTitle": "Causing Death by Negligence",
        "newTitle": "Causing Death by Negligence & Hit-and-Run",
        "oldText": "Whoever causes the death of any person by doing any rash or negligent act not amounting to culpable homicide, shall be punished with imprisonment up to two years, or fine, or both.",
        "newText": "(1) Causing death by rash/negligent act: Imprisonment up to five years and fine.\n(2) Hit-and-Run: Whoever escapes without reporting the incident to a police officer or magistrate soon after the incident shall be punished with imprisonment up to ten years and fine.",
        "changes": "Major Enhancement: Basic negligence increased from 2 years to 5 years. Severe 10-year hit-and-run penalty created in Section 106(2).",
        "severity": "5 Years / 10 Years for Hit-and-Run",
    },
    {
        "category": "Criminal (General Exceptions)",
        "oldCode": "IPC § 84",
        "newCode": "BNS § 22",
        "oldTitle": "Act of a Person of Unsound Mind (Insanity)",
        "newTitle": "Act of a Person of Unsound Mind",
        "oldText": "Nothing is an offence which is done by a person who, at the time of doing it, by reason of unsoundness of mind, is incapable of knowing the nature of the act, or that he is doing what is either wrong or contrary to law.",
        "newText": "Nothing is an offence which is done by a person who, at the time of doing it, by reason of unsoundness of mind, is incapable of knowing the nature of the act, or that he is doing what is either wrong or contrary to law.",
        "changes": "Verbatim retention of McNaughten rules under modern Section 22 BNS.",
        "severity": "Complete General Defence / Acquittal",
    },
    {
        "category": "Criminal (State Security & Sovereignty)",
        "oldCode": "IPC § 124A",
        "newCode": "BNS § 152",
        "oldTitle": "Sedition",
        "newTitle": "Acts Endangering Sovereignty, Unity and Integrity of India",
        "oldText": "Whoever by words, either spoken or written, or by signs, or by visible representation, or otherwise, excites or attempts to excite disaffection towards the Government established by law...",
        "newText": "Whoever, purposely or knowingly, by words spoken or written, or by signs, or by visible representation, or by electronic communication or by use of financial means, excites or attempts to excite secession or armed rebellion or subversive activities, or endangers sovereignty, unity and integrity of India...",
        "changes": "Repealed archaic colonial 'Sedition'. Replaced with targeted provisions against armed rebellion, secession, and electronic subversion.",
        "severity": "Life Imprisonment or up to 7 Years",
    },
    {
        "category": "Criminal (Sexual Offences)",
        "oldCode": "IPC § 375 / 376",
        "newCode": "BNS § 63 / 64",
        "oldTitle": "Rape & Punishment for Rape",
        "newTitle": "Rape & Gang Rape Provisions",
        "oldText": "Punished with rigorous imprisonment not less than ten years, which may extend to imprisonment for life, and fine.",
        "newText": "Consolidated sexual offences under Chapter V. Section 69 creates a specialized offence for deceitful sexual intercourse (false promise of marriage/employment).",
        "changes": "New offence for sex on deceitful promise of marriage (S. 69 BNS). Gang rape of minor punishable with death or life imprisonment.",
        "severity": "Rigorous 10 Years to Death",
    },
    {
        "category": "Criminal (Organized Crime & Terrorism)",
        "oldCode": "IPC (No Direct Provision - State MCOCA)",
        "newCode": "BNS § 111 & 113",
        "oldTitle": "Organized Crime / Terrorist Acts (State Acts)",
        "newTitle": "Organized Crime & Terrorist Acts in General Law",
        "oldText": "No central IPC section existed; relied on Special State Acts like MCOCA, KCOCA, or central UAPA.",
        "newText": "Codified Organized Crime (S. 111) and Terrorist Acts (S. 113) directly within the general substantive penal code.",
        "changes": "Nationalization of organized syndicate crime and economic fraud into standard penal law.",
        "severity": "Death or Life Imprisonment + ₹5-10 Lakh Fine",
    },
    {
        "category": "Criminal (Offences against Property)",
        "oldCode": "IPC § 420",
        "newCode": "BNS § 318(4)",
        "oldTitle": "Cheating and dishonestly inducing delivery of property",
        "newTitle": "Cheating & Aggravated Cheating",
        "oldText": "Whoever cheats and thereby dishonestly induces the person deceived to deliver any property, shall be punished with imprisonment up to seven years, and fine.",
        "newText": "Consolidated under Section 318. Sub-clause (4) punishes cheating inducing delivery of property with imprisonment up to seven years and fine.",
        "changes": "Substantive elements unified under BNS Section 318; definition of cheating simplified.",
        "severity": "Imprisonment up to 7 Years & Fine",
    },

    # ─── BNSS vs CrPC (Criminal Procedure) ───
    {
        "category": "Procedure (FIR & Investigation)",
        "oldCode": "CrPC § 154",
        "newCode": "BNSS § 173",
        "oldTitle": "Information in Cognizable Cases (FIR)",
        "newTitle": "Zero FIR, e-FIR & Preliminary Enquiry",
        "oldText": "Every information relating to the commission of a cognizable offence, if given orally to an officer in charge of a police station, shall be reduced to writing...",
        "newText": "Mandates Zero FIR registration at any police station with 24-hour transfer. Permits electronic FIR (e-FIR) with 3-day signature rule. Adds 14-day preliminary enquiry window for 3-7 year offences with DSP permission.",
        "changes": "Statutory codification of Zero FIR and e-FIR. Institutionalized preliminary enquiry to prevent frivolous arrests.",
        "severity": "Procedural Protection",
    },
    {
        "category": "Procedure (Arrest & Notice)",
        "oldCode": "CrPC § 41 & 41A",
        "newCode": "BNSS § 35",
        "oldTitle": "When Police May Arrest Without Warrant & Notice of Appearance",
        "newTitle": "Arrest Safeguards & Mandatory DSP Permission",
        "oldText": "Arnesh Kumar guidelines applied via judicial interpretation for offences punishable with up to 7 years.",
        "newText": "Requires DSP-rank permission prior to arresting individuals above 60 years or infirm persons for offences punishable with less than 3 years. Mandatory notice of appearance.",
        "changes": "Enhanced protection for senior citizens and medically infirm persons against arbitrary arrest.",
        "severity": "Constitutional Safeguard",
    },
    {
        "category": "Procedure (Undertrial Relief & Bail)",
        "oldCode": "CrPC § 436A",
        "newCode": "BNSS § 479",
        "oldTitle": "Maximum Period for which an Undertrial Prisoner can be Detained",
        "newTitle": "First-Time Offender Bail on 1/3rd Detention",
        "oldText": "Undertrials released on personal bond after completing one-half (1/2) of maximum sentence.",
        "newText": "First-time offenders (never convicted previously) MUST be released on bail after serving one-third (1/3rd) of the maximum imprisonment period. Jail superintendents mandated to apply for bail.",
        "changes": "Accelerated bail for first-time offenders (reduced from 50% to 33.3% of maximum sentence).",
        "severity": "Bail Right for Undertrials",
    },
    {
        "category": "Procedure (Digital Trial & Tech)",
        "oldCode": "CrPC (No Broad Video Trial Mandate)",
        "newCode": "BNSS § 530",
        "oldTitle": "Physical Trials & In-Person Evidence",
        "newTitle": "Electronic Mode for all Inquiries, Trials & Proceedings",
        "oldText": "Primarily physical court proceedings with limited video-conferencing in select high-security trials.",
        "newText": "All trials, inquiries, examination of witnesses, summons, warrants, and evidence can be conducted electronically via audio-video electronic means.",
        "changes": "Complete paperless digital court enablement across all tiers of criminal justice.",
        "severity": "Digital Modernization",
    },

    # ─── BSA vs IEA (Evidence Law) ───
    {
        "category": "Evidence (Digital & Electronic Records)",
        "oldCode": "IEA § 65B",
        "newCode": "BSA § 61 & 63",
        "oldTitle": "Admissibility of Electronic Records",
        "newTitle": "Primary vs Secondary Electronic Evidence",
        "oldText": "Section 65B mandatory certificate required for all secondary computer outputs (Arjun Panditrao rule).",
        "newText": "Section 61 recognizes original device/server as Primary Evidence without certificate. Section 63 governs secondary electronic copies requiring Section 57/63 validation certificates.",
        "changes": "Crystalized distinction between original smartphones/laptops (primary) and printouts/flash drives (secondary).",
        "severity": "Evidentiary Admissibility Standard",
    },
    {
        "category": "Evidence (Burden of Proof & Presumptions)",
        "oldCode": "IEA § 108",
        "newCode": "BSA § 111",
        "oldTitle": "Burden of Proving that Person is Alive (Civil Death)",
        "newTitle": "Presumption of Civil Death (7 Years Absence)",
        "oldText": "Burden of proving a person is alive shifts if not heard of for seven years by natural relations.",
        "newText": "Retains the statutory 7-year presumption of civil death shifting the evidentiary burden to the asserting party.",
        "changes": "Retained verbatim and harmonized into Chapter VII of BSA 2023.",
        "severity": "Statutory Presumption of Law",
    },
]

PRECENT_GRAPH_DATA: Dict[str, Any] = {
    "nodes": [
        {
            "id": "1",
            "position": {"x": 420, "y": 30},
            "data": {
                "label": "Kesavananda Bharati (1973)\nBasic Structure Doctrine",
                "topic": "Constitutional Law",
                "ratio": "Parliament cannot alter the basic structure or essential framework of the Constitution under Article 368.",
                "year": "1973",
            },
        },
        {
            "id": "2",
            "position": {"x": 180, "y": 170},
            "data": {
                "label": "Minerva Mills (1980)\nHarmony of Rights & DPSP",
                "topic": "Constitutional Law",
                "ratio": "Harmonious balance between Fundamental Rights (Part III) and Directive Principles (Part IV) is part of Basic Structure.",
                "year": "1980",
            },
        },
        {
            "id": "3",
            "position": {"x": 440, "y": 170},
            "data": {
                "label": "Maneka Gandhi (1978)\nDue Process & Art. 21",
                "topic": "Fundamental Rights",
                "ratio": "Procedure established by law under Article 21 must be fair, just, and reasonable — not arbitrary or oppressive.",
                "year": "1978",
            },
        },
        {
            "id": "4",
            "position": {"x": 700, "y": 170},
            "data": {
                "label": "I.R. Coelho (2007)\n9th Schedule Judicial Review",
                "topic": "Constitutional Law",
                "ratio": "Laws placed in the 9th Schedule after 24 April 1973 are open to judicial review if they violate Basic Structure.",
                "year": "2007",
            },
        },
        {
            "id": "5",
            "position": {"x": 100, "y": 320},
            "data": {
                "label": "D.K. Basu (1997)\nCustodial Violence & Arrest Guidelines",
                "topic": "Criminal Procedure",
                "ratio": "Mandatory 11 guidelines for arrest and detention. Failure creates irrebuttable presumption of official misconduct.",
                "year": "1997",
            },
        },
        {
            "id": "6",
            "position": {"x": 340, "y": 320},
            "data": {
                "label": "Arnesh Kumar (2014)\nSection 41A Notice of Appearance",
                "topic": "Criminal Procedure",
                "ratio": "No automatic arrest for offences punishable with up to 7 years without written reasons and S. 41A CrPC compliance.",
                "year": "2014",
            },
        },
        {
            "id": "7",
            "position": {"x": 570, "y": 320},
            "data": {
                "label": "Lalita Kumari (2014)\nMandatory FIR Registration",
                "topic": "Criminal Procedure",
                "ratio": "Registration of FIR under Section 154 CrPC (Section 173 BNSS) is mandatory if cognizable offence is disclosed.",
                "year": "2014",
            },
        },
        {
            "id": "8",
            "position": {"x": 790, "y": 320},
            "data": {
                "label": "Sharad Birdhichand (1984)\nPanchsheel of Circumstantial Evidence",
                "topic": "Evidence Law",
                "ratio": "Five golden principles for conviction on circumstantial evidence: the chain must be fully established with no hypothesis of innocence.",
                "year": "1984",
            },
        },
        {
            "id": "9",
            "position": {"x": 440, "y": 460},
            "data": {
                "label": "Arjun Panditrao (2020)\nElectronic Evidence Section 65B",
                "topic": "Digital Evidence",
                "ratio": "Secondary electronic evidence requires mandatory statutory certification under S. 65B IEA / S. 63 BSA.",
                "year": "2020",
            },
        },
    ],
    "edges": [
        {"id": "e1-2", "source": "1", "target": "2", "label": "Reaffirmed by"},
        {"id": "e1-3", "source": "1", "target": "3", "label": "Expanded to Art. 21"},
        {"id": "e1-4", "source": "1", "target": "4", "label": "Applied to 9th Sched."},
        {"id": "e3-5", "source": "3", "target": "5", "label": "Life & Liberty Shield"},
        {"id": "e5-6", "source": "5", "target": "6", "label": "Arrest Safeguards"},
        {"id": "e5-7", "source": "5", "target": "7", "label": "FIR Mandate"},
        {"id": "e3-9", "source": "3", "target": "9", "label": "Fair Trial Standards"},
    ],
}


def search_comparisons(query: Optional[str] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
    """Filter comparisons by search term and/or category."""
    results = ENHANCED_LEGAL_COMPARISONS
    if category and category.upper() != "ALL":
        results = [item for item in results if item["category"].upper().startswith(category.upper())]
    if query and query.strip():
        q = query.strip().lower()
        results = [
            item
            for item in results
            if q in item["oldCode"].lower()
            or q in item["newCode"].lower()
            or q in item["oldTitle"].lower()
            or q in item["newTitle"].lower()
            or q in item["changes"].lower()
            or q in item["category"].lower()
        ]
    return results
