import base64
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
import uuid

BASE = r"C:\Users\Administrator\Documents\默认项目"
cfg = json.load(open(BASE + r"\data\cmd_config.json", encoding="utf-8-sig"))
dash = cfg["dashboard"]
secret = dash["jwt_secret"]
username = dash["username"]


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
payload = b64url(
    json.dumps(
        {"username": username, "exp": int(time.time()) + 3600},
        separators=(",", ":"),
    ).encode()
)
signing_input = f"{header}.{payload}".encode("ascii")
signature = b64url(hmac.new(secret.encode(), signing_input, hashlib.sha256).digest())
token = f"{header}.{payload}.{signature}"
headers = {"Authorization": "Bearer " + token}

image_path = BASE + r"\data\temp\merged_deck_20261127.jpg"
filename = "merged_deck_20261127.jpg"
file_bytes = open(image_path, "rb").read()
boundary = "----ocboundary" + uuid.uuid4().hex
multipart = b"".join(
    [
        ("--" + boundary + "\r\n").encode(),
        (
            'Content-Disposition: form-data; name="file"; filename="'
            + filename
            + '"\r\nContent-Type: image/jpeg\r\n\r\n'
        ).encode(),
        file_bytes,
        ("\r\n--" + boundary + "--\r\n").encode(),
    ]
)
upload_req = urllib.request.Request(
    "http://127.0.0.1:6185/api/chat/post_file",
    data=multipart,
    headers={
        **headers,
        "Content-Type": "multipart/form-data; boundary=" + boundary,
    },
)
try:
    with urllib.request.urlopen(upload_req, timeout=30) as resp:
        upload_result = json.loads(resp.read().decode("utf-8"))
except urllib.error.HTTPError as exc:
    print("UPLOAD HTTP", exc.code, exc.read().decode("utf-8", "replace"))
    raise SystemExit(1)
print("UPLOAD", json.dumps(upload_result, ensure_ascii=False))
attachment_id = upload_result["data"]["attachment_id"]

body = {
    "umo": "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5",
    "message": [{"type": "image", "attachment_id": attachment_id, "filename": filename}],
}
send_req = urllib.request.Request(
    "http://127.0.0.1:6185/api/v1/im/messages",
    data=json.dumps(body).encode("utf-8"),
    headers={**headers, "Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(send_req, timeout=30) as resp:
        print("SEND", resp.status, resp.read().decode("utf-8", "replace"))
except urllib.error.HTTPError as exc:
    print("SEND HTTP", exc.code, exc.read().decode("utf-8", "replace"))
