# Operating the pilot

## Workspace data

Set `AUTH_DB_PATH` to a persistent SQLite file before starting the API. Its directory must be writable by the API user. For local Compose, the named volume holds `/app/data/users.db`. The development server uses `data/users.db` by default. Point tests at a temporary directory. Restrict access to database files and backups because they contain private research, password hashes and session records.

Before a release, create a backup into a protected directory with space for the full database. The command refuses to overwrite an existing file and uses SQLite's online backup API to include committed WAL records.

```sh
python server/scripts/workspace_snapshot.py /persistent/users.db /private-backups/before-upgrade.db
python server/scripts/workspace_snapshot.py /private-backups/before-upgrade.db /restore-test/users.db --revoke-sessions
```

Use an isolated instance with `AUTH_DB_PATH` set to the restored file. Check account login, matter ownership, conversation history and deletion using authorized test accounts. Stop writes before switching databases. Revoke restored sessions before reopening a recovered service because a snapshot can predate logout. Encrypt backups at rest and restrict retention according to the deployment's approved policy.

## Corpus availability and rollback

A process can be live while research lacks reviewed evidence. Check `/health/ready`, the source register, file checksums and ingestion validation. When requiring dense search, set `REQUIRE_HYBRID_INDEX=true` and provision the matching models and index. A minimal API container supports sparse retrieval. To roll back a release, restore the matching application image, register, text, model configuration and approved index pointer together. See [reviewed corpus operations](../server/ingestion/REVIEWED_CORPUS.md).

## Load check

Start a disposable API with a fresh database and `SESSION_COOKIE_SECURE=false` on loopback HTTP. The driver creates synthetic accounts and signs them out. Keep its database separate from users' workspaces.

```sh
python tests/load/research.py --base-url http://127.0.0.1:8000 --users 4 --requests-per-user 10
```

A Windows loopback pilot check against the 79-excerpt catalog completed 40 of 40 authenticated requests with four users, zero abstentions and zero errors. Median latency was 95.76 ms and P95 was 188.73 ms. This small run used direct and composite lookups. It excludes concurrent model inference, external networking, container overhead and OCR. Measure retrieval separately against a reviewed production-sized corpus, including cold and warm model starts.

## Held-out evaluation

Store reviewer-approved labels in JSONL using one unique `question_id` per record. Include `split="held_out"`, `review_status="approved"`, `expected_status`, and `required_source_ids` (stable source-span IDs). For the same questions, record the actual returned status, ordered `ranked_source_ids` and measured `latency_ms`. The scorer requires a complete one-to-one match and reports separate abstention and retrieval metrics.

```sh
python server/evaluation/run_holdout.py labels.jsonl predictions.jsonl
python server/evaluation/score_holdout.py labels.jsonl predictions.jsonl --corpus-version CORPUS_HASH --retrieval-version RETRIEVER_ID
```

The runner also requires the reviewed question text in `question`. It accepts optional Act, jurisdiction and date fields, and writes a fresh predictions file. Supply `--hybrid` to exercise the promoted dense index. Rankings in this report cover citations delivered to the answer, including the final result limit.

Preserve the two exact input files, reviewer adjudications and the emitted report. Reports identify both inputs by SHA-256. The historical golden Q&A file contains disputed answers and cannot provide independent legal-quality labels. Human review is required to measure faithfulness and legal accuracy.

## Release gates

Before external use, resolve source licensing and legal review, evaluate a locked test set, verify actual container startup in staging, and drill restoration with the deployment's access controls. Configure TLS and origin allowlists, set a backup retention period and test alert delivery. A missing index or quarantined source must never revive legacy results. Rehearse upgrades and rollbacks against a copy of the current database. The checkout has no Git remote configured, so issue tracking and release promotion require the intended repository.
