"""Run reviewed held-out questions through the same service used by the API."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.score_holdout import records, evaluate
from generation.extractive_summarizer import answer_query
from retrieval.hybrid_retriever import load_reviewed_hybrid
from retrieval.reviewed_corpus import ReviewedCorpus


def predict(labels, corpus, retriever):
    predictions = {}
    for key, label in labels.items():
        if label["review_status"] != "approved" or label["split"] != "held_out":
            raise ValueError("Every question must be approved and held out")
        context = {k: label[k] for k in ("as_of_date", "act_id", "category", "jurisdiction") if label.get(k)}
        start = perf_counter()
        result = answer_query(label["question"], corpus, retriever=retriever, **context)
        latency = (perf_counter() - start) * 1000
        predictions[key] = {"question_id": key, "status": result["status"],
                            "ranked_source_ids": [c["citation_id"] for c in result["citations"]],
                            "latency_ms": latency, "claims": result["claims"],
                            "corpus_version": corpus.version, "retrieval_version": result["retrieval_version"]}
    return predictions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--hybrid", action="store_true")
    args = parser.parse_args()
    labels = records(args.labels)
    corpus = ReviewedCorpus.load()
    retriever = load_reviewed_hybrid(corpus) if args.hybrid else None
    if args.hybrid and retriever is None:
        parser.error("The selected hybrid generation is unavailable")
    predictions = predict(labels, corpus, retriever)
    report = evaluate(labels, predictions)
    with args.predictions.open("x", encoding="utf-8") as stream:
        for row in predictions.values():
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps(report, indent=2))
