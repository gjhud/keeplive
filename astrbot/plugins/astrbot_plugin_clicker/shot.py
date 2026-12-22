# -*- coding: utf-8 -*-
"""窗口截图：PrintWindow(PW_RENDERFULLCONTENT) + GetDIBits，存 PNG/BMP。

在 RDP 会话断开时全屏 BitBlt 拿不到像素（GetDC(0)+BitBlt 返回 Access Denied），
但按窗口 PrintWindow 仍可用：目标窗口自己把内容画进内存 DC。
要求窗口不是最小化；最小化时可临时恢复窗口，抓完再还原最小化。
"""
import ctypes
import os
import struct
import sys
import time

U = ctypes.windll.user32
G = ctypes.windll.gdi32

G.CreateCompatibleDC.restype = ctypes.c_void_p
G.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
G.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
G.CreateCompatibleBitmap.restype = ctypes.c_void_p
G.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
G.SelectObject.restype = ctypes.c_void_p
G.BitBlt.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                     ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                     ctypes.c_ulong, ctypes.c_void_p, ctypes.c_long]
G.BitBlt.restype = ctypes.c_int
G.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint,
                        ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p,
                        ctypes.c_uint]
G.GetDIBits.restype = ctypes.c_int
G.DeleteObject.argtypes = [ctypes.c_void_p]
G.DeleteObject.restype = ctypes.c_int
G.DeleteDC.argtypes = [ctypes.c_void_p]
G.DeleteDC.restype = ctypes.c_int


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long), ("biPlanes", ctypes.c_uint16),
                ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32)]


def _grab(mem_dc, bmp, w, h):
    """从内存 DC 取 BGRA 像素，返回 bytes（自上而下）"""
    info = BITMAPINFOHEADER()
    info.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    info.biWidth = w
    info.biHeight = -h        # 负数 = 自上而下
    info.biPlanes = 1
    info.biBitCount = 32
    info.biCompression = 0
    buf = ctypes.create_string_buffer(w * h * 4)
    n = G.GetDIBits(mem_dc, bmp, 0, h, buf, ctypes.byref(info), 0)
    if n == 0:
        raise RuntimeError("GetDIBits 返回 0")
    return buf.raw


U.GetDC.argtypes = [ctypes.c_void_p]
U.GetDC.restype = ctypes.c_void_p
U.GetWindowDC.argtypes = [ctypes.c_void_p]
U.GetWindowDC.restype = ctypes.c_void_p
U.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
U.ReleaseDC.restype = ctypes.c_int
G.GetStockObject.argtypes = [ctypes.c_int]
G.GetStockObject.restype = ctypes.c_void_p
U.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
U.GetWindowRect.restype = ctypes.c_int
U.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
U.GetClientRect.restype = ctypes.c_int
U.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
U.ClientToScreen.restype = ctypes.c_int
U.PrintWindow.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
U.PrintWindow.restype = ctypes.c_int
U.IsIconic.argtypes = [ctypes.c_void_p]
U.IsIconic.restype = ctypes.c_int
U.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
U.ShowWindow.restype = ctypes.c_int

SRCCOPY = 0x00CC0020
CAPTION = 0x00C00000
CLIENT = 0x00010000
WD_EXCLUDEFROZENWINDOW = 0x00000002
PW_RENDERFULLCONTENT = 2       # 让窗口自己渲染完整内容（Electron/GPU 窗口需要）
SW_RESTORE = 9
SW_MINIMIZE = 6


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def save_bmp(buf, w, h, path):
    """buf 是 BGRA 字节（32bpp，每行已按 4 字节对齐），自上而下"""
    row_pad = (4 - (w * 4) % 4) % 4
    row = w * 4 + row_pad
    size = 54 + row * h
    with open(path, "wb") as fh:
        # BITMAPFILEHEADER 14 字节
        fh.write(b"BM")
        fh.write(struct.pack("<I", size))
        fh.write(struct.pack("<HH", 0, 0))
        fh.write(struct.pack("<I", 54))
        # BITMAPINFOHEADER 40 字节（11 个字段）
        fh.write(struct.pack(
            "<IiiHHIIiiII",
            40, w, h, 1, 32, 0, row * h, 2835, 2835, 0, 0))
        for y in range(h - 1, -1, -1):
            s = y * w * 4
            fh.write(buf[s:s + w * 4])
            if row_pad:
                fh.write(b"\x00" * row_pad)


def _pil_image(raw, w, h):
    """BGRA 原始像素 -> PIL RGB Image（BGRA 的 alpha 未使用，用 BGRX 解码）"""
    from PIL import Image
    return Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", 0, 1)


def _save(raw, w, h, path):
    if path.lower().endswith(".png"):
        _pil_image(raw, w, h).save(path, "PNG")
    else:
        save_bmp(raw, w, h, path)


def _img_stats(raw, w, h):
    """返回 (非黑占比%, 颜色数)，PIL 缺失时返回 (None, None)"""
    try:
        from PIL import Image  # noqa: F401
        im = _pil_image(raw, w, h).copy()
        gray = im.convert("L")
        hist = gray.histogram()
        total = w * h
        nonblack = sum(hist[9:]) * 100.0 / total if total else 0.0
        cols = len(im.getcolors(maxcolors=1000000) or [])
        return nonblack, cols
    except Exception:
        return None, None


def default_shot_dir():
    """截图保存目录：data/plugin_data/astrbot_plugin_clicker/shots"""
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    d = os.path.join(base, "plugin_data", "astrbot_plugin_clicker", "shots")
    os.makedirs(d, exist_ok=True)
    return d


def capture_window(hwnd, path=None, flag=PW_RENDERFULLCONTENT,
                   restore_minimized=True, wait=1.2, restore_after=True):
    """抓单个窗口的真实像素并存图。

    restore_after=False 时，若窗口原本最小化，抓完保持恢复状态、不再最小化。

    返回 (ok, info)：
      - 成功：info = dict(path, width, height, nonblack_pct, colors,
                         restored_from_minimized, kept_restored, elapsed_ms, flag)
      - 失败：info = 错误文本
    """
    t0 = time.time()
    was_iconic = bool(U.IsIconic(hwnd))
    if was_iconic and not restore_minimized:
        return False, "窗口已最小化，无法抓取（未允许临时恢复）"
    if path is None:
        path = os.path.join(default_shot_dir(),
                            "shot_%s.png" % time.strftime("%Y%m%d_%H%M%S"))
    if was_iconic:
        U.ShowWindow(hwnd, SW_RESTORE)
        time.sleep(wait)
    try:
        r = RECT()
        if not U.GetWindowRect(hwnd, ctypes.byref(r)):
            return False, "GetWindowRect 失败 err=%d" % ctypes.get_last_error()
        w, h = r.right - r.left, r.bottom - r.top
        if w <= 0 or h <= 0:
            return False, "窗口尺寸异常 %dx%d" % (w, h)
        win_dc = U.GetWindowDC(hwnd)
        if not win_dc:
            return False, "GetWindowDC 失败 err=%d" % ctypes.get_last_error()
        mem_dc = G.CreateCompatibleDC(win_dc)
        bmp = G.CreateCompatibleBitmap(win_dc, w, h)
        old = G.SelectObject(mem_dc, bmp)
        try:
            ok = U.PrintWindow(hwnd, mem_dc, flag)
            if not ok:
                return False, "PrintWindow 返回 False err=%d" % ctypes.get_last_error()
            raw = _grab(mem_dc, bmp, w, h)
        finally:
            G.SelectObject(mem_dc, old)
            G.DeleteObject(bmp)
            G.DeleteDC(mem_dc)
            U.ReleaseDC(hwnd, win_dc)
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        _save(raw, w, h, path)
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, e)
    finally:
        if was_iconic and restore_after:
            U.ShowWindow(hwnd, SW_MINIMIZE)
    nonblack, cols = _img_stats(raw, w, h)
    return True, {
        "path": os.path.abspath(path),
        "width": w,
        "height": h,
        "nonblack_pct": nonblack,
        "colors": cols,
        "restored_from_minimized": was_iconic,
        "kept_restored": bool(was_iconic and not restore_after),
        "elapsed_ms": int((time.time() - t0) * 1000),
        "flag": flag,
    }


def shot_screen(path, scale=1.0):
    """全屏截图。scale 会被忽略，始终截物理像素。

    注意：RDP 会话断开时桌面不再绘制，GetDC(0)+BitBlt 会失败（返回 ok=False
    或全黑）。此时请改用 capture_window() 按窗口抓。
    """
    w, h = U.GetSystemMetrics(0), U.GetSystemMetrics(1)
    sc_dc = U.GetDC(0)
    mem_dc = G.CreateCompatibleDC(sc_dc)
    bmp = G.CreateCompatibleBitmap(sc_dc, w, h)
    G.SelectObject(mem_dc, bmp)
    ok = G.BitBlt(mem_dc, 0, 0, w, h, sc_dc, 0, 0, SRCCOPY, None, 0)
    raw = _grab(mem_dc, bmp, w, h)
    G.DeleteObject(bmp)
    G.DeleteDC(mem_dc)
    U.ReleaseDC(0, sc_dc)
    save_bmp(raw, w, h, path)
    return w, h, bool(ok)


def shot_window(hwnd, path, include_caption=True):
    """旧接口：抓窗口整窗像素存图，返回 (w, h, ok, 文件字节数)。"""
    ok, info = capture_window(hwnd, path)
    if ok:
        return info["width"], info["height"], True, os.path.getsize(info["path"])
    return 0, 0, False, 0


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "shot.bmp"
    try:
        w, h = shot_screen(out)
        print("全屏 %dx%d -> %s" % (w, h, out))
    except Exception as e:
        print("全屏失败", e)
