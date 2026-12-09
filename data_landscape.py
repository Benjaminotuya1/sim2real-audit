"""What public neuro data could test the plateau claim?

Counts datasets whose text mentions deep brain stimulation and, separately,
stimulation-amplitude sweeps. Uses the OpenNeuro GraphQL API, which returns
public dataset metadata without authentication.
"""
import json
import requests

Q = """
query($q: String) {
  advancedSearch(query: $q, first: 100) {
    edges { node { id name } }
  }
}
"""

def count(q):
    try:
        r = requests.post("https://openneuro.org/crn/graphql",
                          json={"query": Q, "variables": {"q": q}},
                          timeout=30)
        d = r.json()
        if "errors" in d:
            return None, d["errors"][0].get("message", "error")
        edges = d["data"]["advancedSearch"]["edges"]
        return len(edges), [e["node"]["name"] for e in edges[:8]]
    except Exception as e:
        return None, str(e)


for q in ["deep brain stimulation", "Parkinson", "stimulation amplitude",
          "adaptive deep brain stimulation"]:
    n, names = count(q)
    print(f"\nquery: {q}\n  datasets: {n}")
    if isinstance(names, list):
        for nm in names:
            print("   -", nm[:70])
    else:
        print("  error:", names)
