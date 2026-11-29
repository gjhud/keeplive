import asyncio
import base64
import json
from pathlib import Path

import aiohttp

SERVICE = "http://127.0.0.1:28894"
service_json = Path.home() / ".config" / "opencode" / "service.json"
password = json.loads(service_json.read_text(encoding="utf-8")).get("password", "")
token = base64.b64encode(("opencode:" + password).encode()).decode()
HEADERS = {"Authorization": "Basic " + token, "Content-Type": "application/json"}

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_oc_api.txt")


async def main():
    lines = []
    async with aiohttp.ClientSession() as session:
        for path in ["/api/session", "/doc", "/openapi.json", "/api"]:
            try:
                async with session.get(
                    SERVICE + path,
                    headers=HEADERS,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    text = await resp.text()
                    lines.append("GET %s -> %d len=%d" % (path, resp.status, len(text)))
                    if resp.status == 200:
                        lines.append(text[:1500])
            except Exception as exc:
                lines.append("GET %s ERROR %s" % (path, exc))
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("WROTE", OUT)


asyncio.run(main())
