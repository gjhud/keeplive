import base64
import json
import urllib.request
from pathlib import Path

PASSWORD = json.loads((Path.home() / ".config" / "opencode" / "service.json").read_text())["password"]
AUTH = "Basic " + base64.b64encode(f"opencode:{PASSWORD}".encode()).decode()
BASE = "http://127.0.0.1:28894"

spec = json.load(
    urllib.request.urlopen(
        urllib.request.Request(BASE + "/openapi.json", headers={"Authorization": AUTH}),
        timeout=20,
    )
)
print(json.dumps(spec["paths"]["/api/session"]["post"]["requestBody"], ensure_ascii=False, indent=2))
print("headers", json.dumps(spec["paths"]["/api/session"]["post"].get("parameters"), ensure_ascii=False, indent=2))
