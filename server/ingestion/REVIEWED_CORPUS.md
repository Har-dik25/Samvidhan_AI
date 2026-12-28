# Reviewed statutory corpus

The reviewed pipeline reads UTF-8 statute text and a trusted reviewer-controlled register. `SOURCE_REGISTER_PATH` selects the register. `DATASET_PATH` selects its source directory. Only approved entries enter the reviewed index or the holdout evaluation. Keep the register and source directory read-only for the API process.

## Workspace publication lookup

When the default register has no approved passages, the workspace serves a separate checksum-pinned catalog in `publications.json`. Explicit source register or dataset overrides, `HUMAN_REVIEW_ONLY=true`, or a populated reviewed register disable that fallback. A failed register validation stops loading. Set strict mode for deployments requiring reviewer approval. The optional required hybrid index remains a readiness dependency.

The catalog contains 130 excerpts across 129 distinct statute and judgment references. The Indian Partnership Act and Transfer of Property Act copies are government-hosted snapshots with unverified consolidation dates. The Andhra Pradesh High Court copy of the Sale of Goods Act and Supreme Court Legal Services Committee copy of the Specific Relief Act lack verified consolidation dates. The government copy of the Legal Services Authorities Act and the Bombay High Court copy of the Arbitration and Conciliation Act do not establish current consolidation dates. Section 12 of the first Act and Sections 7 and 22 of the second are partial extracts. The 2019 Consumer Protection Act Gazette is hosted by West Bengal Consumer Affairs. The Puducherry government hosts the Information Technology Act copy, whose consolidation date is unverified. The Constitution edition is dated 10 September 2026. The three criminal statutes use the 25 December 2023 Gazette editions. The Central Information Commission RTI copy is dated 1 February 2011. The CAG Indian Contract Act copy has no verified consolidation date. The Code on Wages is the 8 August 2019 publication. The privacy judgment cites the order of the Supreme Court dated 24 August 2017 on PDF page 546. Plain-language notes in `plain_language.json` and unofficial Hindi and Hinglish versions in `translations.json` are part of the pinned catalog and require human validation. The PDF comparison checks the underlying quotes only. These snapshots omit material including some explanations, exceptions and amendments. Dates identify editions only. Date-filtered research excludes these excerpts. Citations use physical PDF page numbers and character offsets within normalized page text, with headers and marginal notes removed at page joins.

For reproduction, place the sixteen PDFs at the URLs recorded in the catalog under `data/` using the URL filenames. Run `python server/ingestion/verify_publications.py` with pypdf to check file digests and normalized text on the cited pages. The builder uses pypdfium2. Rebuilding with `python server/ingestion/build_publications.py` replaces the catalog. Inspect any differences and repeat independent verification before updating the digest in reviewed_corpus.py. New editions need separate review of page boundaries and legal changes.

The publication regression suite exercises citation selection, missing provisions, comparison handling and isolation through the authenticated API. All ten newly added sections have tests for page links, English source identity and Hindi and Hinglish note association. These checks do not measure translation quality or general model accuracy. Expert review and an independent held-out evaluation remain pending.

## Seven quarantined compilations

All seven entries record the SHA-256 of the local bytes. The local BSA headings at lines 32, 41 and 53 disagree with the published headings. The India Code copy lists section 57 as “Primary evidence”, section 58 as “Secondary evidence”, and section 63 as “Admissibility of electronic records”. The legacy golden answers about messaging and CCTV repeat the disputed certificate description. Their contents require independent review. [India Code publication, chapter V](https://www.indiacode.nic.in/bitstream/123456789/20063/1/a2023-47.pdf#page=26)

## Recording an approved version

Use schema version 1 and a `documents` array. For each approved entry supply these fields.

| Fields | Meaning |
| --- | --- |
| `review_status`, `reviewer_id`, `reviewed_at` | Set status to `approved` only after the designated reviewer checks accuracy, coverage, source rights and applicability. Retain their identity and review date. |
| `act_id`, `title`, `aliases` | Stable Act identity, published title and an optional array of search aliases. Use bns, bnss, bsa, ipc, crpc, iea or constitution for the built-in aliases. |
| `document_type`, `jurisdiction`, `category` | The pilot supports `statute` and requires verified jurisdiction and category. |
| `source_url`, `publisher`, `access_terms`, `retrieved_at` | Direct official version URL, publisher, recorded permissions and retrieval date. The current register accepts India Code, the Legislative Department and e-Gazette hosts. Keep the permitted originals with the review record. |
| `path`, `sha256` | Dataset-relative path and SHA-256 of the exact UTF-8 transcription bytes checked by the reviewer. Store each amended version at a fresh path. |
| `effective_from`, `effective_to` | ISO dates. The start is inclusive. The end is exclusive. A null end represents an open interval. An unknown start keeps the source pending. |
| `spans` | Array of dictionaries with `section` (for example `Section 1`), `locator` (official page or paragraph), and integer `start` and `end` (zero-based Unicode character offsets, end exclusive). Count line endings as decoded from the file, including carriage returns. Preserve exceptions and split long provisions only at reviewed boundaries. |

Run `python server/scripts/ingest_all.py` from the repository root to validate the register, hashes, dates and source spans. Restart the API after publishing reviewed data. Exact lookups use statute, provision and effective interval. Other questions receive relevant quotations with limitations. Independent legal-quality evaluation is pending.

## Optional hybrid index

Use Python 3.11 or 3.12 and install `python -m pip install -r requirements-retrieval.txt` in the environment that builds and serves the optional index.

Install the retrieval dependencies and provision model files, then run `python server/scripts/build_index.py`. It creates a separate generation under `INDEX_PATH/reviewed` and atomically replaces `current.json` after checking the stored passage IDs and rechecking the corpus version. Prior generation directories remain available. Back up each accepted pointer with its approved register, documents and model versions for coordinated restoration. Reviewed sparse search and exact lookup work without a dense index. Legacy chunk files and pickled indexes are excluded from the serving path.
