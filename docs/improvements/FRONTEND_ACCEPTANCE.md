# Frontend implementation and acceptance

See [the latest private pilot report](../PRIVATE_RELEASE.md) for subsequent assistant, document, language and release changes. The following earlier acceptance notes are historical.

## Public website and onboarding

The public home, interactive tour, searchable help centre, privacy and terms pages share desktop/mobile navigation and a footer. The status page checks API liveness and research readiness separately. New accounts can choose a first research or matter workflow. Protected links retain their intended destination through sign-in. The private task planner filters open/completed tasks across the caller's active matters and allows completion or reopening through the matter API.

Browser tests cover the guest tour, mobile navigation and reflow, help filters, status refresh, registration, onboarding and planner updates alongside the research and export workflow. The release passed frontend lint, four stream tests, 19 backend tests and the Chromium workflow. The current production bundle measures 81.80 kB of JavaScript and 5.08 kB of CSS compressed with gzip.

The working release covers the signed-in statutory research desk, private matter files and source-linked research memos. The frontend specification was recovered from Downloads and copied into this directory. The five earlier planning documents remain in [Samvidhan_AI_Improvements](../../Samvidhan_AI_Improvements). This checkout has no Git repository metadata, so no migration branch was created.

## Implemented workflows

| Area | Available to the user |
| --- | --- |
| Session and navigation | Login, registration, protected deep links, browser back/forward, session listing and revocation, cross-tab logout, help and privacy pages. Server checks resource ownership on each protected request. |
| Desk and layout | Recent owner-scoped conversations and active matters, real saved-source count and corpus coverage, keyboard destination finder, collapsible desktop navigation, mobile navigation dialog and responsive evidence dossier. The settings page controls navigation width, theme, reading size, guided desk mode and the send shortcut. |
| Assistant | Authenticated POST stream, cancel/retry, scoped history, search, rename, archive/restore, delete and explicit copy to another owned matter. Responses retain their status and citations. Concurrent versioned writes can report a conflict. Act, jurisdiction and as-of date are supported. A follow-up referring to the same Act can resolve an earlier citation in the same authorized chat. |
| Evidence | Inline citation opens the reviewed source by its stable ID. Deep-linked source reader includes supplied span, official publication, effective dates, version, find-in-passage, bookmark, and consent-aware correction reporting. |
| Library and search | Browse reviewed Acts, filter versions, search within an Act, search across reviewed passages by text, Act, provision, jurisdiction, category and applicable date. Results support sorting and pagination. Queries travel in POST bodies. |
| Matters | Reviewed intake before creation, edit/archive/restore/delete, material date, private notes and user-entered facts, scoped conversations, manually dated preparation tasks with completion tracking. |
| Memos | Export a conversation as text. Open a cited Markdown draft, edit/redact, save numbered revisions, inspect earlier versions and preview the exported content. Writes check the previous revision. Drafts stay private to the conversation owner. |

## API contracts

Paths below are relative to the frontend API base (default `/api`, stripped by Vite/nginx). FastAPI also exposes versioned aliases for workspace resources. Consult the running OpenAPI schema for exact validation and error responses.

| API | Contract |
| --- | --- |
| `GET /dashboard`, `GET /capabilities` | Recent items, user-scoped saved count, supported research operations and admitted passage count. |
| `POST /stream` | Accepts a question and optional matter/chat ID, Act, jurisdiction and date. Emits SSE sources, validated answer content and terminal result. |
| `GET/POST /matters`, `GET/PATCH/DELETE /matters/{id}` | Owner-scoped intake and matter lifecycle. The archive filter selects inactive records. |
| `GET/POST /matters/{id}/chats`, `GET/POST /chats`, `GET/PATCH/DELETE /chats/{id}` | Filed and unfiled conversations. A new version-aware save sends expected revision zero. A conflict returns 409. |
| `GET /library`, `GET /library/{act_id}`, `GET /sources/{citation_id}`, `POST /research/search` | Register-backed sources and filtered search. Missing or withdrawn sources return an unavailable response. |
| `GET/POST /saved`, `DELETE /saved/{id}`, `GET/POST /corrections` | Private saved sources and correction reports. Free-text comments require consent. |
| `GET /auth/sessions`, `DELETE /auth/sessions/{id}` | List and revoke only the caller's sessions. |
| `GET/POST /matters/{id}/tasks`, `PATCH /matters/{id}/tasks/{task_id}` | User-entered tasks and optional confirmed dates. No automatic legal deadline calculation. |
| `GET/POST /chats/{id}/memo` | Read the current or selected revision and save edited Markdown with expected-version checks. |

## Verification

- Secure-shell phase: existing 16 Python regressions passed and targeted shell lint passed.
- Streaming phase: four Node tests passed for split UTF-8, split frames, multiline payloads, incomplete/malformed responses and terminal-event handling.
- Integrated release: 19 backend tests passed, frontend lint passed, four stream tests passed, and the production build succeeded. Vite measured the main JavaScript at 77.55 kB gzip and CSS at 3.44 kB gzip. One dependency deprecation warning remains in the Python test client.
- The Chromium browser suite ran against real local API and SQLite instances with an isolated synthetic source register. It exercised registration, reviewed intake, matter switching during a delayed stream, chat persistence, citation navigation, bookmarking, correction reporting, filtered search, task completion, memo editing/export and two-tab logout. No test fixture enters the live corpus.
- Axe reported zero matching WCAG A/AA violations on the tested dashboard, assistant and dark settings screens. The dashboard fit 360, 768, 1024 and 1440 px viewports without horizontal page overflow. The mobile navigation dialog restored keyboard focus on Escape.
- Live smoke test confirmed that the frontend serves the updated shell and that anonymous dashboard requests return 401. The local register currently admits zero passages.

Reproduce with `python -m pytest server/tests` at the root, then `npm ci`, `npm run lint`, `npm test` and `npm run build` in `client`. With Playwright and Chromium installed, run `node tests/e2e/workspace.cjs` from the root. `PLAYWRIGHT_MODULE`, `TEST_PYTHON` and `CHROME_PATH` optionally select the local runtimes. The workflow in `.github/workflows/ci.yml` installs the browser runner separately.

## Pending dependencies and partial coverage

- The seven bundled compilations remain quarantined. Public legal use requires authorized originals, reviewer-approved versions and a held-out legal evaluation.
- Secure file storage, malware scanning, sandboxed parsing, OCR quality review and document-span validation are pending. Uploads, document Q&A and contract review have no live UI or ingestion endpoint.
- Research memos support explicit revision saves. Reviewed drafting templates, autosave, DOCX/PDF export and contract redlines are pending.
- Verified judgments, statutory mappings, treatment history, multilingual answer evaluation, legal glossary, and reviewer-approved amendment feeds are pending. Guided mode offers interface guidance in English.
- The workspace supports individual accounts. Organization membership, shared matters, admin operations, outbound notifications, recovery email and billing require additional services.
- Reader surfaces show approved excerpts. Side-by-side amendment comparison, full judgment/PDF highlighting and independent reviewer acceptance are pending. Large corpus/chat list pagination needs further load testing.
- Full assistive-technology testing, all-screen accessibility review, other browser engines, representative Core Web Vitals, secure deployment and external pilot review remain open. Local checks establish no production certification.
