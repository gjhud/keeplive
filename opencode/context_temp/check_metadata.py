from pathlib import Path

local = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\metadata.yaml")
up = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_upstream\metadata.yaml")
for label, p in (("LOCAL", local), ("UPSTREAM", up)):
    raw = p.read_bytes()
    print("===", label, "len", len(raw), "===")
    text = raw.decode("utf-8", "replace")
    for i, line in enumerate(text.splitlines(), 1):
        print(f"{i:02d}: {line}")
