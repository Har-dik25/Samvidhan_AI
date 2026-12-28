# Private pilot release

This release is for a controlled test with synthetic or redacted data. Before accepting real client matters, complete legal review, independent accuracy evaluation, security assessment, restoration testing and an operator-approved privacy and retention policy. No public deployment has been performed.

## Deploy with registration disabled

Use Linux with Docker Engine, Compose and a private HTTPS domain. Extract the package in a clean directory. Keep this project directory name stable when upgrading to reuse the same volumes. Put your actual HTTPS origin in a new .env file. Do not add a trailing slash. No model key is required.

```dotenv
PILOT_ORIGIN=https://pilot.example.org
OLLAMA_MODEL=llama3.2:latest
```

Use all three files on every command. The last override forces secure cookies and closes public registration. In a Linux shell, run the following.

```sh
export COMPOSE_FILE=compose.yaml:compose.ollama.yaml:compose.pilot.yaml
docker compose config --quiet
docker compose up -d ollama
docker compose exec -T ollama ollama pull llama3.2:latest
docker compose up -d --build --wait
docker compose ps
curl -fsS http://127.0.0.1:8080/api/health/ready
curl -fsS http://127.0.0.1:8080/api/auth/registration
docker compose exec -T api python server/pilot_check.py
docker compose exec api python server/create_pilot_user.py
```

The read-only check requires private settings, an API that matches the on-disk catalog, closed registration, authentication for history, a healthy SQLite schema and a local model digest. If any check fails, fix it before creating accounts. Check TLS and external access separately. Enter the account name and password interactively. Expect 130 publication excerpts, zero approved passages, and open set to false. Restarting with the base file alone removes the private pilot controls. Keep the environment variable in your deployment service or specify all files explicitly.

Configure a TLS reverse proxy on the host to proxy the whole domain to 127.0.0.1 port 8080. Keep ports 8000, 8080 and 11434 private. Use a VPN or access gateway for invited testers. See [proxy and backup guidance](PILOT_DEPLOYMENT.md) and [model setup](OLLAMA.md). Pin tested container image and model versions before a release. Do not enable public self-registration on a confidential workspace.

## Verify with synthetic data

1. Confirm that unauthenticated users cannot register or query the assistant. Sign in over HTTPS with the test account and open the answer method menu to confirm the model.
2. Try “My employer has not paid my salary for two months.” Open both wage citations and verify their page locators. Try “privacy under Article 21” and check the Supreme Court order separately from the Constitution.
3. Compare RTI 7 and ICA 7. Ask about an unavailable section and an historical date. Both unsupported requests should return no legal claims.
4. Switch answer language and compare the translations against the English excerpts. Try an English scan, Hindi scan, text PDF, DOCX and text file. Check extracted words, page and paragraph locations manually. Test the confirmation before sending any document excerpt to the model.
5. Sign in as a second tester and check isolation. Test session revocation and model outage. Verify that clearing a document removes the local view. Verify TLS headers, backups, restore and rollback on your own server before inviting users.

## Boundaries

The assistant resolves the publication, page and text from its pinned catalog. In the answer method menu above the chat, the default Ollama setting selects supporting evidence and displays a source note. Write and check requests a separate rewrite. Temporary chat skips history writes and does not include earlier turns in later requests. Requests still reach the server. Code checks the source IDs, wording patterns and quantities. A separate request to the same model checks the proposed explanation against the publication. Automated checks can miss changes in meaning. Use Source notes only for a direct lookup without AI generation. A real citation can still be irrelevant. Each summary and translation needs legal review. Dates identify editions and do not establish current law. Coverage is limited to fifteen legislative or constitutional publications and one Supreme Court order.

Document readers support up to 8 MB, 40 PDF pages, 600,000 extracted characters, 20,000 input text lines and images up to 12 megapixels. OCR runs for image files and PDF pages without embedded text. Mixed pages may omit image text. DOCX reads body paragraphs and tables, excluding separate headers, footers and attachments. Local search shows up to five 700-character blocks at a time. Document Q&A sends up to five candidate blocks and a question to the workspace API only on request, then quotes the selected block. The endpoint does not save files or questions in chat. It does not review a whole contract. Verify all OCR figures and the original layout manually.

Dictation requires a browser with an installed on-device recognition language. The control stays hidden if unavailable. It never auto-submits. Local speech synthesis requires an installed matching voice.

Remaining release work includes verified current editions, wider case coverage, qualified source and translation sign-off, a blind expert evaluation, pilot feedback, case-specific reasoning checks, security review, load tests including concurrent inference, monitoring and a tested deployment on the target host. The Docker, reverse proxy and microphone paths have not been validated here.
