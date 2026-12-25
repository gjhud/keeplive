"""从 B 站 opus 详情页 HTML 还原图文段落顺序（游客可见，不走 API）。

列表页的 feed 接口在本机被 412 风控，但单条动态详情页
（https://www.bilibili.com/opus/<dynamic_id>）游客可直接访问，
正文、标题、时间、配图都在 HTML 里。本模块把详情页还原成
与接口同构的 blocks，供 dynamic_docx 混排使用。
"""

import re

_TAG = re.compile(r"<[^>]+>")
# B 站图床：可能是 .jpg 原图，或 .jpg@412w_560h_1e_1c.webp 缩略图
_URL = re.compile(
    r"(?:https?:)?//i[0-3]\.hdslb\.com/[^\s\"\'\)]+\.(?:jpg|jpeg|png|webp)"
    r"(?:@[0-9]+w[0-9]+h[^\s\"\'\)]*)?"
)
# 缩略图后缀，还原成原图
_THUMB = re.compile(r"@[\d_]+w_[\d_]+h[^\.]*")
_STATIC = ("bfs/static", "/bfs/activity", "jinkela")


def _clean_url(url):
    """补协议头并去掉缩略图后缀，得到可下载的原图地址。"""
    url = url.strip()
    if url.startswith("//"):
        url = "https:" + url
    url = _THUMB.sub("", url)
    url = re.sub(r"\.(?:webp|avif)$", "", url, flags=re.I)
    if not re.search(r"\.(?:jpg|jpeg|png)$", url, flags=re.I):
        url = re.sub(r"[^0-9a-z]+\.(?:webp|avif)$", "", url, flags=re.I)
    return url


def _norm_text(html):
    """取一段 HTML 的可见文本，去标签、零宽字符与多余空白。"""
    txt = _TAG.sub(" ", html)
    txt = txt.replace("\u200b", "").replace("\u200d", "")
    return re.sub(r"\s+", " ", txt).strip()


def _content_container(html):
    """按 div 深度定位正文容器的完整片段，避免吃到评论区。"""
    m = re.search(r'class="opus-module-content\s+opus-paragraph-children"', html)
    if not m:
        return ""
    start = html.rfind("<div", 0, m.start())
    depth = 0
    end = None
    for dm in re.finditer(r"<div\b|</div>", html[start:]):
        depth += 1 if dm.group(0) == "<div" else -1
        if depth == 0:
            end = start + dm.end()
            break
    if end is None:
        return ""
    return html[start:end]


def parse_opus_detail_blocks(html):
    """解析详情页 HTML，返回保序的 blocks。"""
    body = _content_container(html or "")
    if not body:
        return []

    seen = set()
    raw = []
    # 图片可能藏在 <img> 里，也可能在 <picture> 的 srcset / 内层 img 里
    # <h1>/<h2> 是作者加的小标题，按文字保留
    for em in re.finditer(
        r"<h[12][^>]*>(.*?)</h[12]>|<p[^>]*>(.*?)</p>|<img[^>]*>|<picture[^>]*>(.*?)</picture>",
        body,
        re.S,
    ):
        tok = em.group(0)
        urls = []
        if tok.startswith("<img") or tok.startswith("<picture"):
            for u in _URL.findall(tok):
                u = _clean_url(u)
                if not u or any(s in u for s in _STATIC) or u in seen:
                    continue
                seen.add(u)
                urls.append(u)
            raw.extend([("pic", u) for u in urls])
        else:
            # 分组 1 = <h1>/<h2>，分组 2 = <p>
            inner = em.group(1) or em.group(2) or ""
            txt = _norm_text(inner)
            if txt:
                raw.append(("text", txt))
    if not raw:
        return []

    # 相邻文字合成一段；图片各自成块，保留在原文中的位置
    blocks = []
    buf = []
    for kind, val in raw:
        if kind == "text":
            buf.append(val)
        else:
            if buf:
                blocks.append({"text": " ".join(buf), "pics": []})
                buf = []
            blocks.append({"text": "", "pics": [val]})
    if buf:
        blocks.append({"text": " ".join(buf), "pics": []})
    return blocks


def parse_opus_detail_meta(html):
    """取标题、作者、时间，返回 dict（缺项为空串）。"""
    html = html or ""
    out = {"title": "", "author": "", "date": ""}
    m = re.search(r'opus-module-title__text">\s*([^<]+)', html)
    if m:
        out["title"] = _norm_text(m.group(1))
    m = re.search(r'opus-module-author__name[^>]*>\s*([^<]+)', html)
    if m:
        out["author"] = _norm_text(m.group(1))
    m = re.search(r"(\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}:\d{2})", html)
    if m:
        out["date"] = m.group(1)
    return out
