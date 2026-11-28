"""Offline verification of the bilikards admin gate and review flow."""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

PLUGINS = r"C:\Users\Administrator\Documents\默认项目\data\plugins"
sys.path.insert(0, PLUGINS)

import bilikards.data_paths as data_paths  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="bilikards_admin_gate_"))
data_paths.ADMIN_REVIEW_FILE = TMP / "admin_reviews.json"

import bilikards.main as main  # noqa: E402
import bilikards.manual_deck as manual_deck  # noqa: E402

main._admin_reviews = {}
ADMIN = "9409958429924D11CEF91CC938C59FE5"
OTHER = "1234567890abcdef"


class FakeEvent:
    def __init__(self, sender, admin=False):
        self.sender = str(sender)
        self.admin = bool(admin)

    def is_admin(self):
        return self.admin

    def get_sender_id(self):
        return self.sender

    def get_session_id(self):
        return "session-" + self.sender

    def get_messages(self):
        return []

    def plain_result(self, text):
        return ("plain", text)

    def chain_result(self, chain):
        return ("chain", chain)


def collect(agen):
    async def run():
        return [item async for item in agen]

    return asyncio.run(run())


lines = []


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name + (" :: " + extra if extra else ""))


def texts(items):
    output = []
    for item in items:
        if isinstance(item, tuple) and len(item) == 2:
            output.append(str(item[1]))
        else:
            output.append(str(item))
    return "\n".join(output)


check("_is_admin configured sender", main._is_admin(FakeEvent(ADMIN)))
check("_is_admin event flag", main._is_admin(FakeEvent(OTHER, admin=True)))
check("_is_admin ordinary sender", not main._is_admin(FakeEvent(OTHER)))

allowed, rid = main._require_admin(FakeEvent(OTHER), "import", "demo payload")
check("non-admin queues review", not allowed and rid.startswith("RV-"), rid)
entry = main._admin_reviews[rid]
check("review sender preserved", entry["sender"] == OTHER, entry["sender"])
check("review persisted", data_paths.ADMIN_REVIEW_FILE.is_file())
check("review detail", entry["detail"] == "demo payload", entry["detail"])

allowed2, rid2 = main._require_admin(FakeEvent(ADMIN), "import", "admin call")
check("admin bypasses queue", allowed2 and rid2 == "")

notice = main._admin_review_notice(rid, "setid", "Xx Yy")
check("notice has id", rid in notice)
check("notice tells approve", "kards approve " + rid in notice)

called = []
original = manual_deck.set_permanent_id


def fake_set_permanent_id(target, new_id):
    called.append((target, new_id))
    return {"name": "demo", "old_id": target, "new_id": new_id}


manual_deck.set_permanent_id = fake_set_permanent_id

plugin = main.BiliKards.__new__(main.BiliKards)
output = collect(plugin._manual_set_id(FakeEvent(OTHER), "Xx Yy"))
check("non-admin setid blocked", not called and "管理员审核" in texts(output), texts(output))

output = collect(plugin._manual_set_id(FakeEvent(ADMIN), "Xx Yy"))
check("admin setid executed", called == [("Xx", "Yy")], str(called))

main._admin_reviews = {}
data_paths.ADMIN_REVIEW_FILE.write_text("{}", encoding="utf-8")
called.clear()
output = collect(plugin._manual_set_id(FakeEvent(OTHER), "Aa Bb"))
review_ids = [key for key, item in main._admin_reviews.items() if item.get("status") == "pending"]
check("setid review queued", len(review_ids) == 1 and not called, str(review_ids))
queued_id = review_ids[0]

output = collect(plugin._manual_review_list(FakeEvent(OTHER)))
check("non-admin cannot list reviews", "仅管理员" in texts(output), texts(output))

output = collect(plugin._manual_review_list(FakeEvent(ADMIN)))
check("admin sees review", queued_id in texts(output), texts(output))

output = collect(plugin._manual_review_approve(FakeEvent(ADMIN), queued_id.lower()))
check("approve case-insensitive", "已批准审核" in texts(output), texts(output))
check("approve replay used original args", called == [("Aa", "Bb")], str(called))
check("approve marked status", main._admin_reviews[queued_id]["status"] == "approved")

output = collect(plugin._manual_review_approve(FakeEvent(ADMIN), queued_id))
check("double approve rejected", "已处理" in texts(output), texts(output))

main._admin_reviews = {}
data_paths.ADMIN_REVIEW_FILE.write_text("{}", encoding="utf-8")
allowed3, rid3 = main._require_admin(FakeEvent(OTHER), "cancel", "demo draft")
output = collect(plugin._manual_review_reject(FakeEvent(ADMIN), rid3))
check("reject works", "已驳回审核" in texts(output), texts(output))
check("reject marked status", main._admin_reviews[rid3]["status"] == "rejected")

manual_deck.set_permanent_id = original

check("fix read-only helper intact", callable(plugin._fix_card_id))

out_path = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_admin_gate.txt")
out_path.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", out_path, "PASS", sum(1 for line in lines if line.startswith("PASS")), "FAIL", sum(1 for line in lines if line.startswith("FAIL")))
