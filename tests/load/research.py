"""Measure authenticated POST /query latency with a disposable local test account."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import statistics
import time
from urllib import error, request
from urllib.parse import urlsplit
from uuid import uuid4


def post(url, body, cookie=None):
    headers = {"Content-Type": "application/json", "X-Requested-With": "SamvidhanAI"}
    if cookie:
        headers["Cookie"] = cookie
    payload = json.dumps(body).encode()
    return request.urlopen(request.Request(url, data=payload, headers=headers), timeout=20)


def run(base_url, users, requests_per_user):
    target = urlsplit(base_url)
    if target.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Run against a disposable local instance")
    cookies = []
    for _ in range(users):
        with post(base_url + "/auth/register", {"username": "fixture-" + uuid4().hex,
                  "password": uuid4().hex}) as response:
            cookies.append(response.headers["Set-Cookie"].split(";", 1)[0])

    def measure(cookie):
        elapsed = []
        failures = 0
        abstained = 0
        queries = ("RTI 7", "Article 21", "Compare Article 21 and Article 21A", "What is the right to privacy?", "What is the minimum wage?")
        for index in range(requests_per_user):
            start = time.perf_counter()
            try:
                with post(base_url + "/query", {"query": queries[index % len(queries)], "compose": False}, cookie) as response:
                    answer = json.load(response)
                    abstained += not bool(answer.get("citations"))
                    elapsed.append((time.perf_counter() - start) * 1000)
            except (error.URLError, TimeoutError):
                failures += 1
        with post(base_url + "/auth/logout", {}, cookie):
            pass
        return elapsed, failures, abstained

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=users) as pool:
        rows = list(pool.map(measure, cookies))
    times = sorted(ms for durations, _, _ in rows for ms in durations)
    return {"users": users, "attempted": users * requests_per_user, "succeeded": len(times),
            "errors": sum(r[1] for r in rows), "abstained": sum(r[2] for r in rows),
            "elapsed_s_including_logout": round(time.perf_counter() - start, 3),
            "p50_ms": round(statistics.median(times), 2) if times else None,
            "p95_ms": round(times[math.ceil(len(times) * .95) - 1], 2) if times else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--users", type=int, choices=range(1, 11), default=4)
    parser.add_argument("--requests-per-user", type=int, choices=range(1, 51), default=10)
    args = parser.parse_args()
    report = run(args.base_url.rstrip("/"), args.users, args.requests_per_user)
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report["errors"] or report["abstained"] else 0)
