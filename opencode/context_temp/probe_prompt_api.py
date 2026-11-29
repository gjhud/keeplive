import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_prompt_api.txt")
password = json.loads(
    (Path.home() / ".config" / "opencode" / "service.json").read_text(encoding="utf-8")
).get("password", "")
token = base64.b64encode(("opencode:" + password).encode()).decode()
request = urllib.request.Request(
    "http://127.0.0.1:28894/openapi.json",
    headers={"Authorization": "Basic " + token},
)
doc = json.load(urllib.request.urlopen(request, timeout=30))
lines = []
for path, methods in doc.get("paths", {}).items():
    if "prompt" not in path.lower() and "message" not in path.lower():
        continue
    lines.append("PATH " + path)
    for method, spec in methods.items():
        if not isinstance(spec, dict):
            continue
        lines.append("  " + method.upper() + " " + str(spec.get("summary") or ""))
        body = spec.get("requestBody", {})
        for ctype, content in body.get("content", {}).items():
            schema = content.get("schema", {})
            ref = schema.get("$ref", "")
            if ref:
                name = ref.split("/")[-1]
                resolved = doc.get("components", {}).get("schemas", {}).get(name, {})
                lines.append("  BODY_REF " + name)
                lines.append("  " + json.dumps(resolved, ensure_ascii=False)[:4000])
            else:
                lines.append("  BODY " + json.dumps(schema, ensure_ascii=False)[:2000])
for name, schema in doc.get("components", {}).get("schemas", {}).items():
    if "prompt" in name.lower() or "delivery" in name.lower():
        lines.append("SCHEMA " + name)
        lines.append(json.dumps(schema, ensure_ascii=False)[:3000])
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
