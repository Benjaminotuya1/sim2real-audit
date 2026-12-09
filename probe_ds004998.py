"""Can ds004998 support a human test of the plateau?

Ask OpenNeuro for the dataset's size, subjects and file listing, then look for
event or stimulation-amplitude annotations. Read-only metadata calls.
"""
import json
import requests

GQL = "https://openneuro.org/crn/graphql"

Q_SIZE = """
query($id: ID!) {
  dataset(id: $id) {
    id
    name
    summary { subjects sessions totalFiles size }
  }
}
"""
Q_FILES = """
query($id: ID!) {
  dataset(id: $id) {
    id
    snapshot { tag description }
    files(first: 200) { edges { node { filename size } } }
  }
}
"""

def gql(q, variables):
    r = requests.post(GQL, json={"query": q, "variables": variables}, timeout=40)
    return r.status_code, r.json()

code, blob = gql(Q_SIZE, {"id": "ds004998"})
print("size query", code)
print(json.dumps(blob, indent=1)[:800])

code, blob = gql(Q_FILES, {"id": "ds004998"})
print("\nfiles query", code)
if "data" in blob and blob["data"].get("dataset"):
    edges = blob["data"]["dataset"]["files"]["edges"]
    print("files returned:", len(edges))
    for e in edges[:30]:
        print(f"  {e['node']['size']/1e6:8.2f} MB  {e['node']['filename']}")
else:
    print(json.dumps(blob, indent=1)[:600])
