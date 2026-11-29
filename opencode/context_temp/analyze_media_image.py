from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\analyze_media_image.txt")
lines = []
with Image.open(SRC) as im:
    lines.append("path=%s" % SRC)
    lines.append("size=%s mode=%s format=%s" % (im.size, im.mode, im.format))
    rgb = im.convert("RGB")
    colors = rgb.getcolors(maxcolors=1000000)
    lines.append("distinct_colors=%s" % (len(colors) if colors else ">1000000"))
    if colors:
        top = sorted(colors, reverse=True)[:10]
        lines.append("top_colors=%s" % top)
    alpha = im.getchannel("A").getextrema() if "A" in im.getbands() else None
    lines.append("alpha_extrema=%s" % (alpha,))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
