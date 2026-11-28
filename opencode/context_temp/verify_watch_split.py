import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PLUGINS = ROOT / "data" / "plugins"
sys.path.insert(0, str(PLUGINS))

from watchmode.main import WatchModePlugin
from watchmode.render import render_text_image

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\watch_split_report.txt")
cfg = json.loads((ROOT / "data" / "config" / "watchmode_config.json").read_text(encoding="utf-8-sig"))

plugin = WatchModePlugin.__new__(WatchModePlugin)
plugin.config = dict(cfg)

sample_lines = [
    "结论：长回复已支持自动拆成多张图片，字不再糊",
    "",
    "做了什么：给 watchmode 增加 max_lines_per_image，按行拆分长文本，同一条消息并列发多张图",
    "发现了什么：原逻辑按 session 收集后合成一张长图，allow_grow 让画布无限增高，QQ 缩放后文字变糊",
    "下一步：热重载并验证 2000 字样本",
    "",
]
body = "这是一段用于验证自动分图的中文测试文本，包含足够的字数来触发多张图片渲染，确保不截断不丢字。"
while sum(len(line) for line in sample_lines) < 2200:
    sample_lines.append(body)
text = "\n".join(sample_lines)

chunks = plugin._split_text_chunks(text)
lines = text.splitlines()
heights = []
paths = []
tmpdir = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\watch_split_imgs")
tmpdir.mkdir(parents=True, exist_ok=True)
for idx, chunk in enumerate(chunks, 1):
    p = tmpdir / f"page_{idx:02d}.png"
    render_text_image(
        chunk,
        p,
        size=int(cfg.get("image_size", 2)),
        font_size=int(cfg.get("font_size", 28)),
        min_font_size=int(cfg.get("min_font_size", 16)),
        margin=int(cfg.get("margin", 40)),
        line_spacing=float(cfg.get("line_spacing", 1.4)),
        font_path=str(cfg.get("font_path", "") or ""),
        allow_grow=True,
    )
    from PIL import Image
    with Image.open(p) as im:
        heights.append(im.size)
    paths.append(p.name)

joined = "\n".join(chunks)
old_path = tmpdir / "unsplit_single.png"
render_text_image(
    text,
    old_path,
    size=int(cfg.get("image_size", 2)),
    font_size=int(cfg.get("font_size", 28)),
    min_font_size=int(cfg.get("min_font_size", 16)),
    margin=int(cfg.get("margin", 40)),
    line_spacing=float(cfg.get("line_spacing", 1.4)),
    font_path=str(cfg.get("font_path", "") or ""),
    allow_grow=True,
)
with Image.open(old_path) as im:
    old_size = im.size

report = [
    "CONFIG max_lines_per_image=%s image_size=%s font_size=%s" % (
        cfg.get("max_lines_per_image"), cfg.get("image_size"), cfg.get("font_size")),
    "OLD_SINGLE_IMAGE_SIZE %s" % (old_size,),
    "SOURCE chars=%d lines=%d" % (len(text), len(lines)),
    "CHUNKS %d" % len(chunks),
    "CHUNK_LINE_COUNTS %s" % [len(c.splitlines()) for c in chunks],
    "LOSSLESS %s" % (joined == text),
    "IMAGE_SIZES %s" % heights,
    "MAX_IMAGE_HEIGHT %d" % max(h for _, h in heights),
    "FILES %s" % paths,
]
OUT.write_text("\n".join(report), encoding="utf-8")
print("WROTE", OUT, "CHUNKS", len(chunks), "LOSSLESS", joined == text)
