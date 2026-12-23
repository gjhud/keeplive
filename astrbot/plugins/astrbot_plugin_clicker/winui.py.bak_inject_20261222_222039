"""Win32 GUI 底层封装。只依赖 ctypes，不装任何第三方库。

提供：坐标查询、鼠标移动/点击、键盘输入、滚动、窗口查找与激活、前台窗口。
所有函数返回 (ok, detail) 便于上层拼消息。
"""

from __future__ import annotations

import ctypes
import time
import subprocess

U = ctypes.windll.user32
K = ctypes.windll.kernel32

# user32 显式签名，避免 64 位下返回值被截断
U.GetSystemMetrics.argtypes = [ctypes.c_int]
U.GetSystemMetrics.restype = ctypes.c_int
class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


U.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
U.GetCursorPos.restype = ctypes.c_int
U.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
U.SetCursorPos.restype = ctypes.c_int
U.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
U.FindWindowW.restype = ctypes.c_void_p
U.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                           ctypes.c_wchar_p, ctypes.c_wchar_p]
U.FindWindowExW.restype = ctypes.c_void_p
U.EnumWindows.restype = ctypes.c_int
# EnumWindows 不声明 argtypes，否则 ctypes 会拒绝 WINFUNCTYPE 回调
U.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
U.GetWindowTextW.restype = ctypes.c_int
U.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
U.GetWindowTextLengthW.restype = ctypes.c_int
U.IsWindowVisible.argtypes = [ctypes.c_void_p]
U.IsWindowVisible.restype = ctypes.c_int
U.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
U.ShowWindow.restype = ctypes.c_int
U.IsIconic.argtypes = [ctypes.c_void_p]
U.IsIconic.restype = ctypes.c_int
U.SetForegroundWindow.argtypes = [ctypes.c_void_p]
U.SetForegroundWindow.restype = ctypes.c_int
U.GetForegroundWindow.argtypes = []
U.GetForegroundWindow.restype = ctypes.c_void_p
U.AttachThreadInput.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                               ctypes.c_int]
U.AttachThreadInput.restype = ctypes.c_int
U.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p,
                                       ctypes.POINTER(ctypes.c_ulong)]
U.GetWindowThreadProcessId.restype = ctypes.c_ulong
U.mouse_event.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
                         ctypes.c_uint, ctypes.c_size_t]
U.mouse_event.restype = None
U.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
U.GetClassNameW.restype = ctypes.c_int
# EnumWindows 不能声明 argtypes，否则 WINFUNCTYPE 回调会被 argtypes 拦掉
# SendInput 同样不声明，ctypes 自动推断

SW_RESTORE = 9
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
WHEEL_DELTA = 120

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
VK_MAP = {
    "a": 0x41, "b": 0x42, "c": 0x43, "d": 0x44, "e": 0x45,
    "f": 0x46, "g": 0x47, "h": 0x48, "i": 0x49, "j": 0x4A,
    "k": 0x4B, "l": 0x4C, "m": 0x4D, "n": 0x4E, "o": 0x4F,
    "p": 0x50, "q": 0x51, "r": 0x52, "s": 0x53, "t": 0x54,
    "u": 0x55, "v": 0x56, "w": 0x57, "x": 0x58, "y": 0x59,
    "z": 0x5A,
    "0": 0x30, "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34,
    "5": 0x35, "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39,
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74,
    "f6": 0x75, "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79,
    "f11": 0x7A, "f12": 0x7B,
    "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
    "space": 0x20, "backspace": 0x08, "delete": 0x2E, "del": 0x2E,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "ctrl": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B,
    "menu": 0xA4, "printscreen": 0x2C,
}


def screen_size():
    """返回 (宽, 高) 逻辑像素"""
    return U.GetSystemMetrics(0), U.GetSystemMetrics(1)


def cursor_pos():
    pt = POINT()
    if not U.GetCursorPos(ctypes.byref(pt)):
        return None
    return pt.x, pt.y


def move_to(x, y):
    return (bool(U.SetCursorPos(int(x), int(y))), (x, y))


def _mouse_event(flags, dx=0, dy=0, data=0):
    U.mouse_event(ctypes.c_uint(flags), ctypes.c_uint(dx),
                  ctypes.c_uint(dy), ctypes.c_uint(data), 0)


def click(x=None, y=None, button="left", hold=0.05):
    """button: left / right / middle。x,y 为 None 时在当前位置点击"""
    if x is not None:
        move_to(x, y)
        time.sleep(0.03)
    down = {"left": MOUSEEVENTF_LEFTDOWN,
            "right": MOUSEEVENTF_RIGHTDOWN,
            "middle": MOUSEEVENTF_MIDDLEDOWN}.get(button)
    up = {"left": MOUSEEVENTF_LEFTUP,
          "right": MOUSEEVENTF_RIGHTUP,
          "middle": MOUSEEVENTF_MIDDLEUP}.get(button)
    if not down:
        return False, "不支持的按钮: %s" % button
    _mouse_event(down)
    time.sleep(hold)
    _mouse_event(up)
    return True, "%s click at %s" % (button, (x, y))


def wheel(direction="up", amount=3):
    """滚轮。direction up/down/left/right"""
    flags = {"up": MOUSEEVENTF_WHEEL, "down": MOUSEEVENTF_WHEEL,
             "left": MOUSEEVENTF_HWHEEL, "right": MOUSEEVENTF_HWHEEL}.get(direction)
    if not flags:
        return False, "不支持的方向: %s" % direction
    delta = WHEEL_DELTA * int(amount) * (1 if direction in ("up", "right") else -1)
    _mouse_event(flags, 0, 0, delta)
    return True, "wheel %s x%d" % (direction, amount)


def press(key, down_only=False):
    """按下单个键。key 支持 a-z 0-9 与 VK_MAP 中的名字"""
    k = VK_MAP.get(str(key).lower())
    if k is None:
        return False, "不支持的键: %s" % key
    U.keybd_event(ctypes.c_byte(k), ctypes.c_byte(0), 0, 0)
    if not down_only:
        time.sleep(0.03)
        U.keybd_event(ctypes.c_byte(k), ctypes.c_byte(0), 2, 0)
    return True, "key %s" % key


def hold_key(name, ms):
    """按住某个修饰键 ms 毫秒"""
    ok, d = press(name, down_only=True)
    if not ok:
        return False, d
    time.sleep(ms / 1000.0)
    U.keybd_event(ctypes.c_byte(VK_MAP[name]), ctypes.c_byte(0), 2, 0)
    return True, "hold %s %dms" % (name, ms)


def type_text(text, interval=0.02):
    """用 SendInput 逐字输入，支持中英文（SendInput 走硬件键，比 keybd_event 稳）"""
    INPUT_KEYBOARD = 1
    KEYEVENTF_UNICODE = 0x0004

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("u", _INPUTUNION)]

    count = 0
    for ch in text:
        code = ord(ch)
        for is_up in (False, True):
            flags = KEYEVENTF_UNICODE | (2 if is_up else 0)
            inp = INPUT()
            inp.type = INPUT_KEYBOARD
            inp.u.ki.wVk = 0
            inp.u.ki.wScan = code
            inp.u.ki.dwFlags = flags
            inp.u.ki.time = 0
            inp.u.ki.dwExtraInfo = None
            U.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
            count += 1
        time.sleep(interval)
    return True, "typed %d chars" % count


def _enum_all_visible():
    """枚举所有可见窗口，返回 [(hwnd, title), ...]

    注意：EnumWindows 不能声明 argtypes，否则 ctypes 无法把 WINFUNCTYPE 回调转换进去。
    回调对象必须放在外层变量里防止被 GC。
    """
    res = []

    def _collect(hwnd, _lparam):
        if U.IsWindowVisible(hwnd):
            n = U.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            U.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.strip():
                res.append((hwnd, buf.value))
        return 1

    CB = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    proc = CB(_collect)
    U.EnumWindows(proc, 0)
    return res


def find_window(title=None, class_name=None):
    """精确或包含匹配标题。返回 [(hwnd, title)]"""
    allw = _enum_all_visible()
    out = []
    for hwnd, t in allw:
        if title and (title.lower() in t.lower()):
            out.append((hwnd, t))
        elif class_name:
            cb = ctypes.create_unicode_buffer(256)
            U.GetClassNameW(hwnd, cb, 256)
            if cb.value.lower() == class_name.lower():
                out.append((hwnd, t))
    return out


def _tid_pid(hwnd):
    """返回 (thread_id, process_id)。
    GetWindowThreadProcessId 的返回值是线程 id，第二个参数槽里写进的是进程 id。"""
    pid_slot = ctypes.c_ulong()
    tid = U.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_slot))
    return int(tid or 0), int(pid_slot.value or 0)


def _process_of(hwnd):
    """取窗口所属进程 pid"""
    return _tid_pid(hwnd)[1]


def activate(hwnd):
    """激活窗口并带到前台"""
    ftid, _ = _tid_pid(U.GetForegroundWindow())
    tid, _ = _tid_pid(hwnd)
    attached = False
    if ftid and tid and ftid != tid:
        if U.AttachThreadInput(ftid, tid, True):
            attached = True
    U.ShowWindow(hwnd, SW_RESTORE)
    U.SetForegroundWindow(hwnd)
    time.sleep(0.2)
    if attached:
        U.AttachThreadInput(ftid, tid, False)
    return True, "activated"


def foreground_hwnd():
    h = U.GetForegroundWindow()
    return int(h) if h else 0


def foreground_title():
    """当前前台窗口标题"""
    hwnd = foreground_hwnd()
    if not hwnd:
        return ""
    n = U.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    U.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def hotkey(combo):
    """组合键，如 ctrl+s、ctrl+shift+n、alt+F4"""
    parts = [p.strip().lower() for p in combo.replace("+", " ").split()]
    mods = []
    main = None
    for p in parts:
        if p in ("ctrl", "alt", "shift", "win"):
            mods.append(VK_MAP[p])
        else:
            main = p
    for m in mods:
        U.keybd_event(ctypes.c_byte(m), ctypes.c_byte(0), 0, 0)
    if main is None:
        for m in reversed(mods):
            U.keybd_event(ctypes.c_byte(m), ctypes.c_byte(0), 2, 0)
        return False, "缺少主键"
    ok, _ = press(main)
    for m in reversed(mods):
        U.keybd_event(ctypes.c_byte(m), ctypes.c_byte(0), 2, 0)
    return ok, "hotkey %s" % combo


def list_windows(limit=30):
    rows = _enum_all_visible()
    return rows[:limit]


# 系统壳窗口（桌面、任务栏、输入法等），无前台窗口时回退要跳过
_SHELL_CLASSES = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
    "Windows.UI.Core.CoreWindow", "ForegroundStaging", "SysShadow",
}
_SHELL_TITLES = {
    "Program Manager", "Windows 输入体验", "Windows Input Experience",
    "Default IME", "MSCTFIME UI",
}


def top_window():
    """没有可用前台窗口时的回退：按 z 序取最上层可见、有标题的业务窗口。

    优先非最小化窗口；没有时退回第一个可见业务窗口。返回 (hwnd, title) 或 (0, "")。
    """
    minimized = None
    for hwnd, title in _enum_all_visible():
        cb = ctypes.create_unicode_buffer(256)
        U.GetClassNameW(hwnd, cb, 256)
        if cb.value in _SHELL_CLASSES or title.strip() in _SHELL_TITLES:
            continue
        if not U.IsIconic(hwnd):
            return hwnd, title
        if minimized is None:
            minimized = (hwnd, title)
    return minimized or (0, "")


def bring_process_front(proc_name):
    """按进程名把首个顶层窗口带到前台"""
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq %s.exe" % proc_name,
             "/FO", "CSV", "/NH"], text=True, encoding="gbk", errors="replace")
    except Exception:
        out = ""
    pid = None
    for ln in out.splitlines():
        if not ln.strip():
            continue
        # tasklist CSV: "Image Name","PID","Session Name","Session#","Mem Usage"
        cols = [c.strip().strip('"') for c in ln.split(",")]
        if len(cols) >= 2 and cols[1].isdigit():
            pid = cols[1]
            break
    if not pid:
        return False, "tasklist 没解析出 PID（原始: %r）" % out[:80]

    for hwnd, _t in _enum_all_visible():
        if _process_of(hwnd) == int(pid):
            return activate(hwnd)
    return False, "进程在但没找到可见窗口"