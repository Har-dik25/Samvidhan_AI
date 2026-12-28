"""Score saved answers against an independently reviewed, locked JSONL set."""
import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path


def records(path):
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            key = row["question_id"]
            if key in result:
                raise ValueError(f"Duplicate question ID: {key}")
            result[key] = row
    return result


def evaluate(labels, predictions):
    if not labels or labels.keys() != predictions.keys():
        raise ValueError("Provide one prediction for each question in a nonempty held-out set")
    statuses, recall, reciprocal_rank, latency = [], [], [], []
    abstentions, expected_abstentions = 0, 0
    for key, label in labels.items():
        if label["review_status"] != "approved" or label["split"] != "held_out":
            raise ValueError(f"Question lacks held-out approval: {key}")
        prediction = predictions[key]
        statuses.append(prediction["status"] == label["expected_status"])
        if label["expected_status"] == "insufficient_evidence":
            expected_abstentions += 1
            abstentions += prediction["status"] == "insufficient_evidence"
        relevant = set(label["required_source_ids"])
        retrieved = prediction["ranked_source_ids"][:10]
        if relevant:
            recall.append(len(relevant.intersection(retrieved)) / len(relevant))
            reciprocal_rank.append(next((1 / i for i, source in enumerate(retrieved, 1)
                                         if source in relevant), 0))
        duration = prediction["latency_ms"]
        if not math.isfinite(duration) or duration < 0:
            raise ValueError("Latency must be a finite nonnegative measurement")
        latency.append(duration)
    return {"sample_size": len(labels), "status_match": sum(statuses) / len(statuses),
            "labeled_retrieval_questions": len(recall),
            "recall_at_10": sum(recall) / len(recall) if recall else None,
            "mrr_at_10": sum(reciprocal_rank) / len(reciprocal_rank) if recall else None,
            "appropriate_abstention": abstentions / expected_abstentions if expected_abstentions else None,
            "p95_latency_ms": sorted(latency)[math.ceil(.95 * len(latency)) - 1]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--corpus-version", required=True)
    parser.add_argument("--retrieval-version", required=True)
    args = parser.parse_args()
    report = evaluate(records(args.labels), records(args.predictions))
    for key in ("labels", "predictions"):
        report[key + "_sha256"] = hashlib.sha256(getattr(args, key).read_bytes()).hexdigest()
    report.update(corpus_version=args.corpus_version, retrieval_version=args.retrieval_version,
                  evaluated_at=datetime.now(timezone.utc).isoformat())
    print(json.dumps(report, indent=2))
