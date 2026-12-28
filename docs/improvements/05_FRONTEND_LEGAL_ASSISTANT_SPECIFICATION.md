# Samvidhan AI — Frontend & Legal Assistant Product Specification

**Implementation record:** The checklist below is the original proposed scope. The [acceptance report](FRONTEND_ACCEPTANCE.md) records implemented workflows, partial coverage and test results for this checkout.

**Status:** Proposed implementation plan; no production features implied  
**Audience:** Frontend developers, backend developers, UX designers, legal reviewers, AI coding agents  
**Companion documents:** `00_IMPROVEMENT_ROADMAP.md`, `01_DATA_AND_RAG_IMPROVEMENTS.md`, `02_BACKEND_SECURITY_AND_FRONTEND.md`, `03_TESTING_MLOPS_AND_DEPLOYMENT.md`, `04_INDUSTRY_FEATURES.md`

## 1. Objective and product principles

Transform the current React/Vite legal research prototype into a secure, accessible, evidence-grounded Indian legal assistant. Prioritize independent advocates and small law firms; offer a simplified research mode for citizens and students. A professional workspace must not imply that an AI system is a licensed lawyer or can guarantee legal outcomes.

- Make the core research workflow faster than manually switching between statutes, case judgments, notes and documents.
- Preserve provenance: original text, source URL, court/Act, applicable version and citation span must remain visible.
- Distinguish verified sources, unsupported claims, AI-generated analysis, user notes and drafts. Source existence alone does not establish that a claim is supported.
- Ask for missing jurisdiction, date and facts only when material. Never guess court outcomes, deadlines or applicability.
- Confidentiality by default. Never expose private documents in public search, analytics, URLs, shared caches or another user's workspace.
- Prefer a working feature over impressive placeholders. Hide unfinished capabilities using server-enforced feature flags; a UI flag is not authorization.
- Adopt the existing design incrementally; avoid a rewrite or unnecessary migration to Next.js.

## 2. Current implementation audit and migration targets

The observations below come from the uploaded `Samvidhan_AI.zip`, particularly `client/src` and `server/api.py`. Runtime browser behavior was not tested. New features elsewhere in this specification are proposals.

| Existing component | Observed implementation / limitation | Required upgrade |
|---|---|---|
| `client/src/App.jsx` | Mounts tri-pane layout and overlays; persists `lmr_auth` in localStorage; logout clears local auth | Authenticated routes, session bootstrap and revocation, reset private state at logout |
| `client/src/LoginSignup.jsx` | Existing authentication screen | Accessible sign-in, recovery flow when backend supports it, consistent validation and secure session flow |
| `client/src/context/AppContext.jsx` | Matters and pins in localStorage; global overlay flags; theme changes when dossier opens; engine locked to extractive | Server-backed resources, scoped state, independent theme and viewer controls, honest capability selection |
| `components/Layout/TriPaneLayout.jsx` | Existing three-pane layout | Responsive/resizable panels, mobile drawer, persistent desktop width preferences |
| `components/CenterPane/ChatInterface.jsx` | Stores recent messages in `lmr_messages`; hardcoded localhost; GET EventSource; timer-based retrieval stages | Authenticated POST stream; actual server events; isolated matter conversations; cancellation, retry and explicit errors |
| `components/LeftPane/MatterSidebar.jsx` | Matter navigation | Searchable navigation, real chat list, recent matter items, create/archive actions |
| `components/RightPane/SourceDossier.jsx` | Source excerpts and fallback display values; no reliable full-document citation coordinates in current API | Real source tabs and citations, exact passage viewer, version/authority metadata, no fabricated confidence |
| `components/BottomDock/ArgumentBuilder.jsx` | Existing pinned arguments and Markdown export | Server-backed research notes, source-linked arguments and counterarguments, editable memo export |
| `components/Overlays/CaseIntakeWizard.jsx` | Collects type/date/description | Conditional form, optional client fields, consent, fact review and real matter creation |
| `components/Overlays/IpcBnsComparator.jsx` | Embedded comparison data | Verified backend mappings, historical versions, non-equivalence and transition warnings |
| `components/Overlays/PrecedentGraph.jsx` | Prototype graph | Verified graph nodes/edges or disabled until available |
| `components/Overlays/StrategySimulator.jsx` | Prototype strategy visualization | Replace with source-grounded issue checklist, counterarguments and open questions; no success probabilities |
| `components/Overlays/StatsModal.jsx` | Existing stats UI | Measured values only, admin access where necessary, unknown/unavailable state |
| `components/Overlays/PricingModal.jsx` | Existing pricing UI | Disable until payment and entitlement systems exist |
| `components/Overlays/CommandPalette.jsx`, `ShortcutsModal.jsx` | Existing shortcut surfaces | Route-aware commands, keyboard focus and authorization checks |
| `App.css`, `index.css`, `tailwind.config.js` | Existing visual styling | Shared semantic tokens, accessible contrast, stable themes, reusable primitives |

The existing package already includes React, Vite, Tailwind, React Router, Axios, react-markdown, react-dropzone, cmdk, Lucide, Framer Motion and XYFlow. Reuse them where suitable. Add new dependencies only for a demonstrated requirement; check compatible versions before implementation. Current API exposes `/query`, GET `/stream`, `/auth/register`, `/auth/login`, `/auth/me`, `/chats` and `/stats`; the richer workflows below need new backend contracts.

## 3. Information architecture and routes

Public: `/`, `/login`, `/register`, `/privacy`, `/terms`, `/help`; recovery routes only when operational. Protected routes below are proposed.

| Route | Screen | Priority |
|---|---|---|
| `/app` | Home dashboard and recent work | P1 |
| `/app/assistant` | New general research | P0/P1 |
| `/app/assistant/:chatId` | Persisted conversation | P0/P1 |
| `/app/research` | Global legal search | P1 |
| `/app/library` | Browse Acts, sections and versions | P1 |
| `/app/library/:actId` | Act detail and table of contents | P1 |
| `/app/judgments/:judgmentId` | Full judgment and citation view | P2 |
| `/app/compare-laws` | Verified statutory mappings and versions | P2 |
| `/app/matters` | Matter index | P1 |
| `/app/matters/:matterId/:tab` | Overview, chat, facts, documents, notes, tasks, activity | P1/P2 |
| `/app/documents` | Private document library | P2 |
| `/app/documents/:documentId` | Viewer and document assistant | P2 |
| `/app/contracts/:documentId` | Contract review and version comparison | P2 |
| `/app/drafting/:draftId` | Draft editor and citation drawer | P2 |
| `/app/saved` | Bookmarks, citations, collections | P1 |
| `/app/glossary` | Searchable legal terminology | P2 |
| `/app/rights` | Plain-language rights and procedure assistant | P2 |
| `/app/calendar` | Tasks, reviewed deadlines, reminders | P2 |
| `/app/updates` | Verified legal updates | P3 |
| `/app/settings/:tab` | Profile, accessibility, language, privacy, sessions | P1 |
| `/app/admin/:tab` | Authorized admin operations | P3 |

No confidential content in route paths, query strings or page titles. Use opaque IDs and enforce resource access at the API. Unavailable routes should have honest disabled states or be hidden.

## 4. Layout, navigation and design system

### 4.1 Responsive workspace

```text
Desktop (wide)
┌──────────────────────────────────────────────────────────────────┐
│ Brand | Global search / Ctrl+K | Matter scope | Language | Profile│
├────────────────┬───────────────────────────────┬─────────────────┤
│ Navigation     │ Active workspace              │ Evidence dossier│
│ New research   │ Matter / chat title           │ Sources / facts │
│ Recent chats   │ Research response             │ Original text   │
│ Matters        │ User questions                │ Citation info   │
│ Library        │ Composer and task controls    │ Save / compare  │
├────────────────┴───────────────────────────────┴─────────────────┤
│ Optional collapsible argument / research notes panel             │
└──────────────────────────────────────────────────────────────────┘
```

Desktop: suggested sidebar width 240–280px, evidence pane 320–420px, readable center content max width 840px when appropriate. Allow resizing and collapsing, and do not force three columns on a narrow display. Tablet: sidebar rail and evidence drawer. Mobile: single content pane with navigation drawer and full-height citation sheet; composer respects safe areas and virtual keyboard. Provide a direct route to source content rather than relying only on overlays. Support deep links, back/forward navigation and refresh.

### 4.2 Visual direction

Use the existing Obsidian/Parchment concept as an optional premium dark/light theme. Never automatically change the whole application theme on citation open. A document page may have its own paper background.

| Token | Dark proposal | Light proposal |
|---|---|---|
| Canvas | `#111827` | `#F7F8FA` |
| Surface | `#1B2636` | `#FFFFFF` |
| Text | `#F1F5F9` | `#172334` |
| Muted text | `#B4C0D1` | `#526174` |
| Accent | `#D8B779` | `#79501D` |
| Border | `#354357` | `#D9E0E8` |

Suggested typography: Inter/system sans for UI; readable serif optional for original judgments; Devanagari-capable fallback for Hindi. Use 16px reading text, comfortable 1.5–1.7 line height, 4/8px spacing system, 8–12px corners. Avoid excessive gold borders, glow, animated backgrounds and tiny metadata. Validate actual color combinations for accessibility rather than assuming the palette passes. Use status text/icons in addition to color.

Build reusable `Button`, `IconButton`, `Input`, `Select`, `DateField`, `Dialog`, `Drawer`, `Tabs`, `Tooltip`, `Badge`, `Toast`, `Skeleton`, `EmptyState`, `ErrorState`, `ConfirmDialog`, `FileUpload`, `DataTable`, `CitationLink`, `SourceCard`, `LegalVersionBadge`, `ReviewStatus`, `PermissionGate` and `FeatureGate` components. Avoid stacking multiple uncontrolled modal systems. Keep a documented component gallery.

## 5. Feature requirements and acceptance criteria

### FE-01 — Dashboard and onboarding (P1)

- Role-aware onboarding: citizen/student or professional mode; this is a UX preference, not proof of professional licensing or authorization.
- Home includes new research, recent conversations, open matters, recent documents, saved citations, upcoming user-reviewed tasks and data coverage information.
- Show jurisdiction/date context and supported language coverage. Explain public vs private workspace before first confidential upload.
- Quick actions: research a provision, find judgments, explain a document, compare laws, draft a notice, create a matter. Only show enabled actions.
- Empty dashboard guides first-time users without inventing case statistics.

Acceptance: every dashboard item routes to a real authorized resource; counts match backend results; empty/loading/error states work.

### FE-02 — AI legal assistant and conversation (P0/P1)

- Persistent chat list: search, rename, archive, delete (with confirmation), duplicate into authorized matter where permitted, new chat and explicit active scope.
- Composer: multiline input, Enter/send with Shift+Enter newline (configurable), attachment picker, language, jurisdiction, incident/as-of date, legal domain, research mode, send/stop. Attachments enabled only after secure ingestion. Warn before recording/transmitting confidential speech; microphone opt-in and text alternative.
- Modes: statutory lookup, plain-language explanation, case law research, document Q&A, comparative research, issue analysis, drafting. Reflect real backend capability; do not advertise general LLM reasoning if only extractive engine exists.
- Context-aware follow-ups use authorized conversation IDs and server-selected context, not globally shared messages. Confirm before carrying confidential matter facts to another matter.
- Edit/resubmit a question as a new revision; regenerate creates a new answer version rather than silently replacing evidence. Copy answer or cited text, bookmark, report a correction, export and pin selected passage.
- Suggested follow-ups based on returned evidence and task; no misleading suggested actions for emergencies or high-stakes matters.
- Stream status events from backend: queued, searching, reranking, verifying, responding, complete, failed or cancelled. Do not invent percentages or timers. For unverified provisional tokens clearly mark draft until final verification; alternatively stream only verified answer content.
- Handle lost connection, timeout, offline, auth expiration, duplicate submission, cancellation, partial response and insufficient evidence. Offer safe retry and restore only the current authorized draft; don't store it persistently by default.
- Distinct answer states: supported, partial support, insufficient evidence, clarification needed, failure, cancellation. Do not call every answer verified.

**Answer layout:** short answer; applicable law and date/jurisdiction; material facts assumed; explanation; exceptions/limitations; cited cases if available; general practical steps; unresolved questions; original sources; review notice. For a simple definition use a compact answer; do not force empty headings. Separate factual material from inference.

Acceptance: conversations persist across login; user A cannot access user B's chat; switching matters while streaming never inserts the old answer into the new matter; stopped requests cannot continue mutating visible state; no private query appears in URL; unsupported claims are visibly qualified; keyboard and screen-reader workflows work.

### FE-03 — Evidence dossier, citations and legal reader (P0/P1)

- Inline `[1]` citations select matching source and passage. Sidebar lists source type, Act/court, section/case reference, source version, effective dates, retrieved excerpt and authority URL when available.
- Citation click scrolls/highlights exact supplied span in original HTML/PDF/text; if only truncated excerpt exists, explicitly say full source or location unavailable. Never invent a PDF page, judgment paragraph or citation identifier.
- Tabs: Sources, Original text, Related provisions, Saved notes. Allow search inside actual source, copy citation, open official source in new tab, save to research and compare versions.
- Display verification state: supported, partially supported, unverified, unavailable or conflicting; use backend claim-evidence records. Retrieval score is ranking signal, not legal accuracy/confidence. Do not default to 94%, 100% or made-up badges.
- Show date/version selection and outdated-source warning, distinguish effective date from publication date. Clearly identify summaries and translations as separate from official text.
- Sanitized Markdown and safe URL protocols; block arbitrary HTML/script and untrusted document links. External links must be validated and opened safely.

Acceptance: citations resolve to real authorized sources and associated claims; unknown metadata is shown as unavailable; source opens without changing global theme; invalid citation gracefully fails; no unsupported confidence labels.

### FE-04 — Legal research and library (P1/P2)

- Search by natural language, exact Act title/section, legal topic, court/case name, citation, and keywords. Browse Constitution articles, schedules, statutes and subordinate provisions where coverage exists.
- Filters: source type, court, jurisdiction, Act, year/date range, applicable version and language. Display active filter chips, clear all, sort and paginated results. Preserve non-sensitive preferences only.
- Act reader: table of contents, section anchors, subsections, explanations/exceptions, definitions, related provisions, amendments, original sources, current/historical versions.
- Judgment reader: court, date, case number/citation, parties when lawfully available, bench, factual background, issues, holding, reasoning and paragraph-linked source extracts where verified. Distinguish binding/persuasive and later treatment only when reliable metadata supports them.
- Provide search-within-document, bookmarks, source comparison and citation export. Show corpus coverage and data freshness; absence of search results does not imply no law exists.

Acceptance: section numbers are disambiguated by Act and version; filters apply to both keyword and semantic results; original passages are readable and deep-linkable without exposing private data.

### FE-05 — Matter and client workspace (P1/P2)

- Matter CRUD, archive/restore, assigned members, matter type, status, optional client contact fields with access controls, jurisdiction, case references and material dates. Collect minimum required information.
- Intake wizard: type -> facts/date -> jurisdiction -> optional documents -> review. Editable before final submit; backend validates; show missing facts and avoid automatic legal conclusions.
- Matter tabs: Overview, Facts & Issues, Conversations, Documents, Research, Notes, Timeline, Tasks, Activity, Members (authorized only).
- Timeline accepts user-entered events and source-linked extracted events pending confirmation. Distinguish alleged facts, user notes and verified evidence; show conflicting accounts.
- Case preparation: issue checklist, evidence inventory, open questions, alternative interpretations, source-linked arguments and next-step tasks. No generated probability of winning or predetermined legal verdict.
- Permissions: matter owner/assigned member/viewer based on backend; membership changes require authority and audit. Archive, export and deletion respect retention/legal holds where applicable.

Acceptance: matter membership checked for every operation; edits survive reload; timeline and facts are traceable to user or source; cross-matter leakage tests pass.

### FE-06 — Secure document intelligence (P2)

- Upload PDF/DOCX/TXT and images only if backend permits; drag/drop plus keyboard-accessible file input. Show allowed types, limits, upload progress, cancellation, and privacy notice. Reject unsupported/unsafe files server-side; client checks are advisory.
- Real status: uploading, scanning, queued, extracting/OCR, indexing, ready, failed, deleted. Show OCR quality warnings, retry and document version history. Prevent analysis before ingestion ready.
- Split view: original PDF/image/text on left or center; assistant on right. Page navigation, zoom, find text, thumbnails, source highlighting, select text to explain, accessibility text alternative. Use PDF viewer only after security and compatibility review; do not execute document content.
- Actions: summarize, explain selected clause, extract parties/obligations/dates/amounts, identify issues, list questions, document Q&A with page/span citations. Editable extraction review before saving to case facts.
- Compare two document versions with additions/deletions and linked passages, show parse failure rather than asserting no changes. Deletion includes clear status and retention information.
- Use server-scoped authorization on upload, search, view, download, reprocess and delete. Never send files to an external model without approved configuration and appropriate disclosure.

Acceptance: malformed or oversized files fail safely; users cannot read another matter's files; extracted facts reference original spans; scanned page uncertainty is visible; deleted documents stop being retrievable subject to documented retention behavior.

### FE-07 — Contract review and compliance workspace (P2/P3)

- Select review objective/party role and agreement type; specify jurisdiction if known. Render clause inventory with obligations, payment dates, termination, liability, indemnity, confidentiality, renewal, dispute resolution, governing law and missing-information checklist.
- Show issue severity based on documented rubric, evidence and rationale; distinguish missing clause from extraction failure. Never assert unenforceability or compliance certification without professional review.
- Side-by-side contract versions; highlighted edits; material-change summaries; suggested alternative wording as editable draft; accept/reject notes and reviewer status.
- Export review matrix: clause, source, issue, rationale, proposed revision and reviewer disposition.

Acceptance: every risk finding resolves to source text or explicitly states missing information; version comparison is reproducible; reviewer edits not overwritten by reruns.

### FE-08 — Drafting studio and research notebook (P2)

- Templates: legal notice, NDA, rental agreement, service agreement, reply to notice, case brief, research memo, RTI request and other legally reviewed templates as available. Petitions only within reviewed scope and with jurisdiction-specific caveats.
- Guided fact collection and visible placeholders for missing facts. Editable structured document with autosave, version history, undo, citation insertion, outline and preview. Use a rich-text editor if justified; plain structured Markdown is sufficient initially.
- Argument builder: issue, proposition, supporting evidence, opposing authorities, counterarguments, unresolved facts. Link to exact source; no unsourced claim labelled proven.
- Export Markdown first (existing foundation), then DOCX/PDF only with tested generation and consistent citations. Preview/redact sensitive content before export; export identifies draft status and source versions. No auto-signing, auto-sending or court filing.

Acceptance: draft content survives reload; missing required fields flagged; exports include sources and review status; generated text never silently replaces user edits.

### FE-09 — Statutory comparison and legal knowledge graph (P2/P3)

- IPC/BNS, CrPC/BNSS, IEA/BSA comparisons and future amendments with old/new provision side by side, exact text, effective periods and mapping type (equivalent, modified, split, merged, repealed, new, uncertain). Show transition rules and review status; similar text is not proof of legal equivalence.
- Date-aware search and warning when incident date is absent or ambiguous. Do not infer that the newest statute necessarily applies.
- Dynamic graph via existing XYFlow if useful: Act, provision, judgment, amendment, cites/interprets/amends relationships. Each edge has source evidence and verification status. Graph must have accessible list/table alternative; hide static demo data.

Acceptance: verified comparison data comes from API, not hardcoded frontend; each graph edge resolves to evidence; date and mapping uncertainties displayed.

### FE-10 — Citizen legal guidance, glossary and languages (P2/P3)

- Simplified mode: common legal concepts, rights and procedures, document checklists, official assistance resources and glossary. Avoid pretending to offer personalized legal representation; indicate when professional or urgent assistance may be appropriate.
- Hindi/English UI and language-specific answer options when supported. Separate UI locale, query language, answer language and original source language. Hinglish input support must be evaluated, not merely translated labels.
- Legal glossary with plain-language and formal definitions, examples, source links and related terms. Click/keyboard select a term to open definition.
- Voice input/read-aloud are optional opt-in features with clear recording indicator, stop, editable transcript and no automatic submission. Account for browser support and privacy; no voice retention by default.

Acceptance: locale selection changes all supported UI labels; original text preserved; translations clearly labeled; screen-reader and keyboard alternatives for speech.

### FE-11 — Calendar, deadlines, updates and alerts (P2/P3)

- Matter tasks, calendar list/month view, user-entered deadlines, assignments and reminders. Use explicit timezone (default Asia/Kolkata for Indian workspace, editable).
- Deadline calculator may show suggested date only if verified jurisdiction-specific rules, triggering date, exclusions, holidays, extensions and source citations are available; require user review before marking authoritative. Never silently auto-calculate from incomplete facts.
- Verified legal update feed with source, publication/effective dates, affected laws and summary. Filters and subscriptions by topic. Notifications need explicit preference and real delivery service; never simulate a sent reminder.
- Notification center, read/unread, unsubscribe, quiet preferences and minimal sensitive content in push/email previews.

Acceptance: reminders are backed by persisted scheduled tasks; uncertainty and required review visible; no fabricated amendments or notifications.

### FE-12 — Collaboration, privacy, support and administration (P1/P3)

- User settings: theme, text size, locale, keyboard shortcuts, profile, session management, notification choices, data export/deletion requests and privacy documentation.
- Organization settings: authorized membership invitations/revocation, roles, assigned matter access, billing only when implemented. Comments and shared research scoped to matter; private notes remain private if offered.
- Feedback: report bad citation, incorrect interpretation, outdated statute, missing coverage, accessibility issue. Ask consent before sharing private excerpts; allow redaction. Track review status, not promises of correction.
- Admin: corpus/index freshness, ingestion failures, feedback queue, feature availability, audited user/role actions and measured metrics. No unrestricted client-document viewer by default. Role-specific data, redacted logs, no raw prompt analytics.
- Provide help center, searchable feature guide, keyboard shortcut guide and service status based on real telemetry.

Acceptance: roles enforced server-side; invitation/session actions audited; no client names or prompts in analytics; user sees clear consent and deletion limitations.

## 6. Frontend engineering architecture

Migrate gradually to TypeScript with strict checking for new modules. Keep Vite and React Router. Prefer a small shared UI store for transient preferences and TanStack Query or equivalent for server state if justified; do not duplicate server state into global context. Use React Hook Form and schema validation where useful. Server validation remains authoritative. Suggested structure:

```text
client/src/
  app/               # routes, providers, error boundaries, app shell
  api/               # HTTP client, stream parser, generated contracts
  components/ui/     # accessible reusable primitives
  components/legal/  # citations, source cards, legal-version indicators
  features/
    auth/            # session, login, authorization-aware routes
    assistant/       # composer, conversation, answer, streaming
    research/        # search, filters, library, judgment reader
    matters/         # intake, tabs, facts, timeline, tasks
    documents/       # upload, processing, reader, document Q&A
    contracts/       # review matrix, compare
    drafting/        # editor, templates, export
    saved/           # collections, citations, notes
    updates/         # verified changes and subscriptions
    settings/        # preferences, privacy and account
    admin/           # authorized operations
  hooks/             # shared focused hooks
  i18n/              # locale resources
  styles/            # semantic tokens and global styling
  tests/             # fixtures, integration helpers
```

### API and data-state requirements

All routes below are proposed, not available in the existing server unless specifically implemented. Coordinate OpenAPI schemas with backend developers; generate typed client contracts where practical. Use same-origin `/api/v1` or environment-configured base URL, with no production localhost assumptions. Authentication uses the secure session design in document 02. CSRF defenses apply to cookie-authenticated mutations. Abort active requests and clear scoped caches on logout or identity change. Cache keys include authorized organization/matter/resource context. Do not persist sensitive queries via service worker or browser query cache. Use pagination and query cancellation.

| Proposed API | Frontend consumer |
|---|---|
| `GET /api/v1/me`, `POST /api/v1/auth/logout` | Session and identity |
| `GET /api/v1/capabilities` | Supported tools, languages, corpus coverage |
| `GET/POST /api/v1/matters` | Matter list and intake |
| `GET/PATCH /api/v1/matters/{id}` | Matter detail and authorized edits |
| `GET/POST /api/v1/matters/{id}/chats` | Conversation navigation |
| `POST /api/v1/research/stream` | Authenticated fetch-based SSE |
| `GET /api/v1/answers/{id}/citations` | Evidence dossier |
| `POST /api/v1/research/search` | Search and filters |
| `GET /api/v1/acts/{id}/versions` | Historical legal reader |
| `GET /api/v1/judgments/{id}` | Judgment viewer |
| `POST /api/v1/matters/{id}/documents` | Private upload |
| `GET /api/v1/documents/{id}/status` | Actual ingestion state |
| `POST /api/v1/documents/{id}/analysis` | Document intelligence |
| `POST /api/v1/contracts/compare` | Contract review |
| `GET/POST /api/v1/drafts` | Drafting workspace |
| `GET/POST /api/v1/saved` | Research collections |
| `GET/POST /api/v1/tasks` | Calendar and reminders |
| `GET /api/v1/updates` | Verified changes |
| `POST /api/v1/feedback` | Redacted feedback submission |

### Example research contracts (proposed)

```ts
type ResearchRequest = {
  chatId: string;
  matterId?: string;
  question: string;
  mode: 'statute' | 'research' | 'explain' | 'document' | 'compare' | 'draft';
  jurisdiction?: string;
  incidentDate?: string; // YYYY-MM-DD; not guessed by UI
  asOfDate?: string;
  answerLanguage: 'en' | 'hi';
  documentIds?: string[];
  requestId: string; // idempotency/correlation
};

type Citation = {
  id: string;
  sourceId: string;
  title: string;
  sourceType: 'statute' | 'judgment' | 'notification' | 'private_document';
  officialUrl?: string;
  section?: string;
  paragraph?: string;
  page?: number;
  excerpt: string;
  versionId?: string;
  effectiveFrom?: string;
  effectiveTo?: string;
  claimIds: string[];
  status: 'supported' | 'partial' | 'unverified' | 'conflicting';
};

type ResearchEvent =
  | { type: 'stage'; requestId: string; stage: 'queued' | 'retrieving' | 'reranking' | 'verifying' }
  | { type: 'citation'; requestId: string; citation: Citation }
  | { type: 'delta'; requestId: string; text: string; provisional: boolean }
  | { type: 'final'; requestId: string; answerId: string; status: 'supported' | 'partial' | 'insufficient_evidence' | 'clarification_needed'; text: string; citations: Citation[] }
  | { type: 'error'; requestId: string; code: string; retryable: boolean }
  | { type: 'cancelled'; requestId: string };
```

The server must authorize each identifier. Parse SSE frames incrementally (chunks can split event boundaries and UTF-8 characters); handle malformed events and missing terminal event. Bind response to immutable request ID and chat ID. Use AbortController and a server cancellation mechanism when background jobs need explicit cancellation. Do not convert raw reranker scores to confidence. Handle 401/403, 404, 409, 413, 422, 429 (respect retry guidance) and 5xx with user-safe messages and request IDs. Avoid automatic retries for non-idempotent mutations.

## 7. Accessibility, performance and security acceptance gates

- Aim for WCAG 2.2 AA; verify with automated and manual tests. Keyboard-only navigation, visible focus, skip link, labeled icon buttons, dialog focus trap/return, reduced motion, sufficient text contrast, no color-only statuses, zoom/reflow and screen-reader-friendly tables. Announce meaningful streaming stage changes rather than every token. Do not capture `?` or other shortcuts when typing in inputs/editors. Provide accessible alternatives to graph and drag/drop.
- Test at 360px, 768px, 1024px and 1440px widths, landscape, 200% zoom and both themes. Hindi text must wrap without clipping. Support current major browsers using a documented support matrix.
- Proposed performance budgets: initial critical JS <= 250 KiB gzip where practical; LCP <= 2.5s, INP <= 200ms and CLS <= 0.1 at p75 on representative target conditions. These are targets, not measured results. Lazy-load graph, PDF reader and editor; virtualize long lists; keep input responsive during streaming and large document processing.
- Security: safe Markdown renderer with HTML disabled unless rigorously sanitized; safe URL schemes; no sensitive data in localStorage, query URLs, error tracking or browser console. Do not trust claims/permissions from local state. Scope downloads and signed URLs; revoke object URLs; render user-uploaded documents without executing content. Never expose API keys in Vite variables.
- Clear legal information/disclaimer and human-review cues at high-risk workflows, not a disruptive popup on every answer. Show source coverage, currency and limitations. Report data errors and provide user control over confidential submissions.

## 8. Test plan and release criteria

| Test layer | Coverage |
|---|---|
| Unit (Vitest or equivalent) | Stream parser, request lifecycle, date formatting, error mapping, citation rendering, filters and validation |
| Component (React Testing Library) | Composer, dialogs, source panel, upload states, permission gates, locale and keyboard flows |
| API mocks (MSW or equivalent) | Slow stream, partial data, failed upload, expired session, insufficient evidence, conflicts and pagination; mocks confined to dev/test |
| Browser E2E (Playwright) | Sign in, create matter, research, open citation, switch matter mid-stream, logout, forbidden access, upload/view document, draft/export |
| Accessibility | Automated axe checks plus keyboard and screen-reader manual review |
| Visual regression | Mobile/desktop, both themes, Hindi, long statute titles, empty/error states |
| Security integration | Cross-user and cross-tenant isolation, CSRF/session revocation, unsafe links, no sensitive storage or URL exposure |
| Performance | Real bundle measurement, large chats/docs, throttled network and frontend responsiveness |

A feature is done only when its backend is functional, access controls pass, relevant legal data is verified, loading/error/empty states exist, accessibility checks pass, documentation is updated, and the feature is reviewed. Use feature flags until dependent APIs and legal QA pass. Never present fixture data as live legal evidence.

## 9. Implementation roadmap and dependency ordering

| Sprint | Scope | Deliverable / release gate |
|---|---|---|
| 1 | P0 security and UI cleanup; API client, session, router, remove fake metrics and demos | Secure shell and honest UI; backend authorization fixes required |
| 2 | Responsive tri-pane, persistent chat, real POST streaming, citation dossier | Working core assistant; citation/stream regression tests |
| 3 | Legal library, search filters, saved research, matter CRUD | Real data-backed navigation; approved corpus and scope |
| 4 | Secure uploads, document reader, OCR states, Q&A | Private document isolation and source-span tests |
| 5 | Drafting editor, argument notebook, contract review, comparison | Human review and versioned exports |
| 6 | Precedent reader, temporal comparisons, glossary, Hindi/English support | Expert-reviewed datasets and multilingual benchmark |
| 7 | Tasks/calendar, verified updates, collaboration and admin where justified | Operational notification and access controls |
| 8 | Accessibility, performance, security regression, pilot | Real user feedback, legal reviewer acceptance, release checklist |

Sprints are sequencing units, not guaranteed calendar durations. Parallelize UI primitives and backend contracts, but do not release dependent features early. P0 and P1 form the initial MVP. P2 is the professional assistant expansion. P3 follows measured demand. A small team should ship the reliable core before adding every module.

## 10. Implementation instructions for an AI coding agent

1. Inspect the actual repository and confirm the current package manager, routes, tests and API shapes. Create a migration branch. Keep working features and avoid broad unrelated rewrites.
2. Work in order of the sprint plan. Before each task, list affected files, required backend changes and acceptance tests. Preserve backward compatibility while replacing old calls; remove legacy paths once verified.
3. Implement the feature end to end with real APIs. If a backend service is missing, add a typed adapter and a clearly disabled/unavailable state, not fictional legal content or a fake success toast. Mock data is acceptable only in tests/development stories.
4. Add tests for success, errors, accessibility and authorization. Run lint, build, unit and E2E tests as available. Report actual commands/results and blockers; never claim tests passed without execution.
5. Update the README, API contracts, feature capability documentation and this checklist with verified status. Do not change legal facts or policy merely to pass tests. Do not commit secrets, confidential user files, or production data.

### Master frontend checklist

- [ ] Auth session, route guards and private data isolation (P0)
- [ ] No fake metrics, fake billing, static verdicts or simulated legal sources (P0)
- [ ] Responsive accessible layout and design tokens (P1)
- [ ] Persistent scoped assistant chats and POST streaming (P1)
- [ ] Verified evidence dossier and original text reader (P1)
- [ ] Legal research, filtering, library and saved sources (P1)
- [ ] Matter intake and persistent matter navigation (P1)
- [ ] Privacy settings, session management, correction reporting (P1)
- [ ] Secure upload and document intelligence (P2)
- [ ] Case facts, evidence, timeline and tasks (P2)
- [ ] Drafting studio, notebook and cited exports (P2)
- [ ] Contract review and version comparison (P2)
- [ ] Judgment reader and verified legal comparison (P2)
- [ ] Citizen mode, glossary and multilingual coverage (P2/P3)
- [ ] Verified updates and reviewed reminders (P3)
- [ ] Source-backed knowledge graph and collaboration (P3)
- [ ] Automated tests, accessibility audit, performance and security gates

## 11. Scope and limitations

This specification was prepared against the uploaded source archive and the earlier improvement documents, not a live production deployment. No frontend code has been modified. No browser rendering, dependency installation or end-to-end tests have been run. The routes, theme colors, feature priorities and performance budgets are design recommendations; confirm with the team and legal reviewers. The exact coverage, accuracy and legal applicability of all source content must be verified independently before public release. Do not market the product as providing guaranteed legal advice, certified compliance, or autonomous legal representation.
