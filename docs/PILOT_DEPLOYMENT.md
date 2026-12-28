# Deploy a private Samvidhan AI pilot

For optional key-free local AI matching, follow the [Ollama setup and deployment guide](OLLAMA.md). The base Compose file runs source lookup alone.

Use synthetic or redacted questions. This build serves selected publication excerpts with plain-language notes. Human legal review, an independent accuracy evaluation and production security review are pending. Registration is open in this base configuration. Use [the restricted deployment](PRIVATE_RELEASE.md) for an invited pilot. Restrict access to pilot testers through a VPN or authenticated gateway before exposing it.

## Run the package

Use one Linux server with Docker Engine and the Compose plugin, or Docker Desktop for a local trial. Extract the deployment ZIP into a clean directory. Run the following in the folder containing compose.yaml.

```sh
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
curl -fsS http://127.0.0.1:8080/api/health/ready
```

Expect ready with 130 official passages and zero approved passages. The API container health check measures process liveness only. Start at http://localhost:8080/login on a local installation. For a remote server, use a private tunnel from your workstation.

```sh
ssh -N -L 8080:127.0.0.1:8080 user@your-server
```

Open http://localhost:8080 and register a new test account. Ask “How do I file an RTI?” and confirm Section 6. Ask “RTI reply time” and confirm Section 7. Open the citation, compare the government PDF, save the passage, reload and sign out. Verify a second account cannot see the first account's history. Test the same workflow after a restart.

## Serve a restricted HTTPS domain

Use your real hostname in place of pilot.example.com. Keep the app ports bound to loopback. Configure DNS, an access gateway for pilot users and a TLS reverse proxy on the same server. Set these values in a new .env beside compose.yaml before starting the containers.

```dotenv
SESSION_COOKIE_SECURE=true
CORS_ORIGINS=https://pilot.example.com
HUMAN_REVIEW_ONLY=false
```

For a host running Caddy behind the access control layer, a minimal proxy block is below. This block alone does not restrict access. Configure certificate issuance for your network.

```caddyfile
pilot.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

Run the Compose commands again. Validate and reload the proxy, then check /login, /api/health/ready, sign-in and streamed answers over HTTPS. Do not serve the HTTPS configuration over plain HTTP. The session cookie requires HTTPS.

## Operations

- SQLite lives in the Compose workspace volume. Keep one API instance. Use a consistent encrypted backup and verify restoration before any upgrade. Keep the Compose project name stable to reuse the volume.
- Stop with `docker compose down`. Avoid the volumes removal option. For rollback, redeploy the previous package and restore a compatible backup if needed.
- Diagnose startup with `docker compose logs --tail=60 api ui`. Keep logs private. The package excludes user databases, credentials and local PDFs.
- Setting HUMAN_REVIEW_ONLY=true disables the publication fallback. Research will be unavailable until approved sources are provisioned. For a reviewed deployment, mount the reviewed register and matching source directory read-only and set SOURCE_REGISTER_PATH and DATASET_PATH inside the API container.
- Before general availability, verify amendment coverage, publication permissions, explanations and exceptions with qualified reviewers. Evaluate on independent questions, audit access controls and privacy, test recovery and load, and define retention and incident procedures.

The Windows development run verified the API, frontend build and browser workflow. Container startup and HTTPS deployment still need verification on a Docker host.

See [Docker Compose up](https://docs.docker.com/reference/cli/docker/compose/up/) and [Caddy reverse proxy](https://caddyserver.com/docs/quick-starts/reverse-proxy).
