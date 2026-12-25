"""动态正文导出为 docx。

一条动态 -> 一个 .docx，图片按原动态里的位置插在正文中间。
QQ 官方机器人只能整包发文件，docx 是它原生能识别的格式。

块结构沿用 dynamic_fetch 的 blocks：
    [{"text": "...", "pics": ["/abs/a.jpg", ...]}, ...]

text 为空、只有图的块就是原帖里「无字只发图」的位置。
"""

import os
import re
import tempfile

try:
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from PIL import Image as PILImage

    _HAVE = True
    _WHY = ""
except Exception as exc:  # 缺库时调用方退回图片直发
    Document = None
    Pt = RGBColor = WD_ALIGN_PARAGRAPH = PILImage = None
    _HAVE = False
    _WHY = repr(exc)[:120]

# 单图插入宽度上限（docx 正文宽约 6 英寸，留边距）
MAX_IMAGE_WIDTH_PT = 468
MAX_IMAGE_HEIGHT_PT = 1200


def available():
    """python-docx 与 Pillow 是否齐备。"""
    return _HAVE


def reason():
    return _WHY


def _safe(text, limit=48):
    return re.sub(r'[\\/:*?"<>|\r\n]+', "_", str(text or ""))[:limit]


def _image_size(path, max_w, max_h):
    """按原图比例缩放，返回 (宽pt, 高pt)；读不到尺寸时给固定宽度。"""
    try:
        with PILImage.open(path) as img:
            width, height = img.size
        if width <= 0 or height <= 0:
            return max_w, None
        ratio = height / float(width)
        out_w = float(max_w)
        out_h = out_w * ratio
        if out_h > max_h:
            out_h = float(max_h)
            out_w = out_h / ratio
        return out_w, out_h
    except Exception:
        return max_w, None


def _add_text(doc, text, bold=False, size=None):
    if not text:
        return
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.bold = bool(bold)
    if size:
        run.font.size = Pt(size)


def _add_pics(doc, paths):
    for path in paths or []:
        if not path or not os.path.isfile(path):
            continue
        try:
            width, height = _image_size(
                path, MAX_IMAGE_WIDTH_PT, MAX_IMAGE_HEIGHT_PT
            )
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.add_run().add_picture(
                path,
                width=Pt(width),
                height=Pt(height) if height else None,
            )
        except Exception:
            # 常见于 progressive JPEG / 透明 PNG，重编码后重试一次
            tmp = _recolor_for_docx(path)
            if not tmp:
                continue
            try:
                para = doc.add_paragraph()
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.add_run().add_picture(
                    tmp,
                    width=Pt(width),
                    height=Pt(height) if height else None,
                )
            except Exception:
                pass
            finally:
                try:
                    os.remove(tmp)
                except Exception:
                    pass


def _recolor_for_docx(path):
    """把 python-docx 拒收的图片重编码成基线 JPEG，返回临时文件路径。

    B 站配图几乎都是 progressive JPEG，python-docx 只认基线编码，
    会直接抛 UnrecognizedImageError。带透明通道的 PNG 合成白底后再存。
    失败返回空字符串。
    """
    if not PILImage:
        return ""
    try:
        with PILImage.open(path) as im:
            im.load()
            fmt = (im.format or "").upper()
            mode = im.mode
            if fmt == "JPEG" and (im.info.get("progressive") or mode != "RGB"):
                rgb = im.convert("RGB")
            elif mode in ("RGBA", "LA", "P"):
                rgba = im.convert("RGBA")
                rgb = PILImage.new("RGB", rgba.size, (255, 255, 255))
                rgb.paste(rgba, mask=rgba.split()[-1])
            else:
                return ""
            fd, tmp = tempfile.mkstemp(suffix=".jpg", prefix="bilikards_docx_")
            os.close(fd)
            rgb.save(tmp, "JPEG", quality=88, optimize=True, progressive=False)
        return tmp
    except Exception:
        return ""


def build_docx(item, out_dir):
    """把一条动态渲染成 docx，返回文件路径；失败返回空字符串。

    Args:
        item: 动态结构，需含 ``title``/``body``/``url``，可选 ``blocks``。
        out_dir: docx 输出目录。

    Returns:
        生成的 docx 绝对路径。
    """
    if not _HAVE:
        return ""

    blocks = (item or {}).get("blocks")
    if not blocks:
        body = str((item or {}).get("body") or "")
        blocks = [
            {"text": line, "pics": []}
            for line in body.split("\n")
            if line.strip()
        ]
    if not blocks:
        return ""

    os.makedirs(str(out_dir), exist_ok=True)
    doc = Document()

    head = []
    for key in ("author", "type_label", "pub_time"):
        value = str((item or {}).get(key) or "").strip()
        if value:
            head.append(value)
    if head:
        _add_text(doc, " · ".join(head), bold=True, size=11)

    title = str((item or {}).get("title") or "").strip()
    if title:
        _add_text(doc, title, bold=True)

    seen = set()
    for block in blocks:
        _add_text(doc, str(block.get("text") or "").strip())
        for pic in block.get("pics") or []:
            if pic in seen:
                continue
            seen.add(pic)
            _add_pics(doc, [pic])

    url = str((item or {}).get("url") or "").strip()
    if url:
        para = doc.add_paragraph()
        run = para.add_run("原帖：" + url)
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x60, 0x60, 0x60)

    stamp = str((item or {}).get("id") or "") or _safe(
        (item or {}).get("title"), 20
    ) or "dynamic"
    path = os.path.join(str(out_dir), "KARDS动态_" + stamp + ".docx")
    try:
        doc.save(path)
    except Exception:
        return ""
    return path if os.path.isfile(path) else ""