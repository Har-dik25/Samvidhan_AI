"""Display the answer and source locations for an authenticated smoke-test request."""
import argparse
import getpass
import os
import requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--url", default=os.getenv("API_BASE_URL", "http://127.0.0.1:8000"))
    args = parser.parse_args()
    url = args.url.rstrip("/")
    with requests.Session() as session:
        session.headers.update({"X-Requested-With": "SamvidhanAI"})
        login = session.post(url + "/auth/login", json={"username": input("Username: "),
                             "password": getpass.getpass()}, timeout=15)
        login.raise_for_status()
        response = session.post(url + "/query", json={"query": args.query}, timeout=60)
        response.raise_for_status()
        data = response.json()
        print(data["status"], data["answer"], sep="\n")
        for ref in data["citations"]:
            print(ref["title"], ref["section"], ref["locator"], ref["source_url"])


if __name__ == "__main__":
    main()
