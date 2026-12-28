"""Compare a local corpus to its DVC 3 manifest without changing either."""
import argparse
import hashlib
import json
from pathlib import Path


def inventory(root, manifest):
    fields = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.strip().removeprefix("- ").partition(": ")
        if separator:
            fields[key] = value
    rows = []
    total_size = 0
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if path.is_file():
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "md5").hexdigest()
            rows.append({"md5": digest, "relpath": path.relative_to(root).as_posix()})
            total_size += path.stat().st_size
    tree = json.dumps(rows, sort_keys=True).encode()
    actual = {"md5": hashlib.md5(tree).hexdigest() + ".dir",
              "nfiles": len(rows), "size": total_size}
    expected = {key: int(fields[key]) for key in ("nfiles", "size")}
    expected["md5"] = fields["md5"]
    return {"expected": expected, "actual": actual, "matches": expected == actual,
            "files": rows}


if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=repo / "SamvidhanAI Dataset")
    parser.add_argument("--manifest", type=Path, default=repo / "SamvidhanAI Dataset.dvc")
    args = parser.parse_args()
    report = inventory(args.corpus, args.manifest)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["matches"] else 1)
