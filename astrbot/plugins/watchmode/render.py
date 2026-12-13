"""Render intercepted plain text into a horizontal image.

Background follows the text prefix: ``【需答复】`` uses white with black
text and a red border reminder, all other progress output uses white with black text.
"""

from __future__ import annotations

import time
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKGROUND = (255, 255, 255)  # 进度图片：白底黑字
QUESTION_BACKGROUND = (255, 255, 255)  # 【需答复】图片：白底
QUESTION_TEXT = (0, 0, 0)  # 白底配黑字，保证可读
QUESTION_BORDER = (255, 0, 0)  # 【需答复】图片：红色边框提醒
QUESTION_BORDER_WIDTH = 4
QUESTION_PREFIX = "【需答复】"

FONT_CANDIDATES = (
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    candidates = [path] if path else list(FONT_CANDIDATES)
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for char in paragraph:
            trial = current + char
            if current and draw.textlength(trial, font=font) > max_width:
                lines.append(current)
                current = char
            else:
                current = trial
        if current:
            lines.append(current)
    return lines


def render_text_image(
    text: str,
    output: Path | None = None,
    *,
    size: int = 1080,
    font_size: int = 36,
    min_font_size: int = 16,
    margin: int = 64,
    line_spacing: float = 1.4,
    font_path: str = "",
    allow_grow: bool = False,
    background: tuple | None = None,
) -> Path:
    """Render *text* on a horizontal 1:5 (height:width) image.

    Background is picked from the text prefix unless explicitly overridden.

    ``size`` is the image height; the width is always ``size * 5``.
    Long text is shrunk down to ``min_font_size``; if it still does not fit,
    the tail is replaced with an ellipsis marker. When ``allow_grow`` is true,
    the width stays fixed and the canvas grows taller instead of truncating.
    """
    height = max(256, int(size))
    width = height * 5
    margin = max(8, int(margin))
    min_font_size = max(10, int(min_font_size))

    # 输出时按前缀识别配色：【需答复】白底黑字 + 红色边框，其余白底黑字。
    is_question = (text or "").lstrip().startswith(QUESTION_PREFIX)
    bg = background if background is not None else (
        QUESTION_BACKGROUND
        if is_question
        else BACKGROUND
    )
    text_color = QUESTION_TEXT if is_question else (0, 0, 0)

    # 用临时画布计算换行，最终画布按实际需要的高度创建。
    scratch = Image.new("RGB", (10, 10), bg)
    draw = ImageDraw.Draw(scratch)

    current_size = max(min_font_size, int(font_size))
    while True:
        font = _load_font(font_path, current_size)
        max_width = width - margin * 2
        lines = _wrap_lines(draw, text, font, max_width)
        line_height = max(1, int(current_size * line_spacing))
        max_height = height - margin * 2
        if len(lines) * line_height <= max_height:
            break
        if allow_grow:
            # 宽度保持不变，只增高画布，QQ 上不会被过度压缩。
            height = margin * 2 + len(lines) * line_height + 64
            max_height = height - margin * 2
            break
        if current_size <= min_font_size:
            break
        current_size -= 2

    max_lines = max(1, max_height // line_height)
    if len(lines) > max_lines:
        marker = "……（内容过长已截断）"
        lines = lines[: max_lines - 1] + [marker]

    image = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(image)
    if is_question:
        inset = max(0, QUESTION_BORDER_WIDTH - 1)
        draw.rectangle(
            (inset, inset, width - 1 - inset, height - 1 - inset),
            outline=QUESTION_BORDER,
            width=QUESTION_BORDER_WIDTH,
        )
    y = margin
    for line in lines:
        draw.text((margin, y), line, font=font, fill=text_color)
        y += line_height

    if output is None:
        output = (
            Path.cwd()
            / "data"
            / "temp"
            / "watchmode"
            / f"watch_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}.png"
        )
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG")
    return output
