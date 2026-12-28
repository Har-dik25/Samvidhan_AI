# Samvidhan AI

Open the [100-question report](docs/LEGAL100_RESULTS.html) locally or download the [CSV](docs/LEGAL100_RESULTS.csv). See the [evaluation notes](docs/OLLAMA.md#local-pilot-results) for timing, coverage and limitations.

For optional key-free local AI matching, follow the [Ollama setup and deployment guide](docs/OLLAMA.md). The base Compose file runs source lookup alone.

Start at the [local assistant](http://127.0.0.1:5173/app/assistant) after launching Vite and the API. Sign in to open chat directly. New accounts are available only where registration is enabled. Use synthetic or redacted questions for the pilot.

The frontend includes chat, chat history, document tools inside chat, citation previews and account settings. Old dashboard and workspace links redirect to the assistant. Existing server records have been preserved. If you need old matter records or memos, retain a backup and the previous client before upgrading.

**Research coverage** includes 130 page-linked excerpts from sixteen official publications. Seven local compilations remain quarantined and zero passages have human approval. Try `Article 21`, `BNS 303`, `BNSS 173`, `BSA 63`, `RTI 7` `ICA 73`, `IT Act 10A`, `CPA 69`, `ACA 7`, `LSA 13`, `SGA 15` `SRA 37`, `IPA 9` or `TPA 122`. Publication results are partial and cannot establish applicability on a particular date. Existing Chroma, BM25 and chunk files predate the review process. See the [source review and indexing guide](server/ingestion/REVIEWED_CORPUS.md).

Choose Write and check at the top of the chat for a locally composed explanation or Source notes only for the catalog text. Unverified drafts fall back to the source notes. Click a citation for the original excerpt or ask for a quote. See the [private pilot deployment guide](docs/PILOT_DEPLOYMENT.md).

For restricted testing, use the [private release instructions](docs/PRIVATE_RELEASE.md).

## Run locally with Docker Compose

```sh
docker compose up --build -d
docker compose ps
```

Open [the workspace](http://localhost:8080). The UI proxies API requests on the same origin. The API listens on [localhost port 8000](http://localhost:8000/docs). The image runs as a non-root user. A named volume holds the workspace database. Local accounts and logs from the checkout are excluded from the images.

`GET /health/live` checks that the process is running. `GET /health/ready` reports publication and human-reviewed counts separately. Set `HUMAN_REVIEW_ONLY=true` to require reviewed sources for readiness. The default image supports exact lookup and sparse retrieval. The optional hybrid index requires its additional local models and Python packages.

## Run from source

Use Python 3.11 or 3.12 and Node 22. From the project root, copy `.env.example` to `.env` for local HTTP, then run the following commands in separate terminals.

```sh
python -m pip install -r requirements-api.txt
python -m uvicorn api:app --app-dir server --host 127.0.0.1 --port 8000 --no-access-log
```

```sh
cd client
npm ci
npm run dev
```

Use the Vite URL printed in the second terminal. On deployment, enable HTTPS, set `SESSION_COOKIE_SECURE=true` and configure the explicit allowed origins. A server-side session controls access to each account's workspace.

## Verification and operations

The [chat guide](docs/OLLAMA.md#working-with-chats) describes available controls, shortcuts and limitations. Test registration, history, answer links and sign-out in an isolated browser with `node tests/e2e/workspace.cjs` after installing the dependencies and configuring Playwright.

```sh
python -m pip install pytest==8.3.4 httpx==0.28.1
python -m pytest server/tests
python server/scripts/ingest_all.py
python server/scripts/corpus_inventory.py
```

The inventory command reports the DVC tree hash, byte size and file count. It exits with status 1 when the local files differ from the tracked revision. The manifest expects 170 files totaling 7,448,969 bytes. The seven supplied files total 58,001 bytes. Restoring a DVC revision requires authorized access to the configured remote. Verify restored material in a separate checkout before designating any passage as approved.

See the [operations runbook](docs/operations.md) for backup and restore, performance checks and held-out evaluation. The [improvement roadmap](Samvidhan_AI_Improvements/00_IMPROVEMENT_ROADMAP.md) lists the broader product plan and its release gates.

## Release scope

The workspace uses per-account SQLite storage. Existing server-side chat records are preserved during migration. Confidential uploads, organization sharing, precedent graphs, statutory comparison, strategy predictions, billing and assisted drafting are outside the active pilot. A public release still requires qualified legal and privacy review, approved sources, a reviewed held-out benchmark, and staging acceptance.
