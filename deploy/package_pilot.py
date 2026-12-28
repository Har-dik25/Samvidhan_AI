"""Build a source-only pilot archive without private databases, configuration or model weights."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
files = {
    ".dockerignore", "Dockerfile", "requirements-api.txt", "compose.yaml", "compose.ollama.yaml",
    "compose.pilot.yaml", "deploy/Dockerfile.ui", "deploy/Dockerfile.ui.dockerignore",
    "deploy/nginx.conf", "deploy/package_pilot.py", "client/package.json", "client/package-lock.json",
    "client/tests/chat-drafts.test.js", "client/tests/official-url.test.js", "client/tests/research-stream.test.js",
    "client/index.html", "client/vite.config.js", "client/document-assets.mjs",
    "docs/PRIVATE_RELEASE.md", "docs/OLLAMA.md", "docs/PILOT_DEPLOYMENT.md",
    "docs/LEGAL100_RESULTS.html", "docs/LEGAL100_RESULTS.csv",
    "server/ingestion/REVIEWED_CORPUS.md", "server/ingestion/publications.json",
    "server/ingestion/source_register.json", "server/ingestion/plain_language.json",
    "server/ingestion/translations.json", "tests/load/ollama_smoke.py",
    "tests/load/response_latency.py", "tests/load/report_legal100.py", "tests/load/research.py", "tests/load/legal100.py", "tests/load/recheck_legal100.py", "tests/load/legal100.json",
}
for pattern in ("server/*.py", "server/generation/*.py", "server/retrieval/*.py",
                "server/ingestion/*.py", "server/vectorstore/*.py", "server/embeddings/*.py",
                "client/src/**/*.js", "client/src/**/*.jsx", "client/src/**/*.css"):
    files.update(item.relative_to(root).as_posix() for item in root.glob(pattern))

# Retired screens are excluded from the chat-only release.
files.difference_update({"client/src/Site.jsx","client/src/site.css"})
files.difference_update("client/src/features/"+name+".jsx" for name in
                        ("Home","Matters","Notebook","Planner","Research"))

if __name__ == "__main__":
    output = root / "Samvidhan-AI-private-pilot.zip"
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name in sorted(files):
            source = root / name
            if source.is_symlink() or not source.resolve().is_relative_to(root):
                raise ValueError("Unexpected external path")
            archive.write(source, name)
    with ZipFile(output) as archive:
        if archive.testzip() or any(archive.read(n) != (root / n).read_bytes() for n in files):
            raise ValueError("Archive verification failed")
        print(output.name, len(files), "files verified")
