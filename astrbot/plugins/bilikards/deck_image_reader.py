# -*- coding: utf-8 -*-
"""Recognize a KARDS deck code from a deck image.

The reader does not assume the image was rendered by this plugin.  It first
tries the fixed 10x4 bilikards montage as a fast path, then falls back to a
generic card-rectangle detector that rebuilds the grid from the detected card
boxes.  Local card-art matching is the primary recognizer; an optional vision
model fills unresolved tiles or reads an unsupported layout as a last resort.
"""

from __future__ import annotations

import asyncio
import collections
import difflib
import io
import json
import math
import os
import re
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps

from . import data_paths, deck_code, deck_image, manual_deck

# ---------------------------------------------------------------------------
# Layout / matching constants
# ---------------------------------------------------------------------------

BASE_W, BASE_H = 1300, 842
FAST_COLS, FAST_ROWS = 10, 4
FAST_X, FAST_Y = 50, 120
FAST_TILE_W, FAST_TILE_H = 120, 168
FAST_CARD_SLOTS = 39

MIN_WIDTH, MIN_HEIGHT = 650, 420
MAX_ANALYSIS_SIDE = 2000
DETECT_MAX_SIDE = 1600

FULL_SIZE = (56, 79)
ART_SIZE = (48, 36)
ART_BOX = (0.06, 0.10, 0.94, 0.50)
# Base/veteran printings can share virtually the same illustration, so their
# primary max(full, art) scores tie.  Their stats band (bottom of the card) is
# the reliable distinguishing region: 64x24 grayscale z-score cosine separates
# e.g. Ah vs mP by ~0.44 while full/art differ by <0.02.  The detail channel is
# only used to break ties inside a near-duplicate cluster, never as part of the
# primary score (it is too sensitive to blur/compression for that).
DETAIL_SIZE = (64, 24)
DETAIL_BOX = (0.05, 0.78, 0.95, 0.93)
DETAIL_TIE_CLUSTER = 0.02

TILE_HIT = 0.86
TILE_MARGIN = 0.002
AMBIGUOUS_MARGIN = 0.02
DETAIL_HIT = 0.45
DETAIL_MARGIN = 0.08
VISION_VERIFY_MIN = 0.50
VISION_MAX_TILES = 8
VISION_MAX_ATTEMPTS = 3

CACHE_VERSION = 2
CACHE_NAME = "deck_image_refs_v2.npz"
CACHE_SIGNATURE_KEY = "built_from"

FACTION_CN = getattr(deck_code, "FACTION_CN", {})
FACTION_CODE = getattr(deck_code, "FACTION_CODE", {})
FACTION_COLORS = getattr(deck_image, "FACTION_COLORS", {})

_FACTION_BY_LOWER = {str(k).lower(): k for k in FACTION_CODE}
_NEUTRAL_FACTIONS = {"", "neutral", "中立"}

_templates_cache: dict[str, Any] = {}
_name_index_cache: dict[str, Any] = {}

# Words that should not be treated as a generic name collision.
_ALT_SUFFIX_RE = re.compile(r"[-－—]?(异画|異畫|异画版|異畫版)$", re.IGNORECASE)


def _norm_name(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = _ALT_SUFFIX_RE.sub("", text)
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", text)


def _canonical_import_map() -> dict[str, str]:
    """Map lower-case card_id -> canonical (non-alt-art) import_id."""
    result: dict[str, str] = {}
    cards = getattr(deck_code, "CARDS", {}) or {}
    for import_id, row in cards.items():
        if not row or len(row) < 2 or not row[0]:
            continue
        cid = str(row[0]).lower()
        is_alt = ("异画" in str(row[1])) or ("異畫" in str(row[1]))
        if cid not in result:
            result[cid] = str(import_id)
        else:
            old_id = result[cid]
            old_row = cards.get(old_id) or []
            old_alt = ("异画" in str(old_row[1])) if len(old_row) > 1 else False
            if old_alt and not is_alt:
                result[cid] = str(import_id)
    return result


def _alt_import_ids() -> set[str]:
    cards = getattr(deck_code, "CARDS", {}) or {}
    result = set()
    for import_id, row in cards.items():
        if len(row) > 1 and ("异画" in str(row[1]) or "異畫" in str(row[1])):
            result.add(str(import_id))
    return result


def _load_cache_signature() -> str:
    cards_file = data_paths.CARDS_FILE
    try:
        st = cards_file.stat()
        cards_sig = f"{st.st_mtime_ns}:{st.st_size}"
    except OSError:
        cards_sig = "0:0"
    cache_dir = data_paths.CARD_CACHE_DIR
    count = 0
    max_mtime = 0
    try:
        for item in cache_dir.iterdir():
            if item.is_file() and item.suffix.lower() in {
                ".webp", ".png", ".jpg", ".jpeg", ".bmp"
            }:
                count += 1
                try:
                    max_mtime = max(max_mtime, item.stat().st_mtime_ns)
                except OSError:
                    pass
    except OSError:
        pass
    return f"v{CACHE_VERSION}:{cards_sig}:{count}:{max_mtime}"


def _zscore_unit(gray: Image.Image, size: tuple[int, int]) -> np.ndarray:
    arr = np.asarray(gray.resize(size, Image.LANCZOS), dtype=np.float32).ravel()
    if arr.size == 0:
        return np.zeros(0, dtype=np.float32)
    std = float(arr.std())
    if std < 1e-4:
        return np.zeros(arr.size, dtype=np.float32)
    arr = (arr - float(arr.mean())) / std
    norm = float(np.linalg.norm(arr))
    if norm < 1e-6:
        return np.zeros(arr.size, dtype=np.float32)
    return arr / norm


def _ratio_crop(image: Image.Image, ratios: tuple[float, float, float, float]) -> Image.Image:
    w, h = image.size
    x0, y0, x1, y1 = ratios
    box = (
        max(0, int(round(w * x0))),
        max(0, int(round(h * y0))),
        min(w, max(1, int(round(w * x1)))),
        min(h, max(1, int(round(h * y1)))),
    )
    if box[2] <= box[0] or box[3] <= box[1]:
        return image
    return image.crop(box)


def _art_crop(image: Image.Image) -> Image.Image:
    return _ratio_crop(image, ART_BOX)


def _detail_crop(image: Image.Image) -> Image.Image:
    return _ratio_crop(image, DETAIL_BOX)


def _features_for(
    image: Image.Image,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rgb = image.convert("RGB")
    gray = rgb.convert("L")
    full = _zscore_unit(gray, FULL_SIZE)
    art = _zscore_unit(_art_crop(rgb).convert("L"), ART_SIZE)
    detail = _zscore_unit(_detail_crop(rgb).convert("L"), DETAIL_SIZE)
    return full, art, detail


def _primary_score(full_score: float, art_score: float) -> float:
    order = (float(full_score), float(art_score))
    return max(order)


def _build_templates(signature: str) -> dict[str, Any]:
    cards_file = data_paths.CARDS_FILE
    by_cid: dict[str, str] = {}
    all_ids: dict[str, list[str]] = collections.defaultdict(list)
    for import_id, row in (getattr(deck_code, "CARDS", {}) or {}).items():
        if row and len(row) > 0 and row[0]:
            all_ids[str(row[0]).lower()].append(str(import_id))
    for cid, ids in all_ids.items():
        alt_ids = _alt_import_ids()
        non_alt = [i for i in ids if i not in alt_ids]
        # Prefer the non-alt-art prototype; fall back to the first id.
        by_cid[cid] = sorted(non_alt)[0] if non_alt else sorted(ids)[0]

    cache_dir = data_paths.CARD_CACHE_DIR
    cid_list: list[str] = []
    iid_list: list[str] = []
    full_list: list[np.ndarray] = []
    art_list: list[np.ndarray] = []
    detail_list: list[np.ndarray] = []
    skipped = 0
    if not cards_file.exists() or not cache_dir.exists():
        return {
            "version": CACHE_VERSION,
            "signature": signature,
            "card_ids": [],
            "import_ids": [],
            "feats_full": np.zeros((0, FULL_SIZE[0] * FULL_SIZE[1]), dtype=np.float32),
            "feats_art": np.zeros((0, ART_SIZE[0] * ART_SIZE[1]), dtype=np.float32),
            "feats_detail": np.zeros((0, DETAIL_SIZE[0] * DETAIL_SIZE[1]), dtype=np.float32),
            "by_cid": by_cid,
            "skipped": skipped,
        }

    try:
        entries = sorted(cache_dir.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        entries = []
    valid_suffixes = {".webp", ".png", ".jpg", ".jpeg", ".bmp"}
    loaded: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    for path in entries:
        if not path.is_file() or path.name.startswith("_"):
            continue
        if path.suffix.lower() not in valid_suffixes:
            continue
        cid = path.stem.lower()
        if cid in loaded or cid not in by_cid:
            continue
        try:
            with Image.open(path) as im:
                im.load()
                rgb = im.convert("RGB")
            full, art, detail = _features_for(rgb)
        except Exception:
            skipped += 1
            continue
        loaded[cid] = (full, art, detail)
        cid_list.append(cid)
        iid_list.append(by_cid[cid])
        full_list.append(full)
        art_list.append(art)
        detail_list.append(detail)

    if full_list:
        feats_full = np.stack(full_list).astype(np.float32)
        feats_art = np.stack(art_list).astype(np.float32)
        feats_detail = np.stack(detail_list).astype(np.float32)
    else:
        feats_full = np.zeros((0, FULL_SIZE[0] * FULL_SIZE[1]), dtype=np.float32)
        feats_art = np.zeros((0, ART_SIZE[0] * ART_SIZE[1]), dtype=np.float32)
        feats_detail = np.zeros((0, DETAIL_SIZE[0] * DETAIL_SIZE[1]), dtype=np.float32)
    return {
        "version": CACHE_VERSION,
        "signature": signature,
        "card_ids": cid_list,
        "import_ids": iid_list,
        "feats_full": feats_full,
        "feats_art": feats_art,
        "feats_detail": feats_detail,
        "by_cid": by_cid,
        "skipped": skipped,
    }


def _load_templates(force_rebuild: bool = False) -> dict[str, Any]:
    global _templates_cache
    signature = _load_cache_signature()
    if (
        not force_rebuild
        and _templates_cache
        and _templates_cache.get("signature") == signature
    ):
        return _templates_cache

    cache_path = Path(data_paths.DATA_DIR) / CACHE_NAME
    if not force_rebuild and cache_path.exists():
        try:
            with np.load(cache_path, allow_pickle=False) as data:
                saved_sig = str(data[CACHE_SIGNATURE_KEY].item()) if CACHE_SIGNATURE_KEY in data else ""
                if saved_sig == signature and "feats_detail" in data:
                    result = {
                        "version": int(data["version"].item()),
                        "signature": saved_sig,
                        "card_ids": [str(x) for x in data["card_ids"].tolist()],
                        "import_ids": [str(x) for x in data["import_ids"].tolist()],
                        "feats_full": data["feats_full"].astype(np.float32),
                        "feats_art": data["feats_art"].astype(np.float32),
                        "feats_detail": data["feats_detail"].astype(np.float32),
                        "by_cid": _canonical_import_map(),
                        "skipped": 0,
                    }
                    _templates_cache = result
                    return result
        except Exception:
            pass

    result = _build_templates(signature)
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = cache_path.with_name(cache_path.name + ".tmp.npz")
        np.savez_compressed(
            tmp_path,
            version=np.array(CACHE_VERSION),
            built_from=np.array(signature),
            card_ids=np.array(result["card_ids"], dtype=np.str_),
            import_ids=np.array(result["import_ids"], dtype=np.str_),
            feats_full=result["feats_full"],
            feats_art=result["feats_art"],
            feats_detail=result["feats_detail"],
        )
        os.replace(tmp_path, cache_path)
    except Exception:
        # A cache write failure must not break recognition.
        pass
    _templates_cache = result
    return result


def _match_candidates(
    templates: dict[str, Any], image: Image.Image, top_k: int = 5
) -> list[dict[str, Any]]:
    full, art, detail = _features_for(image)
    card_ids = templates.get("card_ids") or []
    import_ids = templates.get("import_ids") or []
    if not card_ids:
        return []
    full_scores = templates["feats_full"] @ full
    art_scores = templates["feats_art"] @ art
    detail_scores = templates["feats_detail"] @ detail
    scores = np.maximum(full_scores, art_scores)
    order = np.argsort(-scores)[: max(12, top_k * 3)]
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for idx in order:
        i = int(idx)
        cid = card_ids[i]
        if cid in seen:
            continue
        seen.add(cid)
        result.append(
            {
                "card_id": cid,
                "import_id": import_ids[i],
                "score": float(scores[i]),
                "detail": float(detail_scores[i]),
                "components": {
                    "full": round(float(full_scores[i]), 4),
                    "art": round(float(art_scores[i]), 4),
                    "detail": round(float(detail_scores[i]), 4),
                },
            }
        )
        if len(result) >= top_k:
            break
    return result


def _resolve_near_duplicates(
    candidates: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any], float] | None:
    """Break a primary-score tie using the bottom stats band.

    Returns ``(winner, runner_up, detail_margin)`` when the detail channel can
    tell two near-duplicate printings apart, else ``None``.
    """
    if len(candidates) < 2:
        return None
    top_score = float(candidates[0]["score"])
    cluster = [
        c for c in candidates if top_score - float(c["score"]) <= DETAIL_TIE_CLUSTER
    ]
    if len(cluster) < 2:
        return None
    ranked = sorted(
        cluster,
        key=lambda c: (float(c.get("detail", -1.0)), float(c["score"])),
        reverse=True,
    )
    winner, runner_up = ranked[0], ranked[1]
    detail_top = float(winner.get("detail", -1.0))
    detail_margin = detail_top - float(runner_up.get("detail", -1.0))
    if detail_top >= DETAIL_HIT and detail_margin >= DETAIL_MARGIN:
        return winner, runner_up, detail_margin
    return None


def _score_for_iid(
    templates: dict[str, Any], image: Image.Image, import_id: str
) -> float | None:
    """Return the best primary (max of full/art) similarity for an import_id."""
    cid_by_iid = {
        iid: cid
        for cid, iid in zip(
            templates.get("card_ids") or [], templates.get("import_ids") or []
        )
    }
    cid = cid_by_iid.get(str(import_id))
    if cid is None:
        return None
    full, art, _detail = _features_for(image)
    best = None
    for i, item_cid in enumerate(templates.get("card_ids") or []):
        if item_cid != cid:
            continue
        score = _primary_score(
            float(templates["feats_full"][i] @ full),
            float(templates["feats_art"][i] @ art),
        )
        best = score if best is None else max(best, score)
    return best


# ---------------------------------------------------------------------------
# Image preparation / HQ helpers
# ---------------------------------------------------------------------------


def load_image(source: Any) -> Image.Image:
    """Load a path / bytes / file-like / PIL image as an RGB PIL image."""
    if isinstance(source, Image.Image):
        im = source.copy()
    elif isinstance(source, (bytes, bytearray)):
        with Image.open(io.BytesIO(bytes(source))) as tmp:
            tmp.load()
            im = tmp.copy()
    elif hasattr(source, "read"):
        raw = source.read()
        with Image.open(io.BytesIO(raw)) as tmp:
            tmp.load()
            im = tmp.copy()
    else:
        path = Path(str(source))
        with Image.open(path) as tmp:
            tmp.load()
            im = tmp.copy()
    im = ImageOps.exif_transpose(im).convert("RGB")
    if max(im.size) > MAX_ANALYSIS_SIDE:
        im.thumbnail((MAX_ANALYSIS_SIDE, MAX_ANALYSIS_SIDE), Image.LANCZOS)
    return im


def _is_neutral(faction: Any) -> bool:
    return str(faction or "").strip().lower() in _NEUTRAL_FACTIONS


def _hq_faction_from_card_id(card_id: Any) -> str | None:
    cid = str(card_id or "").strip().lower()
    if not cid.startswith("hq_"):
        return None
    suffix = cid[3:]
    for key in FACTION_CODE:
        if str(key).lower() == suffix:
            return key
    return None


def _rgb_distance(a: np.ndarray, b: Any) -> float:
    b_arr = np.asarray(b, dtype=np.float32)
    return float(np.linalg.norm(a.astype(np.float32) - b_arr))


def _classify_placeholder_hq(tile: Image.Image) -> tuple[str, float] | None:
    """Recognize the bilikards-style dark HQ tile with a faction-colored frame."""
    try:
        rgb = np.asarray(tile.convert("RGB"), dtype=np.float32)
    except Exception:
        return None
    h, w = rgb.shape[:2]
    if w < 20 or h < 20:
        return None
    # The tile must look like a dark panel rather than a normal bright card.
    center = rgb[int(h * 0.28) : int(h * 0.72), int(w * 0.25) : int(w * 0.75)]
    if center.size == 0:
        return None
    center_med = np.median(center.reshape(-1, 3), axis=0)
    if float(center_med.mean()) > 110:
        return None

    # Scan a narrow band near all four edges for the colored frame and pick
    # the closest faction color.  Contour detection can crop 1-4px inside the
    # card edge, so a single fixed pixel offset is not reliable.
    y0, y1 = max(0, int(h * 0.15)), min(h, int(h * 0.85))
    x0, x1 = max(0, int(w * 0.15)), min(w, int(w * 0.85))
    best_faction = ""
    best_dist = float("inf")
    for frac in np.linspace(0.01, 0.12, 18):
        bx = min(w - 1, max(0, int(round(w * float(frac)))))
        by = min(h - 1, max(0, int(round(h * float(frac)))))
        if y1 > y0:
            for x in (bx, w - 1 - bx):
                med = np.median(rgb[y0:y1, x, :], axis=0)
                for faction, color in FACTION_COLORS.items():
                    if _is_neutral(faction):
                        continue
                    dist = _rgb_distance(med, color)
                    if dist < best_dist:
                        best_dist = dist
                        best_faction = faction
        if x1 > x0:
            for y in (by, h - 1 - by):
                med = np.median(rgb[y, x0:x1, :], axis=0)
                for faction, color in FACTION_COLORS.items():
                    if _is_neutral(faction):
                        continue
                    dist = _rgb_distance(med, color)
                    if dist < best_dist:
                        best_dist = dist
                        best_faction = faction
    if best_faction and best_dist <= 70.0:
        return best_faction, best_dist
    return None


def _tile_is_blank(tile: Image.Image) -> bool:
    try:
        gray = np.asarray(tile.convert("L"), dtype=np.float32)
    except Exception:
        return True
    if gray.size == 0:
        return True
    # Dark background with only faint stripes / compression noise.
    return float(gray.std()) < 5.0 and float(gray.mean()) < 70.0


# ---------------------------------------------------------------------------
# Generic card-box detection and grid reconstruction
# ---------------------------------------------------------------------------


def _boxes_from_mask(
    mask: np.ndarray, img_w: int, img_h: int
) -> list[dict[str, float]]:
    import cv2

    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = contours[0] if len(contours) == 2 else contours[1]
    img_area = float(img_w * img_h)
    boxes: list[dict[str, float]] = []
    for cnt in cnts:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw <= 0 or bh <= 0:
            continue
        aspect = bw / float(bh)
        area = float(cv2.contourArea(cnt))
        rect_area = float(bw * bh)
        if aspect < 0.52 or aspect > 0.92:
            continue
        if area < img_area * 0.0015 or area > img_area * 0.20:
            continue
        fill = area / rect_area if rect_area else 0.0
        if fill < 0.70:
            continue
        boxes.append(
            {
                "x": float(x),
                "y": float(y),
                "w": float(bw),
                "h": float(bh),
                "cx": x + bw / 2.0,
                "cy": y + bh / 2.0,
                "area": area,
                "fill": fill,
            }
        )
    return boxes


def _dedup_boxes(boxes: list[dict[str, float]]) -> list[dict[str, float]]:
    boxes = sorted(boxes, key=lambda b: (b["area"], b["fill"]), reverse=True)
    kept: list[dict[str, float]] = []
    for box in boxes:
        duplicate = False
        for other in kept:
            ix0 = max(box["x"], other["x"])
            iy0 = max(box["y"], other["y"])
            ix1 = min(box["x"] + box["w"], other["x"] + other["w"])
            iy1 = min(box["y"] + box["h"], other["y"] + other["h"])
            iw = max(0.0, ix1 - ix0)
            ih = max(0.0, iy1 - iy0)
            inter = iw * ih
            union = box["w"] * box["h"] + other["w"] * other["h"] - inter
            iou = inter / union if union > 0 else 0.0
            if iou > 0.6:
                duplicate = True
                break
            if (
                abs(box["cx"] - other["cx"]) < min(box["w"], other["w"]) * 0.25
                and abs(box["cy"] - other["cy"]) < min(box["h"], other["h"]) * 0.25
            ):
                duplicate = True
                break
        if not duplicate:
            kept.append(box)
    return kept


def _detect_card_boxes(image: Image.Image) -> list[dict[str, float]]:
    """Detect card-like rectangles in an RGB image; coordinates in input pixels."""
    import cv2

    orig_w, orig_h = image.size
    proc = image
    scale = 1.0
    if max(orig_w, orig_h) > DETECT_MAX_SIDE:
        scale = DETECT_MAX_SIDE / float(max(orig_w, orig_h))
        proc = image.resize(
            (max(1, int(round(orig_w * scale))), max(1, int(round(orig_h * scale)))),
            Image.LANCZOS,
        )
    arr = np.asarray(proc, dtype=np.uint8)
    h, w = arr.shape[:2]
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    blur = cv2.GaussianBlur(gray, (3, 3), 0)

    candidates: list[dict[str, float]] = []
    # Edge-based candidates: outer card frame.
    for lo, hi in ((35, 110), (70, 180)):
        edges = cv2.Canny(blur, lo, hi)
        candidates.extend(_boxes_from_mask(edges, w, h))

    # Difference-from-background candidates: handles low-contrast frames.
    try:
        border = np.concatenate(
            [
                arr[: min(6, h), :, :].reshape(-1, 3),
                arr[max(0, h - 6) :, :, :].reshape(-1, 3),
                arr[:, : min(6, w), :].reshape(-1, 3),
                arr[:, max(0, w - 6) :, :].reshape(-1, 3),
            ],
            axis=0,
        )
        bg = np.median(border, axis=0)
        diff = np.max(np.abs(arr.astype(np.int16) - bg.astype(np.int16)), axis=2)
        mask = (diff > 28).astype(np.uint8) * 255
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
        candidates.extend(_boxes_from_mask(mask, w, h))
    except Exception:
        pass

    boxes = _dedup_boxes(candidates)
    if scale != 1.0:
        inv = 1.0 / scale
        for box in boxes:
            box["x"] *= inv
            box["y"] *= inv
            box["w"] *= inv
            box["h"] *= inv
            box["cx"] = box["x"] + box["w"] / 2.0
            box["cy"] = box["y"] + box["h"] / 2.0
            box["area"] *= inv * inv
    return boxes


def _cluster_1d(values: list[float], tol: float) -> list[dict[str, Any]]:
    if not values:
        return []
    ordered = sorted(values)
    clusters: list[list[float]] = [[ordered[0]]]
    for value in ordered[1:]:
        if value - clusters[-1][-1] <= tol:
            clusters[-1].append(value)
        else:
            clusters.append([value])
    return [
        {"center": float(np.median(group)), "values": group, "count": len(group)}
        for group in clusters
    ]


def _reconstruct_grid(boxes: list[dict[str, float]]) -> dict[str, Any] | None:
    if len(boxes) < 6:
        return None
    widths = [b["w"] for b in boxes]
    heights = [b["h"] for b in boxes]
    med_w = float(np.median(widths))
    med_h = float(np.median(heights))
    if med_w <= 0 or med_h <= 0:
        return None

    row_clusters = _cluster_1d([b["cy"] for b in boxes], med_h * 0.45)
    row_clusters = [c for c in row_clusters if c["count"] >= 2]
    if len(row_clusters) < 2:
        return None

    # Use boxes belonging to valid rows for column estimation.
    valid_boxes = []
    for box in boxes:
        if any(abs(box["cy"] - c["center"]) <= med_h * 0.45 for c in row_clusters):
            valid_boxes.append(box)
    col_clusters = _cluster_1d([b["cx"] for b in valid_boxes], med_w * 0.45)
    col_clusters = [c for c in col_clusters if c["count"] >= 2]
    if len(col_clusters) < 2:
        return None

    row_centers = sorted(c["center"] for c in row_clusters)
    col_centers = sorted(c["center"] for c in col_clusters)
    cell_w = float(np.median([b["w"] for b in valid_boxes]))
    cell_h = float(np.median([b["h"] for b in valid_boxes]))
    aspect = cell_w / cell_h if cell_h else 0.0
    if aspect < 0.52 or aspect > 0.92:
        return None

    dx = [col_centers[i + 1] - col_centers[i] for i in range(len(col_centers) - 1)]
    dy = [row_centers[i + 1] - row_centers[i] for i in range(len(row_centers) - 1)]
    if not dx or not dy or min(dx) <= 0 or min(dy) <= 0:
        return None
    step_x = float(np.median(dx))
    step_y = float(np.median(dy))

    def rel_mad(values: list[float], center: float) -> float:
        if not values or center <= 0:
            return 0.0
        return float(np.median([abs(v - center) for v in values]) / center)

    if rel_mad(dx, step_x) > 0.12 or rel_mad(dy, step_y) > 0.12:
        return None

    rows, cols = len(row_centers), len(col_centers)
    if rows * cols > 80 or rows * cols < 6:
        return None

    # Map every detected box to its nearest grid cell.
    grid_boxes: dict[tuple[int, int], dict[str, float]] = {}
    for b in boxes:
        r = int(np.argmin([abs(b["cy"] - cy) for cy in row_centers]))
        c = int(np.argmin([abs(b["cx"] - cx) for cx in col_centers]))
        if (
            abs(b["cy"] - row_centers[r]) <= cell_h * 0.35
            and abs(b["cx"] - col_centers[c]) <= cell_w * 0.35
        ):
            grid_boxes[(r, c)] = b

    return {
        "rows": rows,
        "cols": cols,
        "row_centers": row_centers,
        "col_centers": col_centers,
        "cell_w": cell_w,
        "cell_h": cell_h,
        "step_x": step_x,
        "step_y": step_y,
        "grid_boxes": grid_boxes,
        "box_count": len(boxes),
    }


# ---------------------------------------------------------------------------
# Local analysis
# ---------------------------------------------------------------------------


def _empty_failure(code: str, message: str, **extra: Any) -> dict[str, Any]:
    result = {
        "ok": False,
        "error_code": code,
        "message": message,
        "unresolved": [],
        "warnings": [],
    }
    result.update(extra)
    return result


def _card_faction(item: dict[str, Any]) -> str:
    """Resolve a card tile's faction, falling back to the runtime card table."""
    faction = str(item.get("faction") or "")
    if faction:
        return faction
    row = (getattr(deck_code, "CARDS", {}) or {}).get(
        str(item.get("import_id") or "")
    )
    if row and len(row) > 3:
        return str(row[3] or "")
    return ""


def _infer_main_from_counts(cards: list[dict[str, Any]]) -> tuple[str | None, dict[str, int]]:
    counts: collections.Counter[str] = collections.Counter()
    for item in cards:
        faction = _card_faction(item)
        if _is_neutral(faction):
            continue
        if faction in FACTION_CODE and faction != "Neutral":
            counts[faction] += 1
    if not counts:
        return None, {}
    ranked = counts.most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None, dict(counts)
    return ranked[0][0], dict(counts)


def _infer_main_from_deck(
    cards: list[dict[str, Any]], warnings: list[str]
) -> str | None:
    """Infer main faction without an explicit HQ.

    In legal KARDS decks Elite cards can only belong to the main faction, so
    Elite card factions are checked first (as in external deck sheets where
    the HQ is represented by Elite cards).  If there is no Elite information,
    fall back to the faction with the largest card count.
    """
    cards_table = getattr(deck_code, "CARDS", {}) or {}
    elite_counts: collections.Counter[str] = collections.Counter()
    for item in cards:
        row = cards_table.get(str(item.get("import_id") or ""))
        if not row or len(row) < 6:
            continue
        faction = str(row[3] or "")
        rarity = str(row[5] or "")
        if rarity.lower() != "elite":
            continue
        if _is_neutral(faction) or faction not in FACTION_CODE or faction == "Neutral":
            continue
        elite_counts[faction] += 1
    if elite_counts:
        ranked = elite_counts.most_common()
        if len(ranked) == 1:
            main = ranked[0][0]
            warnings.append(
                f"未检测到明确 HQ，按精英卡所属阵营推断主国为{FACTION_CN.get(main, main)}"
            )
            return main
        # In legal decks Elite cards only come from the main faction, so
        # Elites from several factions mean at least one tile is suspect.
        warnings.append(
            "检测到的精英卡分属多个阵营（"
            + "、".join(f"{FACTION_CN.get(f, f)}{n}张" for f, n in ranked)
            + "），改按卡牌数量多数推断主国"
        )
    majority, _counts = _infer_main_from_counts(cards)
    if majority:
        warnings.append(
            f"未检测到明确 HQ，主国按卡牌阵营多数推断为{FACTION_CN.get(majority, majority)}"
        )
    return majority


def _infer_ally(cards: list[dict[str, Any]], main: str) -> tuple[str | None, list[str]]:
    counts: collections.Counter[str] = collections.Counter()
    for item in cards:
        faction = _card_faction(item)
        if _is_neutral(faction) or faction == main:
            continue
        if faction in FACTION_CODE and faction != "Neutral":
            counts[faction] += 1
    if not counts:
        return None, []
    ranked = counts.most_common()
    warnings = []
    if len(ranked) > 1:
        warnings.append(
            "检测到多个非主国阵营（"
            + "、".join(
                f"{FACTION_CN.get(f, f)}{n}张" for f, n in ranked
            )
            + f"），已按张数最多的 {FACTION_CN.get(ranked[0][0], ranked[0][0])} 作为盟国"
        )
    return ranked[0][0], warnings


def _finalize_local(
    tiles: list[dict[str, Any]],
    layout: dict[str, Any],
    hq_info: dict[str, Any] | None,
    warnings: list[str] | None = None,
    provider: str = "",
) -> dict[str, Any]:
    """Turn tile matching results into a deck code, or a clear failure."""
    warnings = list(warnings or [])
    cards = getattr(deck_code, "CARDS", {}) or {}
    alt_ids = _alt_import_ids()

    resolved: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []
    hq = dict(hq_info or {})
    for tile in tiles:
        if tile.get("kind") in {"empty", "ignored", "hq"}:
            continue
        if tile.get("import_id"):
            resolved.append(tile)
        else:
            unresolved.append(tile)

    # A real HQ card may not be in the local cache (no HQ_* image in
    # deck_card_cache right now).  If all 39 ordinary cards matched and there
    # is exactly one extra unrecognized tile, treat that tile as the HQ card.
    if (
        len(unresolved) == 1
        and len(resolved) == FAST_CARD_SLOTS
        and not hq.get("faction")
        and hq.get("source") not in {"placeholder_color", "hq_card"}
    ):
        warnings.append("HQ 卡面未能在本地模板中确认，已按 39 张普通卡识别主国；如主国不符请核对 HQ 格")
        unresolved = []
        hq = {"source": "unknown_hq_card", "faction": ""}

    if unresolved:
        public_unresolved = [
            {
                "slot": int(t.get("slot", 0)) + 1,
                "row": int(t.get("row", 0)) + 1,
                "col": int(t.get("col", 0)) + 1,
                "box": t.get("box"),
                "reason": t.get("reason") or "本地模板匹配置信度不足",
            }
            for t in unresolved
        ]
        return _empty_failure(
            "UNRESOLVED_TILES",
            f"有 {len(unresolved)} 个卡格无法确定（已尝试本地卡图匹配）",
            unresolved=public_unresolved,
            warnings=warnings,
            layout=layout,
            _tiles=tiles,
            _layout=layout,
            _hq=hq,
            _vision_plan="tiles",
        )

    if len(resolved) != FAST_CARD_SLOTS:
        return _empty_failure(
            "INCOMPLETE_DECK",
            f"只识别出 {len(resolved)}/{FAST_CARD_SLOTS} 张卡牌，无法生成完整标准卡组码；请确认图片包含完整 39 张牌",
            unresolved=[],
            warnings=warnings,
            layout=layout,
            _layout=layout,
            _tiles=tiles,
            _hq=hq,
        )

    # Populate faction information from the runtime card table.
    ambiguous_notes = []
    for tile in resolved:
        row = cards.get(tile.get("import_id"))
        tile["faction"] = str(row[3]) if row and len(row) > 3 else ""
        tile["display_name"] = str(row[1]) if row and len(row) > 1 else str(tile.get("import_id"))
        if tile.get("ambiguous"):
            note = (
                f"第{tile.get('row', 0) + 1}行第{tile.get('col', 0) + 1}列"
                f" {tile.get('display_name')}（{tile.get('import_id')}）"
                f" 与 {tile.get('second_import_id')} 卡面高度相似"
                f"（{float(tile.get('score') or 0):.3f} vs {float(tile.get('second_score') or 0):.3f}），"
                "已按最高分选择，请核对"
            )
            if note not in ambiguous_notes:
                ambiguous_notes.append(note)
    warnings.extend(ambiguous_notes[:5])

    main = str(hq.get("faction") or "")
    if not main or main not in FACTION_CODE or main == "Neutral":
        inferred = _infer_main_from_deck(resolved, warnings)
        if not inferred:
            return _empty_failure(
                "INVALID_DECK",
                "未检测到可确认的 HQ，且精英卡/卡牌阵营数量无法确定主国；请提供更清晰的卡组图",
                unresolved=[],
                warnings=warnings,
                layout=layout,
                _vision_plan="full",
            )
        main = inferred
        if hq.get("source") == "unknown_hq_card":
            # Keep the "HQ card was present but unrecognized" marker so the
            # reply can still tell the user the HQ face itself was not verified.
            hq = {**hq, "faction": main, "main_source": "inferred"}
        else:
            hq = {"source": "inferred", "faction": main}

    # Cross-check HQ vs majority when both exist.
    majority, _counts = _infer_main_from_counts(resolved)
    if majority and majority != main and hq.get("source") in {"placeholder_color", "hq_card", "vision"}:
        warnings.append(
            f"HQ 显示主国为{FACTION_CN.get(main, main)}，但卡牌多数属于"
            f"{FACTION_CN.get(majority, majority)}，请核对 HQ 或卡牌识别结果"
        )

    ally, ally_warnings = _infer_ally(resolved, main)
    warnings.extend(ally_warnings)

    if not ally or ally == main:
        ally = None
    if ally and ally not in FACTION_CODE:
        ally = None

    counts: collections.Counter[str] = collections.Counter()
    for tile in resolved:
        counts[str(tile["import_id"])] += 1

    try:
        code = manual_deck._synthesize_code(dict(counts), main, ally)
    except Exception as exc:
        return _empty_failure(
            "INVALID_DECK",
            f"生成卡组码失败：{exc}",
            unresolved=[],
            warnings=warnings,
            layout=layout,
            _layout=layout,
            _tiles=tiles,
            _hq=hq,
        )

    try:
        decoded = deck_code.decode_deck_code(code)
    except Exception as exc:
        return _empty_failure(
            "INVALID_DECK",
            f"生成的卡组码未通过回读校验：{exc}",
            unresolved=[],
            warnings=warnings,
            layout=layout,
            _layout=layout,
            _tiles=tiles,
            _hq=hq,
        )

    decoded_counts = collections.Counter()
    for card in decoded.cards:
        decoded_counts[str(card.import_id)] += int(card.count)
    if decoded_counts != counts:
        detail = "；".join(decoded.warnings[:3])
        msg = "生成的卡组码回读后与识别结果不一致"
        if detail:
            msg += "：" + detail
        msg += "。可能存在非主国/盟国卡牌或无效卡，请核对卡组图或改用更清晰的图片"
        return _empty_failure(
            "INVALID_DECK",
            msg,
            unresolved=[],
            warnings=warnings + list(decoded.warnings),
            layout=layout,
            _layout=layout,
            _tiles=tiles,
            _hq=hq,
        )

    warnings.extend(w for w in decoded.warnings if w not in warnings)

    scores = [
        float(t["score"]) for t in resolved
        if t.get("score") is not None and t.get("source") in {"local", "vision"}
    ]
    confidence = float(np.mean(scores)) if scores else 0.0
    details = []
    for tile in sorted(resolved, key=lambda t: int(t.get("slot", 0))):
        details.append(
            {
                "slot": int(tile.get("slot", 0)) + 1,
                "row": int(tile.get("row", 0)) + 1,
                "col": int(tile.get("col", 0)) + 1,
                "import_id": tile.get("import_id"),
                "display_name": tile.get("display_name", ""),
                "score": round(float(tile.get("score") or 0.0), 4),
                "source": tile.get("source", "local"),
                "box": tile.get("box"),
            }
        )

    return {
        "ok": True,
        "code": code,
        "main_faction": main,
        "ally_faction": ally,
        "cards": dict(counts),
        "confidence": round(confidence, 4),
        "layout": layout,
        "hq": hq,
        "tile_details": details,
        "unresolved": [],
        "warnings": list(dict.fromkeys(warnings)),
        "provider": provider,
    }


def _make_tile(
    image: Image.Image,
    templates: dict[str, Any],
    *,
    slot: int,
    row: int,
    col: int,
    box: tuple[int, int, int, int],
    apply_inset: bool = True,
) -> dict[str, Any]:
    x0, y0, x1, y1 = box
    x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
    x1, y1 = min(image.width, int(round(x1))), min(image.height, int(round(y1)))
    if apply_inset:
        inset = max(1, int(round(min(x1 - x0, y1 - y0) * 0.01)))
        cx0, cy0, cx1, cy1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
    else:
        cx0, cy0, cx1, cy1 = x0, y0, x1, y1
    if cx1 - cx0 < 8 or cy1 - cy0 < 8:
        return {
            "slot": slot, "row": row, "col": col, "kind": "unresolved",
            "box": [x0, y0, x1, y1], "reason": "裁剪区域过小",
        }

    full_tile = image.crop((x0, y0, x1, y1))
    if _tile_is_blank(full_tile):
        return {"slot": slot, "row": row, "col": col, "kind": "empty", "box": [x0, y0, x1, y1]}

    query = image.crop((cx0, cy0, cx1, cy1))
    candidates = _match_candidates(templates, query, top_k=5)
    top = candidates[0] if candidates else None
    second = candidates[1] if len(candidates) > 1 else None
    score = float(top["score"]) if top else -1.0
    margin = float(top["score"] - second["score"]) if top and second else 1.0

    ambiguous = False
    detail_decided = False
    if top and score >= TILE_HIT and margin < AMBIGUOUS_MARGIN:
        resolved = _resolve_near_duplicates(candidates)
        if resolved is not None:
            top, second, margin = resolved
            score = float(top["score"])
            detail_decided = True
        else:
            ambiguous = True

    if top and score >= TILE_HIT and margin >= TILE_MARGIN:
        hq_faction = _hq_faction_from_card_id(top.get("card_id"))
        if hq_faction:
            return {
                "slot": slot, "row": row, "col": col, "kind": "hq",
                "hq": {"source": "hq_card", "faction": hq_faction, "score": round(score, 4)},
                "box": [x0, y0, x1, y1], "score": score,
            }
        import_id = str(top["import_id"])
        return {
            "slot": slot, "row": row, "col": col, "kind": "card",
            "import_id": import_id,
            "score": score,
            "margin": margin,
            "ambiguous": ambiguous,
            "detail_decided": detail_decided,
            "second_import_id": str(second["import_id"]) if second else "",
            "second_score": float(second["score"]) if second else None,
            "source": "local",
            "box": [x0, y0, x1, y1],
        }

    # Only consider the bilikards HQ placeholder when this tile does not look
    # like any real card.  Otherwise a dark card with an ambiguous near-duplicate
    # art match could be mistaken for HQ.
    if not top or score < TILE_HIT:
        placeholder = _classify_placeholder_hq(full_tile)
        if placeholder:
            faction, dist = placeholder
            return {
                "slot": slot, "row": row, "col": col, "kind": "hq",
                "hq": {"source": "placeholder_color", "faction": faction, "color_distance": round(dist, 2)},
                "box": [x0, y0, x1, y1],
            }

    reason = "未匹配到卡牌"
    if top:
        reason = f"最佳候选 {top['import_id']} 分数 {score:.3f}，余量 {margin:.3f}，低于阈值"
    return {
        "slot": slot, "row": row, "col": col, "kind": "unresolved",
        "box": [x0, y0, x1, y1], "score": score, "candidates": candidates,
        "reason": reason,
    }


def _collect_hq_and_warnings(tiles: list[dict[str, Any]], hq_info: dict[str, Any] | None, warnings: list[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Normalize HQ tiles out of the tile list and collect alt-art warnings."""
    hq = dict(hq_info or {})
    normal_tiles: list[dict[str, Any]] = []
    for tile in tiles:
        if tile.get("kind") == "hq":
            info = tile.get("hq") or {}
            if not hq.get("faction") and info.get("faction"):
                hq = dict(info)
            elif hq.get("faction") and info.get("faction") and info.get("faction") != hq.get("faction"):
                warnings.append(
                    "图中检测到多个不同的 HQ 标记，已采用最先识别的"
                    f"{FACTION_CN.get(hq['faction'], hq['faction'])}"
                )
            continue
        normal_tiles.append(tile)
    cards_table = getattr(deck_code, "CARDS", {}) or {}
    alt_ids = _alt_import_ids()
    alt_cids = {
        str(cards_table[aid][0]).lower()
        for aid in alt_ids
        if aid in cards_table and cards_table[aid]
    }
    alt_names: list[str] = []
    for tile in normal_tiles:
        iid = str(tile.get("import_id") or "")
        if not iid:
            continue
        row = cards_table.get(iid) or []
        cid = str(row[0]).lower() if row else ""
        if iid in alt_ids or (cid and cid in alt_cids):
            name = str(row[1] if len(row) > 1 else iid)
            if name not in alt_names:
                alt_names.append(name)
    if alt_names:
        shown = "、".join(alt_names[:5]) + (" 等" if len(alt_names) > 5 else "")
        warnings.append(
            f"图中 {shown} 存在异画印版；异画与原型共用卡图/卡码，无法从卡面区分，"
            "已统一按原型卡码输出，请核对"
        )
    return hq, normal_tiles


def _analyze_fast(
    image: Image.Image, templates: dict[str, Any]
) -> dict[str, Any] | None:
    w, h = image.size
    ratio = w / float(h) if h else 0.0
    base_ratio = BASE_W / float(BASE_H)
    if abs(ratio - base_ratio) / base_ratio > 0.025:
        return None
    sx = w / float(BASE_W)
    sy = h / float(BASE_H)
    tiles: list[dict[str, Any]] = []
    hq_info: dict[str, Any] = {}
    warnings: list[str] = []
    ignored_bottom_right = False
    normal_matches = 0
    for idx in range(FAST_ROWS * FAST_COLS):
        row, col = divmod(idx, FAST_COLS)
        is_bottom_right = row == FAST_ROWS - 1 and col == FAST_COLS - 1
        x0 = (FAST_X + col * FAST_TILE_W) * sx
        y0 = (FAST_Y + row * FAST_TILE_H) * sy
        x1 = x0 + FAST_TILE_W * sx
        y1 = y0 + FAST_TILE_H * sy
        tile = _make_tile(
            image, templates, slot=idx, row=row, col=col,
            box=(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))),
            apply_inset=True,
        )
        # The 4x10 external sheet has a non-card random picture in the
        # bottom-right cell.  Ignore it only when it is not confidently a
        # real card / HQ placeholder, so a 40-card image fails safely instead
        # of silently dropping one real card.
        if is_bottom_right and tile.get("kind") not in {"card", "hq", "empty"}:
            ignored_bottom_right = True
            tiles.append({
                "slot": idx, "row": row, "col": col, "kind": "ignored",
                "box": [int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))],
                "reason": "4×10 版式右下角为随机图片格，已忽略",
            })
            continue
        if tile.get("kind") == "card":
            normal_matches += 1
        tiles.append(tile)

    if ignored_bottom_right:
        warnings.append("已按 4×10 版式忽略右下角随机图片格（不计入 39 张卡牌）")
    hq, normal_tiles = _collect_hq_and_warnings(tiles, hq_info, warnings)
    # Accept the fixed layout only if it explains the picture well.
    non_empty = [t for t in tiles if t.get("kind") not in {"empty", "ignored"}]
    unresolved = [
        t for t in non_empty
        if t.get("kind") not in {"card", "hq", "ignored"}
    ]
    if normal_matches < 36 or (not hq and len(normal_tiles) < 38):
        return None
    if len(unresolved) > 4:
        # Let the generic detector handle a picture that only resembles the
        # bilikards aspect ratio but has a different coordinate system.
        return None

    layout = {
        "source": "bilikards_fast",
        "rows": FAST_ROWS,
        "cols": FAST_COLS,
        "cell_w": round(FAST_TILE_W * sx, 2),
        "cell_h": round(FAST_TILE_H * sy, 2),
        "step_x": round(FAST_TILE_W * sx, 2),
        "step_y": round(FAST_TILE_H * sy, 2),
        "box_count": len(non_empty),
        "ignored_slot": 39 if ignored_bottom_right else None,
    }
    result = _finalize_local(normal_tiles, layout, hq, warnings)
    if result.get("ok") or result.get("error_code") in {"UNRESOLVED_TILES", "INCOMPLETE_DECK"}:
        return result
    return None


def _analyze_generic(
    image: Image.Image, templates: dict[str, Any]
) -> dict[str, Any] | None:
    boxes = _detect_card_boxes(image)
    grid = _reconstruct_grid(boxes)
    if not grid:
        return None

    rows, cols = grid["rows"], grid["cols"]
    row_centers, col_centers = grid["row_centers"], grid["col_centers"]
    cell_w, cell_h = grid["cell_w"], grid["cell_h"]
    grid_boxes = grid["grid_boxes"]
    tiles: list[dict[str, Any]] = []
    # External 4x10 deck sheets put a random picture in the bottom-right cell;
    # it is not a deck card.  A bilikards-style HQ placeholder there is still
    # recognized as HQ by _make_tile and kept.
    ignore_bottom_right = rows == 4 and cols == 10
    ignored_bottom_right = False
    for r, cy in enumerate(row_centers):
        for c, cx in enumerate(col_centers):
            slot = r * cols + c
            is_bottom_right = ignore_bottom_right and r == rows - 1 and c == cols - 1
            detected = grid_boxes.get((r, c))
            if detected:
                box = (
                    detected["x"], detected["y"],
                    detected["x"] + detected["w"], detected["y"] + detected["h"],
                )
                apply_inset = True
            else:
                # A card missed by contour detection may still be recoverable
                # from the reconstructed grid.  A low-variance cell is blank.
                box = (
                    cx - cell_w / 2.0, cy - cell_h / 2.0,
                    cx + cell_w / 2.0, cy + cell_h / 2.0,
                )
                apply_inset = True
                probe = image.crop(
                    (
                        max(0, int(round(box[0]))),
                        max(0, int(round(box[1]))),
                        min(image.width, int(round(box[2]))),
                        min(image.height, int(round(box[3]))),
                    )
                )
                if probe.size[0] < 8 or probe.size[1] < 8 or _tile_is_blank(probe):
                    if is_bottom_right:
                        ignored_bottom_right = True
                    continue
            tile = _make_tile(
                image, templates, slot=slot, row=r, col=c,
                box=box, apply_inset=apply_inset,
            )
            if is_bottom_right and tile.get("kind") not in {"card", "hq", "empty"}:
                ignored_bottom_right = True
                tiles.append({
                    "slot": slot, "row": r, "col": c, "kind": "ignored",
                    "box": [int(round(v)) for v in box],
                    "reason": "4×10 版式右下角为随机图片格，已忽略",
                })
                continue
            if tile.get("kind") == "empty":
                if is_bottom_right:
                    ignored_bottom_right = True
                continue
            tiles.append(tile)

    hq_info: dict[str, Any] = {}
    warnings: list[str] = []
    if ignored_bottom_right:
        warnings.append("已按 4×10 版式忽略右下角随机图片格（不计入 39 张卡牌）")
    hq, normal_tiles = _collect_hq_and_warnings(tiles, hq_info, warnings)
    layout = {
        "source": "generic",
        "rows": rows,
        "cols": cols,
        "cell_w": round(cell_w, 2),
        "cell_h": round(cell_h, 2),
        "step_x": round(grid["step_x"], 2),
        "step_y": round(grid["step_y"], 2),
        "box_count": len(boxes),
        "ignored_slot": 39 if ignored_bottom_right else None,
    }
    result = _finalize_local(normal_tiles, layout, hq, warnings)
    # The generic detector succeeded in finding a grid.  If there are too many
    # unresolved tiles, the async wrapper may still choose whole-image vision.
    return result


def analyze_image(image: Image.Image) -> dict[str, Any]:
    """Run local recognition only (no network / LLM calls)."""
    w, h = image.size
    if w < MIN_WIDTH or h < MIN_HEIGHT:
        return _empty_failure(
            "LOW_RESOLUTION",
            f"图片分辨率过低（{w}×{h}），请提供至少 {MIN_WIDTH}×{MIN_HEIGHT} 的高清卡组图",
            vision_plan="none",
            _vision_plan="none",
        )
    templates = _load_templates()
    if not templates.get("card_ids"):
        return _empty_failure(
            "NO_TEMPLATE",
            "本地卡图模板库为空，无法识别卡牌；请确认 deck_card_cache 缓存存在",
            _vision_plan="full",
        )

    try:
        fast = _analyze_fast(image, templates)
    except Exception:
        fast = None
    if fast is not None and fast.get("ok"):
        return fast
    if fast is not None and fast.get("error_code") == "UNRESOLVED_TILES":
        # Only keep fast-path unresolved when it had a clean 36+ explanation.
        return fast

    generic = None
    try:
        generic = _analyze_generic(image, templates)
    except Exception:
        generic = None
    if generic is not None:
        if generic.get("error_code") == "UNRESOLVED_TILES":
            unresolved = generic.get("unresolved") or []
            if len(unresolved) > VISION_MAX_TILES:
                generic = _empty_failure(
                    "UNRESOLVED_TILES",
                    f"规则网格中有 {len(unresolved)} 个卡格无法确定，已超过逐格视觉兜底上限，请转整图识别",
                    unresolved=unresolved,
                    warnings=generic.get("warnings") or [],
                    layout=generic.get("layout"),
                    _vision_plan="full",
                )
            else:
                generic["_vision_plan"] = "tiles"
        elif generic.get("error_code") == "INVALID_DECK" and generic.get("_vision_plan") == "full":
            pass
        return generic

    return _empty_failure(
        "UNSUPPORTED_LAYOUT",
        "未能在图中定位到规则的卡牌网格（需要清晰的卡牌矩形边界，不能倾斜、遮挡或严重透视）",
        _vision_plan="full",
    )


# ---------------------------------------------------------------------------
# Vision fallback
# ---------------------------------------------------------------------------


def _vision_candidates(provider: str = "") -> list[str]:
    try:
        from . import web_api

        return list(web_api._vision_candidates(provider or ""))
    except Exception:
        return []


def _vision_context_available() -> bool:
    try:
        from . import web_api

        return getattr(web_api, "_context", None) is not None
    except Exception:
        return False


async def _call_vision_json(
    candidate: str, prompt: str, image: Image.Image
) -> dict[str, Any]:
    from . import web_api

    buf = io.BytesIO()
    image.convert("RGB").save(buf, "JPEG", quality=92)
    _data, data_url = web_api._normalize_image(buf.getvalue())
    response = await asyncio.wait_for(
        web_api._context.llm_generate(
            chat_provider_id=candidate,
            prompt=prompt,
            image_urls=[data_url],
        ),
        timeout=getattr(web_api, "VISION_TIMEOUT", 75),
    )
    text = (getattr(response, "completion_text", "") or "").strip()
    try:
        return web_api._extract_json_object(text)
    except Exception:
        # Some models wrap JSON in prose; try a tolerant first-object parse.
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            data = json.loads(text[start : end + 1])
            if isinstance(data, dict):
                return data
        raise ValueError("视觉模型没有返回 JSON")


def _name_index() -> dict[str, Any]:
    global _name_index_cache
    if _name_index_cache:
        return _name_index_cache
    alt_ids = _alt_import_ids()
    exact: dict[str, set[str]] = collections.defaultdict(set)
    for import_id, row in (getattr(deck_code, "CARDS", {}) or {}).items():
        if len(row) < 3:
            continue
        if str(import_id) in alt_ids:
            continue
        for raw in (row[1], row[2]):
            norm = _norm_name(raw)
            if norm:
                exact[norm].add(str(import_id))
    _name_index_cache = {"exact": dict(exact)}
    return _name_index_cache


def map_card_name(name: Any) -> str | None:
    """Map a Chinese/English card name to a unique canonical import_id."""
    query = _norm_name(name)
    if len(query) < 2:
        return None
    exact = _name_index()["exact"]
    ids = exact.get(query)
    if ids and len(ids) == 1:
        return next(iter(ids))
    if ids and len(ids) > 1:
        return None

    best_by_id: dict[str, tuple[float, str]] = {}
    matcher = difflib.SequenceMatcher(None)
    for candidate, cand_ids in exact.items():
        if len(cand_ids) != 1:
            continue
        # Quick length filter before the more expensive ratio.
        if abs(len(query) - len(candidate)) > max(3, int(len(query) * 0.5)):
            continue
        matcher.set_seq1(query)
        matcher.set_seq2(candidate)
        ratio = matcher.ratio()
        if ratio < 0.86:
            continue
        cid = next(iter(cand_ids))
        # A card may have Chinese and English names; keep only the best
        # ratio per import_id so its other-language name cannot look like a
        # competing card.
        previous = best_by_id.get(cid)
        if previous is None or ratio > previous[0]:
            best_by_id[cid] = (ratio, candidate)
    if not best_by_id:
        return None
    scored = sorted(
        ((ratio, cid) for cid, (ratio, _cand) in best_by_id.items()),
        reverse=True,
    )
    best_ratio, best_id = scored[0]
    if len(scored) > 1 and best_ratio - scored[1][0] < 0.03:
        return None
    return best_id


def _map_faction(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    lowered = text.lower()
    for faction in FACTION_CODE:
        if str(faction).lower() == lowered:
            return str(faction)
    for faction, cn in FACTION_CN.items():
        if str(cn) == text or str(cn).lower() == lowered:
            return str(faction)
    return None


def _tile_prompt() -> str:
    return (
        "这是一张从 KARDS 卡组图中裁出的单张卡牌正面。请读出卡牌名称（中文名和英文名），"
        "只输出一个 JSON 对象，不要 markdown 或解释："
        '{"name_zh":"中文名","name_en":"英文名"}。'
        "无法看清时输出 {\"name_zh\":\"\",\"name_en\":\"\"}。"
    )


def _full_prompt() -> str:
    return (
        "这是一张 KARDS 卡组图。请识别图中的主国和全部 39 张非 HQ 卡牌（按名称去重计数）。"
        "只输出一个 JSON 对象，不要 markdown 或解释："
        '{"main_faction":"USA","cards":[{"name_zh":"中文名","name_en":"英文名","count":1}]}。'
        "main_faction 只能取 Germany、Britain、Japan、Soviet、USA、France、Italy、Poland、Finland、Anzac；"
        "cards 不要包含 HQ 卡，count 为该卡在图中出现的次数。"
        "看不清或不是卡组图时输出 {\"error\":\"unreadable\"}。"
    )


def _pick_vision_name(fields: dict[str, Any]) -> str:
    for key in ("name_zh", "name_en", "name"):
        value = str(fields.get(key) or "").strip()
        if value:
            return value
    return ""


def _crop_for_vision(image: Image.Image, box: list[float] | tuple[float, ...]) -> Image.Image:
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(image.width, x1), min(image.height, y1)
    crop = image.crop((x0, y0, x1, y1)).convert("RGB")
    # Upscale tiny crops so all vision models have enough pixels to read text.
    if crop.width < 240 or crop.height < 240:
        ratio = max(240.0 / max(1, crop.width), 240.0 / max(1, crop.height))
        ratio = min(ratio, 4.0)
        crop = crop.resize(
            (max(1, int(round(crop.width * ratio))), max(1, int(round(crop.height * ratio)))),
            Image.LANCZOS,
        )
    return crop


async def _vision_fill_tiles(
    image: Image.Image,
    local: dict[str, Any],
    provider: str,
) -> tuple[list[dict[str, Any]] | None, str, str, list[str]]:
    """Try to resolve only the unresolved tiles with a vision model."""
    tiles = [dict(t) for t in (local.get("_tiles") or [])]
    layout = local.get("_layout") or local.get("layout") or {}
    hq = dict(local.get("_hq") or {})
    warnings = list(local.get("warnings") or [])
    unresolved_slots = [
        int(item["slot"]) - 1 for item in (local.get("unresolved") or [])
        if isinstance(item, dict) and "slot" in item
    ]
    if not unresolved_slots:
        return None, "", "没有待补齐的卡格", warnings

    tile_by_slot = {int(t.get("slot", -1)): t for t in tiles}
    for slot in unresolved_slots:
        tile = tile_by_slot.get(slot)
        if tile is None:
            return None, "", f"找不到第 {slot + 1} 个卡格的定位信息", warnings
        box = tile.get("box") or [0, 0, image.width, image.height]
        crop = _crop_for_vision(image, box)
        fields: dict[str, Any] = {}
        chosen = ""
        last_error = ""
        for candidate in _vision_candidates(provider):
            try:
                fields = await _call_vision_json(candidate, _tile_prompt(), crop)
                if str(fields.get("error") or "").strip():
                    raise ValueError("视觉模型表示无法识别该卡格")
                name = _pick_vision_name(fields)
                if not name:
                    raise ValueError("视觉模型没有返回卡牌名称")
                chosen = candidate
                break
            except asyncio.TimeoutError:
                last_error = f"{candidate} 识别超时"
            except Exception as exc:
                last_error = f"{candidate}：{exc}"
        if not chosen:
            error_message = (
                f"第 {tile.get('row', 0) + 1} 行第 {tile.get('col', 0) + 1} 列卡格视觉识别失败"
                + (f"（{last_error}）" if last_error else "")
            )
            return None, "", error_message, warnings
        name = _pick_vision_name(fields)
        import_id = map_card_name(name)
        if not import_id:
            name_en = str(fields.get("name_en") or "").strip()
            if name_en and name_en != name:
                import_id = map_card_name(name_en)
        if not import_id:
            return None, "", f"视觉模型返回的卡名“{name}”无法唯一对应本地卡表，拒绝猜测", warnings
        templates = _load_templates()
        verify = _score_for_iid(templates, image.crop(tuple(int(round(v)) for v in box)), import_id)
        if verify is not None and verify < VISION_VERIFY_MIN:
            return None, "", (
                f"第 {tile.get('row', 0) + 1} 行第 {tile.get('col', 0) + 1} 列卡格视觉结果"
                f"与本地卡图复核分数过低（{verify:.3f}），拒绝采用"
            ), warnings
        tile["kind"] = "card"
        tile["import_id"] = import_id
        tile["source"] = "vision"
        tile["score"] = float(verify) if verify is not None else 0.0
        tile.pop("reason", None)
        tile.pop("candidates", None)
        if not warnings or "视觉模型补齐" not in " ".join(warnings):
            warnings.append(f"部分卡格由视觉模型 {chosen} 兜底识别，请核对卡组码")
    return tiles, chosen, "", warnings


async def _vision_full_image(
    image: Image.Image, provider: str
) -> tuple[dict[str, Any] | None, str, str]:
    """Read the whole image with vision when no regular card grid is found."""
    last_error = ""
    for candidate in _vision_candidates(provider):
        try:
            fields = await _call_vision_json(candidate, _full_prompt(), image)
        except asyncio.TimeoutError:
            last_error = f"{candidate} 识别超时"
            continue
        except Exception as exc:
            last_error = f"{candidate}：{exc}"
            continue
        if str(fields.get("error") or "").strip():
            last_error = f"{candidate}：模型判断图片不可读或不是卡组图"
            continue
        raw_cards = fields.get("cards")
        if not isinstance(raw_cards, list):
            last_error = f"{candidate}：返回结果缺少 cards 列表"
            continue
        counts: collections.Counter[str] = collections.Counter()
        failed_name = ""
        for item in raw_cards:
            if not isinstance(item, dict):
                continue
            count = item.get("count", 1)
            try:
                count = int(count)
            except (TypeError, ValueError):
                count = 1
            if count <= 0:
                continue
            name = str(item.get("name_zh") or item.get("name_en") or item.get("name") or "").strip()
            import_id = map_card_name(name)
            if not import_id:
                name_en = str(item.get("name_en") or "").strip()
                if name_en and name_en != name:
                    import_id = map_card_name(name_en)
            if not import_id:
                failed_name = name or "(空卡名)"
                break
            counts[import_id] += count
        if failed_name:
            last_error = f"{candidate}：卡名“{failed_name}”无法唯一对应本地卡表"
            continue
        total = sum(counts.values())
        if total != FAST_CARD_SLOTS:
            last_error = f"{candidate}：识别到 {total} 张非 HQ 卡，标准卡组应为 {FAST_CARD_SLOTS} 张"
            continue
        main = _map_faction(fields.get("main_faction"))
        return {
            "counts": dict(counts),
            "main_faction": main,
            "provider": candidate,
            "warnings": ["整图由视觉模型识别，请核对卡组码"],
        }, candidate, ""
    return None, "", last_error or "视觉模型没有返回可用的卡组结果"


def _build_vision_result(vision: dict[str, Any], provider: str) -> dict[str, Any]:
    counts = collections.Counter(vision.get("counts") or {})
    main = vision.get("main_faction") or ""
    cards_table = getattr(deck_code, "CARDS", {}) or {}
    # Faction totals for inferring an omitted main faction.
    faction_counter: collections.Counter[str] = collections.Counter()
    for import_id, count in counts.items():
        row = cards_table.get(import_id)
        if row and len(row) > 3:
            faction = str(row[3])
            if not _is_neutral(faction) and faction in FACTION_CODE:
                faction_counter[faction] += int(count)
    warnings = list(vision.get("warnings") or [])
    if not main or main not in FACTION_CODE or main == "Neutral":
        # Reuse the same Elite-first then faction-count inference as the local
        # path so vision fallback also understands 4x10 sheets without an HQ
        # placeholder.
        pseudo_cards: list[dict[str, Any]] = []
        for import_id, count in counts.items():
            pseudo_cards.extend(
                {"import_id": import_id} for _ in range(max(0, int(count)))
            )
        inferred = _infer_main_from_deck(pseudo_cards, warnings)
        if not inferred:
            return _empty_failure(
                "VISION_FAILED",
                "视觉模型未给出可确认的主国，且按精英卡/卡牌阵营数量无法唯一推导主国",
                warnings=warnings,
            )
        main = inferred
    ally_ranked = [
        (f, n) for f, n in faction_counter.most_common()
        if f != main and not _is_neutral(f)
    ]
    ally = ally_ranked[0][0] if ally_ranked else None
    if len(ally_ranked) > 1:
        warnings.append(
            "视觉结果包含多个非主国阵营，已按张数最多的作为盟国，请核对"
        )
    try:
        code = manual_deck._synthesize_code(dict(counts), main, ally)
        decoded = deck_code.decode_deck_code(code)
    except Exception as exc:
        return _empty_failure(
            "INVALID_DECK",
            f"视觉识别结果无法生成合法卡组码：{exc}",
            warnings=warnings,
        )
    decoded_counts = collections.Counter()
    for card in decoded.cards:
        decoded_counts[str(card.import_id)] += int(card.count)
    if decoded_counts != counts:
        detail = "；".join(decoded.warnings[:3])
        return _empty_failure(
            "INVALID_DECK",
            "视觉识别结果对应的卡组不符合主国/盟国规则，未能生成有效卡组码"
            + (f"（{detail}）" if detail else ""),
            warnings=warnings + list(decoded.warnings),
        )
    warnings.extend(w for w in decoded.warnings if w not in warnings)
    layout = {
        "source": "vision_full",
        "rows": 0, "cols": 0,
        "cell_w": 0, "cell_h": 0,
        "step_x": 0, "step_y": 0,
        "box_count": 0,
    }
    details = []
    for import_id, count in counts.items():
        row = cards_table.get(import_id) or []
        details.append(
            {
                "slot": 0, "row": 0, "col": 0,
                "import_id": import_id,
                "display_name": row[1] if len(row) > 1 else "",
                "score": 0.0,
                "source": "vision",
                "count": int(count),
            }
        )
    return {
        "ok": True,
        "code": code,
        "main_faction": main,
        "ally_faction": ally,
        "cards": dict(counts),
        "confidence": 0.0,
        "layout": layout,
        "hq": {"source": "vision" if faction_counter else "inferred", "faction": main},
        "tile_details": details,
        "unresolved": [],
        "warnings": list(dict.fromkeys(warnings)),
        "provider": provider,
    }


def _clean_public(result: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in result.items() if not str(k).startswith("_")}


async def recognize_image(
    image: Image.Image, provider: str = "", allow_vision: bool = True
) -> dict[str, Any]:
    """Recognize a prepared RGB PIL image, using vision fallback if allowed."""
    # Template extraction / cv2 work is CPU-bound; keep the event loop free.
    local = await asyncio.to_thread(analyze_image, image)
    if local.get("ok"):
        return _clean_public(local)

    plan = str(local.get("_vision_plan") or local.get("vision_plan") or "")
    if not allow_vision or plan in {"", "none"}:
        return _clean_public(local)

    candidates = _vision_candidates(provider)
    if not candidates or not _vision_context_available():
        local = dict(local)
        local["message"] = str(local.get("message") or "识别失败") + "；当前没有可用视觉模型兜底，请提供更清晰、完整的卡组图"
        local["vision_attempted"] = False
        return _clean_public(local)

    if plan == "tiles":
        tiles, chosen, error, warnings = await _vision_fill_tiles(image, local, provider)
        if tiles is None:
            failure = _empty_failure(
                "VISION_FAILED",
                error or "视觉模型补全卡格失败",
                unresolved=local.get("unresolved") or [],
                warnings=warnings,
                layout=local.get("layout"),
            )
            failure["vision_attempted"] = True
            return failure
        # Merge freshly filled tiles with the remaining local context.
        layout = local.get("_layout") or local.get("layout") or {}
        hq = local.get("_hq") or {}
        retry = _finalize_local(tiles, layout, hq, warnings, provider=chosen)
        if retry.get("ok"):
            retry["vision_attempted"] = True
            retry["provider"] = chosen
            return _clean_public(retry)
        retry = _clean_public(retry)
        retry["vision_attempted"] = True
        return retry

    # plan == "full"
    vision, chosen, error = await _vision_full_image(image, provider)
    if not vision:
        failure = _empty_failure(
            "VISION_FAILED",
            error or "整图视觉识别失败",
            warnings=local.get("warnings") or [],
            layout=local.get("layout"),
        )
        failure["vision_attempted"] = True
        return failure
    result = _build_vision_result(vision, chosen)
    result["vision_attempted"] = True
    return _clean_public(result)


async def recognize_deck_image(
    source: Any, provider: str = "", allow_vision: bool = True
) -> dict[str, Any]:
    """Load ``source`` (path/bytes/PIL image) and recognize it."""
    try:
        image = load_image(source)
    except Exception as exc:
        return _empty_failure("INVALID_IMAGE", f"图片无法读取：{exc}")
    return await recognize_image(image, provider=provider, allow_vision=allow_vision)


# ---------------------------------------------------------------------------
# User-facing formatting
# ---------------------------------------------------------------------------


def format_result(result: dict[str, Any]) -> str:
    """Format a recognition result as plain Chinese text for chat/LLM."""
    if not result.get("ok"):
        lines = [f"卡组识别失败：{result.get('message') or '无法识别这张卡组图'}"]
        unresolved = result.get("unresolved") or []
        if unresolved:
            shown = []
            for item in unresolved[:6]:
                shown.append(f"第{item.get('row', '?')}行第{item.get('col', '?')}列")
            if len(unresolved) > 6:
                shown.append(f"等共 {len(unresolved)} 格")
            lines.append("无法确定的卡格：" + "、".join(shown))
        if result.get("vision_attempted") is False:
            lines.append("提示：本次未进行视觉模型兜底。")
        lines.append("请提供清晰、完整、正面排列的卡组图（建议宽 ≥ 1000px），卡牌不要倾斜、遮挡或被截断。")
        warnings = result.get("warnings") or []
        if warnings:
            lines.append("提示：" + "；".join(dict.fromkeys(str(w) for w in warnings)))
        return "\n".join(lines)

    main_cn = FACTION_CN.get(result.get("main_faction"), result.get("main_faction") or "未知")
    ally = result.get("ally_faction")
    ally_cn = FACTION_CN.get(ally, ally) if ally else "无"
    cards = result.get("cards") or {}
    total = sum(int(v) for v in cards.values())
    details = result.get("tile_details") or []
    local_count = sum(1 for d in details if d.get("source") == "local")
    vision_count = sum(1 for d in details if d.get("source") == "vision")
    confidence = float(result.get("confidence") or 0.0)
    source_note = "本地识别"
    if vision_count:
        source_note = f"本地 {local_count} 张 + 视觉兜底 {vision_count} 张"
    layout = result.get("layout") or {}
    layout_note = ""
    if layout.get("rows") and layout.get("cols"):
        layout_note = f"，网格 {layout['cols']}列×{layout['rows']}行"

    lines = [
        f"卡组识别完成（{total}/39 张，平均相似度 {confidence:.1%}{layout_note}；{source_note}）",
        "",
        f"主国：{main_cn}　盟国：{ally_cn}",
        f"卡表：{total} 张（含 HQ 共 {total + 1} 张）",
        "",
        "卡组码：",
        str(result.get("code") or ""),
    ]
    warnings = list(dict.fromkeys(str(w) for w in (result.get("warnings") or [])))
    if warnings:
        lines.append("")
        lines.append("提示：")
        for warning in warnings:
            lines.append("· " + warning)
    return "\n".join(lines)
