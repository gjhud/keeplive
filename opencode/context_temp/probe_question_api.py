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
    if any(k in path.lower() for k in ("question", "permission", "prompt")):
        for method, op in ops.items():
            out.append(
                method.upper()
                + " "
                + path
                + " :: "
                + str(op.get("summary") or op.get("operationId") or "")
            )
            for prm in op.get("parameters", []) or []:
                out.append("   param " + str(prm.get("name")) + " in=" + str(prm.get("in")))
            rb = op.get("requestBody")
            if rb:
                out.append(
                    "   body "
                    + json.dumps(rb.get("content", {}), ensure_ascii=False)[:800]
                )
text = "\n".join(out)
pathlib.Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\question_api.txt").write_text(
    text, encoding="utf-8"
)
print("lines", len(out))
