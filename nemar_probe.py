"""Walk a NEMAR-native dataset's directory tree (JSON listing API) and print
file sizes, so the feasibility of an analysis can be judged before downloading."""

import sys
import requests

BASE = "https://data.nemar.org"


def listing(path):
    url = f"{BASE}/{path}/"
    r = requests.get(url, timeout=40)
    r.raise_for_status()
    return r.json()


def walk(path, depth=0, maxdepth=3):
    node = listing(path)
    kids = node.get("children", [])
    for k in kids:
        name = k["name"]
        kind = k["kind"]
        child = f"{path}/{name}" if path else name
        if kind == "dir":
            print("  " * depth + f"[dir] {name}")
            if depth + 1 < maxdepth:
                try:
                    walk(child, depth + 1, maxdepth)
                except Exception as exc:
                    print("  " * (depth + 1) + f"(listing failed: {exc})")
        else:
            size = k.get("size", 0) or 0
            print("  " * depth + f"{size/1e6:9.2f} MB  {name}")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "nm000446/v1.0.3"
    depth = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    walk(target, 0, depth)
