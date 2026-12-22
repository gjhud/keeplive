# -*- coding: utf-8 -*-
"""本地 KARDS 插画原图集索引。

把桌面上的「独立 KD原图集」接进来，供缓存重建时替换低质量缩略图，
并在特征提取时按插画内容去重（同插画副本卡只保留一张）。

原图集结构：根目录 + 10 个阵营子目录，文件名即中文卡名，例如
    苏联/T-70.jpeg
    美国/第 1 骑兵侦察小队.jpeg
    异画/…  已排除（异画与原卡同名但插画不同，不参与同名去重判定）

索引不随本文件落盘，每次进程启动时扫描一次；根目录可通过环境变量
KARDS_ART_ROOT 覆盖，缺省自动定位到 桌面/独立 KD原图集 Mk.II。
"""

from __future__ import annotations

import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


def default_art_root() -> Path:
    """定位插画原图集根目录。"""
    env = os.environ.get("KARDS_ART_ROOT", "").strip()
    if env:
        return Path(env).expanduser()
    desk = Path(os.environ.get("USERPROFILE", "~")).expanduser() / "Desktop"
    for name in sorted(os.listdir(desk)) if desk.is_dir() else []:
        full = desk / name
        if not full.is_dir():
            continue
        if "kd" in name.lower() and "原图" in name:
            return full
    return desk / "独立 KD原图集 Mk.II"


def _norm(name: str) -> str:
    """中文卡名归一化：去全角空格、括号备注、标点与多余空白。"""
    s = unicodedata.normalize("NFKC", name).lower()
    s = re.sub(r"[（(].*?[)）]", "", s)
    s = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", s)
    return s


class ArtIndex:
    """原图集索引：中文卡名归一化 -> 原图路径列表。"""

    def __init__(self, root: str | os.PathLike | None = None):
        self.root = Path(root) if root else default_art_root()
        self.by_name: dict[str, list[Path]] = {}
        self.files: list[Path] = []
        self.load()

    def load(self) -> None:
        if not self.root.is_dir():
            return
        for path in self.root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in EXTS:
                continue
            stem = path.stem
            if "异画" in stem:
                continue
            self.files.append(path)
            key = _norm(stem)
            if key:
                self.by_name.setdefault(key, []).append(path)

    def get(self, card_name_zh: str) -> Path | None:
        """按中文卡名取原图；同名多张取第一张。"""
        hits = self.by_name.get(_norm(card_name_zh))
        return hits[0] if hits else None

    def __len__(self) -> int:
        return len(self.files)


@lru_cache(maxsize=1)
def get_index() -> ArtIndex:
    return ArtIndex()