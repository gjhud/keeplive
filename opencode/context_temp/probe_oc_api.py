import json
import base64
import urllib.request
from pathlib import Path

svc = "http://127.0.0.1:28894"
sid = "ses_ddf97a960ffeDr069jR37IfEsh"
pw = json.loads(Path.home().joinpath(".config/opencode/service.json").read_text(encoding="utf-8"))["password"]
token = base64.b64encode(f"opencode:{pw}".encode()).decode()

req = urllib.request.Request(
    f"{svc}/api/session/{sid}/message?type=assistant&limit=100&order=desc",
    headers={"Authorization": f"Basic {token}", "Accept": "application/json"},
)
with urllib.request.urlopen(req, timeout=10) as resp:
    raw = resp.read()

lines = ["content-type: " + resp.headers.get("content-type", "")]
data = json.loads(raw.decode("utf-8"))["data"]
for m in data:
    for p in m.get("content", []):
        if isinstance(p, dict) and p.get("type") == "text":
            lines.append("ID " + str(m.get("id")))
            lines.append("TEXT " + repr(p.get("text", "")))
            lines.append("HEX " + p.get("text", "")[:20].encode("utf-8").hex())
            try:
                lines.append("FIX " + repr(p.get("text", "").encode("gbk").decode("utf-8")))
            except Exception as e:
                lines.append("FIX FAIL " + type(e).__name__)
            break
    if len(lines) > 20:
        break

Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_api_out.txt").write_text("\n".join(lines), encoding="utf-8")
