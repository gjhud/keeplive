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
out = []
for path, ops in d.get("paths", {}).items():
    if "/form" not in path:
        continue
    for method, op in ops.items():
        out.append("=== " + method.upper() + " " + path + " ===")
        out.append("summary: " + str(op.get("summary")))
        out.append("params: " + json.dumps(op.get("parameters", []), ensure_ascii=False))
        rb = op.get("requestBody")
        if rb:
            out.append("request: " + json.dumps(rb, ensure_ascii=False)[:3000])
        for code, resp in (op.get("responses") or {}).items():
            out.append(
                "resp "
                + str(code)
                + ": "
                + json.dumps(resp, ensure_ascii=False)[:1500]
            )
out.append("=== FORM SCHEMAS ===")
for name, schema in d.get("components", {}).get("schemas", {}).items():
    if "form" in name.lower() or "question" in name.lower():
        out.append("--- " + name + " ---")
        out.append(json.dumps(schema, ensure_ascii=False)[:3000])
text = "\n".join(out)
pathlib.Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\form_api.txt").write_text(
    text, encoding="utf-8"
)
print("lines", len(out))
