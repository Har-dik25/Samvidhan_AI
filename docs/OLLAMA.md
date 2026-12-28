# Samvidhan AI with local Ollama

The web assistant opens in **Select sources** when the local model is available and generation is enabled. Use the answer method button at the top of the chat to switch modes. The Tools menu below the composer controls style, language and filters.

| Method | API fields | What happens |
| --- | --- | --- |
| Select sources | `compose: true, extractive: true` | Ollama chooses a publication note by ID or abstains. The server supplies the original wording and citations. |
| Write and check | `compose: true, extractive: false` | Ollama edits the explanation. The server checks it and requests a second model check for changed wording. This remains the API default for existing clients. |
| Source notes only | `compose: false` | No chat inference. The server retrieves source notes directly. |

The choice is saved locally. A temporary general chat stays out of saved conversations. Questions are sent individually and leave the screen on reload. Do not include client identifiers. Document tools are separate.

The server resolves citations before writing. The writer receives a source note or a protected fragment. Depending on the task it may also receive a question and up to three prior topic labels from the same account and matter. The server rejects invalid shapes, unexpected citation text, changed numbers and certain missing legal conditions. A fresh call to the same model compares each proposed paragraph with the corresponding original passage. This is an automated consistency check. It cannot establish that a ruling is binding, a provision is current, or an answer is safe to rely on.

Drafts that time out, fail checks or cannot be verified fall back to the catalog. Exact quotes, large evidence bundles and unsupported requests bypass composition. Hindi and Hinglish are stored source-linked notes paired with the English answer. Personal chat history, private document text and session identifiers are excluded from the composition context. The user's current question is sent to the configured local model. The separate document question action sends only the confirmed excerpts and question.

## Response latency

For eligible questions the stream sends a `source_preview` event after checking citation IDs, notes and original text against the catalog. It can be read while the model runs. This is a publication note awaiting a relevance check. The preview is separate from the final answer. Raw model drafts stay on the server.

For ordinary new chats, `reuse_selection: true` allows up to 256 numeric source selections to be held in process memory for five minutes. A digest covers the exact question, account, matter, chat, ordered sources, edition, topic context and installed model. The cache holds no question or generated prose. Missing model digests disable reuse. Temporary chats and saved-chat retries skip reuse. Source links are resolved and checked on every response. The evaluation script does not enable reuse.

On the development Core i5-1235U, `OLLAMA_NUM_THREAD=6` was the quickest of the tested 2, 4 and 6 thread settings on a short selection prompt. The native server reads this from the project .env. Compose forwards it to the API. Leave it at 0 for automatic selection on other hardware until you measure performance. Ollama is asked to retain the loaded model for 15 minutes. The machine needs enough memory for this. Each API worker admits one local generation at a time. Requests that cannot get a slot use source notes.

## On Windows

Install [Ollama](https://ollama.com/download/windows), launch it, and check the local list.

```powershell
ollama list
ollama pull llama3.2:latest
```

Skip the pull if the model is already installed. Place these settings in the project root .env beside compose.yaml. The API reads them on startup. No API key is needed.

```dotenv
ASSISTANT_PROVIDER=ollama
OLLAMA_MODEL=llama3.2:latest
OLLAMA_HOSTNAME=127.0.0.1
SESSION_COOKIE_SECURE=false
```

Use the cookie setting above only on loopback HTTP. For local-only Ollama operation set OLLAMA_NO_CLOUD=1 in the environment of the Ollama service and restart Ollama. For source-only operation change ASSISTANT_PROVIDER to sources and restart the API.

## Deploy on one private Linux server

Use the [restricted deployment guide](PRIVATE_RELEASE.md) for an invited pilot, including its three Compose files and private HTTPS origin. The server needs its own model. Its loopback cannot reach Ollama running on the developer laptop. Test latency and peak memory on the intended host before inviting testers.

The override uses an internal Ollama service with no published model port. It keeps downloaded models in a separate volume and disables Ollama cloud features. For reproducible releases pin a tested image digest and verify the model digest before rollout. Use all three Compose files on updates. The basic compose.yaml alone serves source lookup only.

For a remote site use HTTPS, secure cookies, an exact CORS origin and restricted registration access as described in the pilot guide. Do not expose ports 8000 or 11434 to the internet. Review model licensing, provider terms, privacy controls and corpus rights before wider release. Validate backups and restoration. No local accounts, model weights or .env files ship in the package.

## Verify behaviour

Sign in and open the assistant. Check that Tools reports the installed model. Ask “Can I see my lawyer while police question me after arrest?” and inspect the original citation. Try “How do I file an RTI?” followed by “How long does it take?”. Switch to detailed mode to show original wording. Check the unsupported question path too.

The service checks one local inference at a time per API process. A busy, missing or timed-out model leaves source lookup available. Process readiness alone does not confirm the optional model is online. The authenticated /assistant/model endpoint checks model availability. Remote cloud model tags are disallowed. Avoid personal identifiers. Each model call has a 60-second socket timeout. A model-assisted query may need three calls. Follow-ups use re-resolved citations from the authenticated conversation. Local extraction and search run in the browser. Document questions send selected passages to the workspace API after confirmation. Read-aloud needs a local voice. See [private deployment and limitations](PRIVATE_RELEASE.md).

## Validation and remaining work

The test suite covers backend access control, fallback and citation integrity, four stream-parser tests, frontend lint, the production build and an isolated Chrome workflow. The live CPU model was exercised with public example queries. A previous model draft changed the trigger for an RTI deadline. The regression tests cover that error and ensure rejected drafts never enter the stream. These are regression checks, not an accuracy estimate. Deployment containers and TLS have not been exercised on this development host.

The catalog has 130 excerpts and no human-approved spans. This is a private pilot. Full legal coverage, legal expert validation, independent evaluation, unrestricted multi-turn reasoning, expert validation of multilingual answers, comprehensive contract review and production load testing remain outstanding. SSE sends progress and checked output blocks. No raw model tokens are displayed.

See [Ollama Docker instructions](https://docs.ollama.com/docker) and [Ollama FAQ](https://docs.ollama.com/faq).

## Repeat the live smoke check

From a clean Python virtual environment, install the API and test client with `python -m pip install -r requirements-api.txt httpx==0.28.1`. Start the local model service with the selected model installed. Then run `python tests/load/ollama_smoke.py` from the repository root. It uses a disposable SQLite database and four fixed public questions. It checks the expected source IDs and deadlines and requires all four answers to pass as changed, cited model explanations. This probe does not measure general accuracy. The load test uses source-only mode to measure lookup latency separately from inference.

Repeat with `python tests/load/ollama_smoke.py --extractive` for the faster path. This command requires all four expected sources and quotations. It tests source selection separately from writing.

## Working with chats

Use the three-dot button next to a conversation to rename, pin, archive or restore it. The icon buttons below each reply support copying, bookmarking, rating and branching. Use the circular arrow to regenerate the latest answer. The down arrow returns to the latest reply when it is below the viewport. Progress dots and elapsed time reflect a pending request and give no confidence or completion estimate. Reduced motion disables the dots animation and transition effects. Stop cancels delivery and keeps the draft available. The local model may finish its current computation.

Choose More ideas to cycle through nine example questions. Selecting a card fills the composer for editing and waits for you to send it. Use the slash button in an empty composer to open commands. The moon or sun switches the theme. On smaller phones, use Settings in the navigation menu to change the theme.

Use Chat actions to pin or unpin a saved conversation. History searches titles, questions and replies in the active account and matter. The archive is searched separately. Branch from here copies the conversation through the selected reply into a new chat in the same matter. It keeps the original chat. A private helpful or unhelpful rating is saved with the answer. Click it again to remove it. Ratings are not sent for training. Temporary chats have no pin, rating or branch controls.

On the assistant screen use Ctrl or Command with Shift and K for chat history, O for a new general chat with an empty composer, or L to focus the composer. Browser-reserved shortcuts may take precedence.

Use the search icon in a chat to move through matching messages. The sidebar searches within the signed-in account and active matter, 25 titles per page. Use Bookmark answer to keep a reply within the conversation. Compare versions shows changes after editing and resubmitting or using Ask again. Chat actions includes a print preview with a choice of all turns or bookmarked answers only. The browser controls PDF saving. The attachment button opens the private reader. It never appends a document to a saved chat automatically.

Type `/` in the composer for shortcuts to chat search, attachments and answer options. In a saved conversation, use `/find` to locate a message or `/questions` after two exchanges to jump to a question. Use Ctrl+K or Command+K to search chats. Copy answer includes links to allowed official sources. The square button stops the browser waiting for a response. The local model may still finish its current inference.

Unsent ordinary follow-ups in saved conversations can be restored when switching chats in the same signed-in tab. This keeps at most 12 drafts in memory, scoped to the chat and any original matter. Drafts expire after 15 minutes away, with expired entries swept every minute. Reloading or signing out clears them. Temporary chats, edits and new unsaved chats are excluded. Keep a separate copy of any text you cannot afford to lose.

## Source expansion

Five sections of the [Indian Partnership Act](https://cdnbbsr.s3waas.gov.in/s36a4cbdaedcbda0fa8ddc7ea32073c475/uploads/2025/02/20250210305301303.pdf) cover sections 4 and 7–10. Five sections of the [Transfer of Property Act](https://ldo.mohua.gov.in/administrator/storage/officedocs_eng/The_Transfer_Of_Property_Act_1882.pdf) cover sections 54, 105, 122, 123 and 125. The publication dates of the consolidations are unverified. Try `Compare TPA 122 and 123` or `What is a partnership at will?`.

The [Legal Services Authorities Act](https://cdnbbsr.s3waas.gov.in/s3ac70f62ecaf8111d5a9fca8847934477/uploads/2025/06/202506191675730372.pdf) adds sections 12, 13 and 21. The [Arbitration and Conciliation Act](https://bombayhighcourt.gov.in/bhc/libweb/legislation/actc/1996.26.pdf) adds sections 5, 6, 7, 10, 18–22 and 35. Try “Who qualifies for free legal aid?” or “When does arbitration start?” The excerpts are incomplete and should be checked against current law.

The [Sale of Goods Act](https://aphc.gov.in/docs/6_20241202112129.pdf) adds sections 4, 5, 9, 15 and 31–33. The [Specific Relief Act](https://sclsc.gov.in/theme/front/pdf/ACTS%20FINAL/THE%20SPECIAL%20RELIEF%20ACT%2C%201963.pdf) adds sections 4, 5, 31, 36, 37 and 39. All 130 pinned excerpts matched the source PDFs in an independent parser. That comparison does not validate the summaries or determine current law.

## Local pilot results


Four fixed public writing prompts on the Core i5-1235U produced four changed explanations, each with the expected citation. These are single observations, not a controlled comparison. The tuned run used six threads. The original run used the previous 107-excerpt catalog.

| Prompt | Earlier writing | Tuned writing |
| --- | ---: | ---: |
| Article 21 | 37.1 s | 25.9 s |
| RTI reply time | 53.6 s | 26.6 s |
| Contract validity | 39.7 s | 19.7 s |
| Primary evidence | 42.0 s | 20.6 s |

The fixed 100-question set combines 50 existing regression cases with 50 provision-specific prompts. Each case names an expected Act, provision and key words. The source-selection run matched all 100 on the 107-passage catalog, with median 3.583 s and p95 4.399 s. Direct lookup on the expanded 130-passage catalog matched all 100 with median 23 ms and p95 34 ms. A separate local four-account source-only load test completed 100 requests with no errors or abstentions, median 61.51 ms and p95 157.34 ms. That load test repeats five prompts and does not measure multiple simultaneous model requests.

Run the following on the development host with Ollama, the API dependencies and httpx installed. Each probe creates a disposable database. The reports contain only the fixed public inputs and test results. Keep the model and catalog stable during comparison. The write command exits nonzero if even one response falls back or misses an anchor. Use the remaining commands to inspect failed runs. The offline recheck applies current guards to stored public test claims without repeating model inference.

```sh
python tests/load/legal100.py --mode sources --output direct.json
python tests/load/legal100.py --mode select --output selection.json
python tests/load/legal100.py --mode write --output writing.json
python tests/load/recheck_legal100.py writing.json
python tests/load/report_legal100.py selection.json direct.json writing.json results
python tests/load/response_latency.py
```

These tests are not independent legal assessment. A matching anchor does not establish legal accuracy. A missing phrase may indicate a paraphrase or a material omission. All source notes and translations still require human review.

### Writing and verification results

**Latest run with protected references.** [Open the interactive results](LEGAL100_RESULTS.html) or [inspect the CSV](LEGAL100_RESULTS.csv). The 100-question release gate failed. In the live Llama 3.2 run, 40 changed explanations reached the user and 60 responses used source notes. One rewrite used “faith” where the test requires “religion”. This left 39 passing rewrites and 99 passing delivered answers. Stronger offline checks retained 36 rewrites, compared with 29 on the earlier run. After substitution of source notes, replay found no unmatched anchors. Replay does not run Ollama again.

All five cross-reference cases (7, 10, 83, 84 and 95) passed live and in replay. They cover four distinct publication notes. The server checks the relationship against the pinned passage, owns the reference span, prohibits model-authored labels and restores every number before audit. The delivery check resolves the original citation again. Unsupported references still cause fallback. In some answers the model only edits one phrase or adverb. No independent legal review has been completed.

In a separate live retest with the final checks, all ten cases passed citation and wording checks. Cases 7, 10, 58, 83, 84 and 95 used model rewrites. Cases 20, 62, 87 and 92 returned source notes. The retest does not replace the full run.

The four newly blocked live drafts are preserved for inspection in the report. They changed access to entry, substituted faith for religion, changed permission to a prediction, or substituted a digital signature for an electronic signature. Do not use historical benchmark output as advice.

| Eight-thread CPU measurements | Earlier | Protected references |
| --- | ---: | ---: |
| Writing calls | 95 | 100 |
| Full model reviews | 46 | 52 |
| Median with fallbacks | 8.247 s | 11.020 s |
| Median live rewrite | 13.983 s | 15.383 s |
| p95 with fallbacks | 22.175 s | 21.226 s |
| Time processing model inputs | 654 s | 774 s |

The full run took 1,185 seconds of request time. In addition to more calls, both writing and review medians increased. Performance varies with machine load. Use Source notes only when speed takes priority. The application never caches generated answers.

**Larger-model trial.** Local Qwen 3.5 (9.7B, Q4_K_M) needed explicit JSON instructions. On nine selected questions with thinking disabled, it returned four checked rewrites, four unchanged responses and one rejected draft. The four rewrites took 35.7–52.6 seconds each. This was a targeted experiment before the final guards. The default remains Llama 3.2. To repeat the larger-model trial on a suitable local host, set `OLLAMA_MODEL=qwen3.5:latest` in the local environment, restart the API and use the commands above. Measure the complete set before deploying. The current backend suite passed 229 tests with one Starlette warning.

**Previous eight-thread run.** The strict target remains unmet. All 100 delivered answers matched the fixed citations and wording anchors, including 65 source notes. Of 35 changed explanations, 29 survived the stricter offline replay. Applying those same checks to the previous run retained 25, down from 27 with the earlier rules. These are public development prompts with repeated provisions. No independent legal accuracy rating is available.

Of 95 writing calls, 37 drafts failed local checks and 12 made no meaningful change. The reviewer rejected 11 of 46 candidates. Five questions require numbered cross-references that the prose validator forbids and the quantity check prevents omitting. The writer skips these. Reaching 100 requires resolving that conflict with separately validated structured references and improving generation quality. Keep the fallback enabled.

The narrower editing prompt protects coordinated duties and preserves the shared actor. The full reassembled paragraph and original passage still go to the reviewer. Follow-up checks caught an actor substitution, missing alternatives, a changed qualification, a reversed party role and an omitted arbitration destination. In a separate live retest of the six flagged questions, 5, 9 and 61 produced checked rewrites. Cases 63, 68 and 75 returned source notes. All six passed the citation and wording checks. These retests do not replace the original report rows.

| CPU timing | Previous run | Eight threads |
| --- | ---: | ---: |
| Median including source notes | 9.664 s | 8.247 s |
| p95 including source notes | 25.350 s | 22.175 s |
| Median live accepted rewrite | 20.653 s | 13.983 s |
| Median writer call | 6.950 s | 5.547 s |
| Median reviewer call | 12.380 s | 8.691 s |

Across 141 calls, Ollama reported 654 s processing inputs, 209 s generating tokens and 60 s loading, out of 1,024 s total elapsed question time. The longest review processed 986 input tokens and spent 35 s on input alone. These runs differ in prompts, CPU settings, load and accepted cases. They cannot establish a single cause. The local machine uses eight threads. Tune other hosts independently.

**Earlier six-thread benchmark.** The strict writing test failed. Of the 100 public questions, 32 received changed, checked explanations and 68 received source notes. All 100 delivered answers passed the automated citation and required-wording checks. The questions are fixed development examples. There is no independent legal accuracy score.

| Step | Questions |
| --- | ---: |
| Cross-reference prevented a writing call | 5 |
| Rejected by local checks before model review | 57 |
| No meaningful wording change | 2 |
| Rejected during model review | 4 |
| Accepted in the live run | 32 |

Median time including fallbacks increased from 6.105 to 9.664 seconds. The p95 increased from 17.177 to 25.35 seconds. Median time for accepted rewrites increased from 15.131 to 20.653 seconds. The five skipped cross-reference cases took 28–39 ms, down from 4.755–8.545 seconds. The CPU-only run overlapped some build and test work. These observations cannot isolate the cause of the slowdown. Median writer and reviewer calls took 6.95 and 12.38 seconds respectively. The reviewer only runs on eligible drafts. The default chat mode still selects sources. For minimum latency, choose Source notes only.

**Follow-up checks.** The saved proposals were screened again after tightening subject and qualifier checks. This offline check retained 27 rewrites and would use source notes on the other 73. In particular, changing the direction of attribution, misplacing a qualification and implying recent legal change can pass a word check. Seven live retests on cases 8, 11, 21, 37, 53, 58 and 94 passed the citation and wording assertions. Cases 21 and 58 used rewrites and the remaining five used source notes. These retests are separate from the 100-question results. The report preserves the original returned text for inspection, including text that the final rules would reject. Never treat benchmark output as advice.


The earlier writer separated some leading and trailing conditions before editing. It restores them before applying the original numerical, wording, scope, reference and evidence checks. Negative statements stay intact. Added duties, conflicting conditions, claims of present applicability and punctuation-only edits have additional checks. The same local model performs a second review against the full source. A second call to the same model can miss an error. A five-question subset uses notes containing provision numbers. The no-invented-citation and number-preservation rules preclude copying these notes into model prose as written. Those requests previously returned the source notes without spending time on an inadmissible draft.


**Previous baseline on 130 excerpts.** All 100 delivered answers matched the expected publication, linked citations and required wording. Only 20 were changed AI explanations. Of the remaining 80, checks rejected 77 drafts and three were unchanged. Those 80 returned source notes. The strict 100-rewrite benchmark correctly exited with status 1. This run did not use cached model choices. The first 100 questions predate the latest ten excerpts. The additional API tests cover them separately.

Median total response time was 6.105 seconds and p95 was 17.177 seconds including fallbacks, compared with 12.6865 and 26.508 seconds in the older 120-excerpt run. Median time among the 20 accepted rewrites was 15.131 seconds. Only eight questions received rewrites in both runs. Those eight had median times of 17.66 seconds previously and 15.28 seconds now. These are observations on one development laptop. Shorter fallback paths affect the overall median. No independent legal assessment was performed. Keep source selection as the default and use redacted questions only.

The writer works on the first sentence, with conditions from the same checks used by the verifier. Later sentences are preserved verbatim. For simple definitions, the model can change the linking phrase while the server protects the definition itself. Such limited edits count as changed explanations in the benchmark. Each changed explanation still passes through the separate passage check before display.

The first 130-excerpt writing test used 29 model rewrites. It passed 92 wording checks including source notes and took 7.69 seconds at the median. Review found unsupported wording about a court award and an incorrect description of a constitutional protection even though the model had approved them. Stricter screening of that run retained 15 rewrites. The rest needed source notes. Offline replay matched the expected wording on all 100 after substitution.

The previous four-question smoke test produced four changed, cited explanations in 13.1, 20.3, 15.2 and 12.1 seconds respectively. The mean was 15.18 seconds. This tiny sample includes a linking phrase change. It cannot predict performance across the catalog.

Earlier local verification passed 205 backend tests with one Starlette deprecation warning, eight client tests, lint, the production build and an isolated Chrome workflow. The browser test covers retired route redirects, attachments, draft recovery, stopping, branching, exporting and sign-out. Target-host deployment, concurrent generation, HTTPS and recovery remain unverified.

In three separate local selection requests, the first cited preview arrived in 19–97 ms. The first completed selections took 3.36–5.14 seconds. Exact repeats in the same conversation took 53–66 ms. These observations cover selection only. Generated text is never cached. Measure again under concurrent inference on the deployment host before setting latency expectations.
