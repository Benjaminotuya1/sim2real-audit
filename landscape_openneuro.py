"""Exhaustive-ish sweep of OpenNeuro for datasets with a graded stimulation/drug
dose ladder plus electrophysiology. Skips edges whose node is null (deleted
datasets make the whole edge null, which GraphQL reports as a partial error)."""

import json
import requests

GQL = "https://openneuro.org/crn/graphql"

Q = """query($q: DatasetSearchInput!, $first: Int) {
  advancedSearch(query: $q, first: $first) {
    edges { node { id name } }
    pageInfo { hasNextPage }
  }
}"""


def search(keyword, first=30):
    r = requests.post(
        GQL,
        json={"query": Q, "variables": {"q": {"keywords": [keyword]}, "first": first}},
        timeout=60,
    )
    blob = r.json()
    edges = (((blob.get("data") or {}).get("advancedSearch") or {}).get("edges")) or []
    hits = []
    for e in edges:
        node = (e or {}).get("node")
        if node:
            hits.append({"id": node["id"], "name": node["name"]})
    return hits, blob.get("errors")


KEYS = [
    "propofol",
    "sevoflurane",
    "desflurane",
    "anesthesia",
    "sedation",
    "dexmedetomidine",
    "deep brain stimulation",
    "subthalamic",
    "Parkinson",
    "intraoperative",
    "stimulation",
    "dose",
]

allhits = {}
for k in KEYS:
    hits, errs = search(k)
    allhits[k] = hits
    print(f"\n[{k}] {len(hits)} usable hits")
    for h in hits[:12]:
        print(f"   {h['id']}  {h['name'][:88]}")

with open("results_openneuro_keywords.json", "w", encoding="utf-8") as f:
    json.dump(allhits, f, indent=1, ensure_ascii=False)
print("\nwrote results_openneuro_keywords.json")
