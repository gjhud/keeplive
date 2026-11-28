import json
import urllib.request

repos = [
    ("Babaika328", "KARDS-Card-Builder", "main"),
    ("Babaika328", "KARDS-Card-Builder", "master"),
]
tree = None
for owner, repo, ref in repos:
    url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{ref}?recursive=1"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if "tree" in payload:
            tree = payload["tree"]
            print("TREE_REF", ref, "ENTRIES", len(tree))
            break
    except Exception as exc:
        print("TREE_FAIL", ref, type(exc).__name__, str(exc)[:120])

if tree:
    assets = [
        item for item in tree
        if item.get("type") == "blob"
        and (item["path"].startswith("Templates/") or item["path"].startswith("Fonts/"))
    ]
    total = sum(item.get("size", 0) for item in assets)
    print("ASSET_COUNT", len(assets), "TOTAL_BYTES", total, "MB", round(total / 1048576, 2))
    for item in assets:
        print("ASSET", item["path"], item.get("size"), item.get("sha"))
