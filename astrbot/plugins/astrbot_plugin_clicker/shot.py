# -*- coding: utf-8 -*-
"""抓屏到 BMP，零依赖：GDI BitBlt + 手写 BMP 头。
同时可抓指定窗口的客户区。"""
import ctypes
import struct
import sys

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
    """从内存 DC 取 BGRA 像素，返回 bytes"""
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

SRCCOPY = 0x00CC0020
CAPTION = 0x00C00000
CLIENT = 0x00010000
WD_EXCLUDEFROZENWINDOW = 0x00000002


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


def shot_screen(path, scale=1.0):
    """全屏截图。scale 会被忽略，始终截物理像素。"""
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
    """抓窗口客户区（PrintWindow，可抓到非前台窗口）"""
    r = RECT()
    U.GetClientRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    if w <= 0 or h <= 0:
        return 0, 0, False, 0
    screen_dc = U.GetDC(None)
    mem_dc = G.CreateCompatibleDC(screen_dc)
    bmp = G.CreateCompatibleBitmap(screen_dc, w, h)
    old = G.SelectObject(mem_dc, bmp)
    flags = CAPTION | CLIENT | WD_EXCLUDEFROZENWINDOW if include_caption else CLIENT
    ok = U.PrintWindow(hwnd, mem_dc, flags)
    raw = _grab(mem_dc, bmp, w, h)
    G.SelectObject(mem_dc, old)
    G.DeleteObject(bmp)
    G.DeleteDC(mem_dc)
    U.ReleaseDC(None, screen_dc)
    save_bmp(raw, w, h, path)
    return w, h, bool(ok), len(raw)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "shot.bmp"
    try:
        w, h = shot_screen(out)
        print("全屏 %dx%d -> %s" % (w, h, out))
    except Exception as e:
        print("全屏失败", e)