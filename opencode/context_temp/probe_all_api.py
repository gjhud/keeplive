import base64
import json
import pathlib
import urllib.request

base = "http://127.0.0.1:28894"
pw = str(
    json.loads(
        (pathlib.Path.home() / ".config" / "opencode" / "service.json").read_text(encoding="utf-8")
    ).get("password")
    or ""
)
tok = base64.b64encode(("opencode:" + pw).encode()).decode()
req = urllib.request.Request(base + "/openapi.json", headers={"Authorization": "Basic " + tok})
d = json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
out = ["=== ALL PATHS ==="]
for path, ops in d.get("paths", {}).items():
    out.append(path + "  [" + ",".join(m.upper() for m in ops) + "]")
out.append("=== SCHEMAS with question ===")
for name, schema in d.get("components", {}).get("schemas", {}).items():
    blob = json.dumps(schema, ensure_ascii=False)
    if "question" in blob.lower():
        out.append("--- " + name + " ---")
        out.append(blob[:2500])
text = "\n".join(out)
pathlib.Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\all_api.txt").write_text(
    text, encoding="utf-8"
)
print("paths", len(d.get("paths", {})), "lines", len(out))
