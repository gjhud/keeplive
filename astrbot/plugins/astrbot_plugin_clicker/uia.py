# -*- coding: utf-8 -*-
"""最小 UIAutomation COM 绑定，纯 ctypes，零依赖。

设计目标：把 QQ 这类 Chromium/Electron 应用当作元素树来操作，
靠 ref 编号定位，不靠屏幕坐标——和 playwright 插件的 aria_ref 是同一思路。
"""

import ctypes
from ctypes import wintypes

_ole = ctypes.windll.ole32
_uia = ctypes.windll.UIAutomationCore

GUID_IUIAutomation = ctypes.UUID('30cbe57d-d9d0-452a-ab13-7ac5ac4825ee')
GUID_IUIAutomationElement = ctypes.UUID('3ae4d881-f7fb-46d0-a8f5-2593b3b91f2d')
GUID_IInvokePattern = ctypes.UUID('15e6456d-d95b-41e3-8406-34a5b445b89c')
GUID_IValuePattern = ctypes.UUID('c7d84d78-ba0f-4631-9f44-53676250e60c')
GUID_ITogglePattern = ctypes.UUID('247886c6-6b3e-4bcd-8a86-8be492a5b7d5')
GUID_IScrollItemPattern = ctypes.UUID('13ab8bcb-09c0-4b3b-82a8-43dbba6f7182')

CLSID_CUIAutomation = ctypes.UUID('ff48dba4-60ef-4201-aa87-54103eef594e')

_IUnknown_Query = 0          # vtable[1] QueryInterface
_IUnknown_Release = 2       # vtable[3]

# IUIAutomation (接口 GUID 30cbe57d) 虚表槽位
_IUIA_GetRootElement = 4
_IUIA_GetRootElementSafeArray = 5
_IUIA_ElementFromHandle = 6
_IUIA_ElementFromPoint = 7
_IUIA_GetPropertyProgrammaticName = 20
_IUIA_GetPatternProgrammaticName = 21
_IUIA_GetPropertyValue = 22
_IUIA_GetPattern = 23

# IUIAutomationElement 虚表槽位
_ELI_CurrentName = 1
_ELI_CurrentControlType = 2
_ELI_CurrentAutomationId = 3
_ELI_CurrentClassName = 4
_ELI_CurrentHelpText = 5
_ELI_CurrentAcceleratorKey = 6
_ELI_CurrentIsEnabled = 7
_ELI_CurrentProcessId = 8
_ELI_CurrentIsKeyboardFocusable = 9
_ELI_CurrentIsContentElement = 10
_ELI_CurrentHasKeyboardFocus = 11
_ELI_CurrentNativeWindowHandle = 12
_ELI_CurrentBoundingRectangle = 13
_ELI_CurrentItemStatus = 14
_ELI_CurrentSelectionItemIsSelected = 15
_ELI_CurrentIsOffscreen = 16
_ELI_CurrentOrientation = 17
_ELI_CurrentItemType = 18
_ELI_CurrentLabeledBy = 19
_ELI_CurrentAriaRole = 20
_ELI_CurrentAriaProperties = 21
_ELI_CurrentFrameworkId = 22
_ELI_CurrentIsRequiredForForm = 23
_ELI_CurrentLocalizedControlType = 24
_ELI_CurrentAccessKey = 25
_ELI_GetRuntimeId = 26
_ELI_FindFirst = 27
_ELI_FindAll = 28
_ELI_BuildUpdatedCache = 29
_ELI_GetCachedParent = 30
_ELI_GetCachedChildren = 31
_ELI_FindFirstBuildUpdatedCache = 32
_ELI_FindAllBuildUpdatedCache = 33
_ELI_FindFirstDescendant = 34
_ELI_FindAllDescendant = 35
_ELI_GetCachedParent2 = 36
_ELI_GetCachedChildren2 = 37
_ELI_GetCachedRunTimeId = 38
_ELI_SetFocus = 39
_ELI_CurrentClickablePoint = 40
_ELI_GetCurrentPattern = 41
_ELI_GetCachedPattern = 42
_ELI_GetCachedPropertyValue = 43
_ELI_CurrentOrientation2 = 44

# AutomationControlType 枚举常用值
CT_BUTTON = 50000
CT_EDIT = 50004
CT_TEXT = 50020
CT_LIST = 50008
CT_LISTITEM = 50009
CT_PANE = 50033
CT_GROUP = 50026
CT_MENUITEM = 50011
CT_TABITEM = 50027
CT_HYPERLINK = 50002
CT_INVOKABLE = 50025

_CT_NAMES = {
    50000: 'button', 50002: 'hyperlink', 50004: 'edit', 50008: 'list',
    50009: 'listitem', 50011: 'menuitem', 50020: 'text',
    50025: 'invokable', 50026: 'group', 50027: 'tabitem',
    50033: 'pane',
}


class BSTR(ctypes.c_wchar_p):
    """带内存管理的 BSTR"""
    pass


class Rect:
    """屏幕矩形，来自 BoundingRectangle"""
    __slots__ = ('left', 'top', 'right', 'bottom')

    def __init__(self, bstr_bytes=None, raw=None):
        if raw is not None:
            # RECT: 4 x LONG
            self.left, self.top, self.right, self.bottom = raw
        else:
            self.left = self.top = self.right = self.bottom = 0

    @property
    def center(self):
        return ((self.left + self.right) // 2,
                (self.top + self.bottom) // 2)

    @property
    def w(self):
        return self.right - self.left

    @property
    def h(self):
        return self.bottom - self.top

    def __repr__(self):
        return '(%d,%d)-(%d,%d)' % (self.left, self.top, self.right, self.bottom)


class Element:
    """缓存的元素引用。所有信息在构造时一次性读出来，不长期持有 COM 指针。"""

    __slots__ = ('ref', 'name', 'ct', 'ct_name', 'aid', 'cls', 'help',
                'proc', 'rect', 'pid', 'is_enabled', 'is_offscreen',
                'parent_ref', '_com', '_uia')

    def __init__(self, com_ptr, uia, ref, parent_ref=None):
        self._com = com_ptr
        self._uia = uia
        self.ref = ref
        self.parent_ref = parent_ref
        self.name = ''
        self.aid = ''
        self.cls = ''
        self.help = ''
        self.proc = 0
        self.pid = 0
        self.rect = Rect()
        self.is_enabled = False
        self.is_offscreen = False
        self.ct = 0
        self.ct_name = 'unknown'
        self._read(com_ptr, uia)

    def _read(self, com, uia):
        """从 COM 对象一次性读所有常用属性，然后释放"""
        vtable = ctypes.cast(com, ctypes.c_void_p).value
        fn = ctypes.cast(
            ctypes.c_void_p(ctypes.cast(vtable, ctypes.c_void_p).value),
            ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).value

        def bstr(slot):
            r = ctypes.c_void_p()
            fn[slot](com, ctypes.byref(r))
            if r.value:
                return ctypes.wstring_at(r.value).decode('utf-16-le', 'replace')
            return ''

        def variant(slot):
            v = ctypes.c_long()
            r = ctypes.c_void_p()
            fn[slot](com, ctypes.byref(v))
            return v.value

        self.name = bstr(_ELI_CurrentName)
        self.aid = bstr(_ELI_CurrentAutomationId)
        self.cls = bstr(_ELI_CurrentClassName)
        self.help = bstr(_ELI_CurrentHelpText)
        self.proc = variant(_ELI_CurrentProcessId)
        self.pid = variant(_ELI_CurrentProcessId)
        self.is_enabled = bool(variant(_ELI_CurrentIsEnabled))
        self.is_offscreen = bool(variant(_ELI_CurrentIsOffscreen))
        self.ct = variant(_ELI_CurrentControlType)
        self.ct_name = _CT_NAMES.get(self.ct, 'ct%d' % self.ct)

        # BoundingRectangle 以 BSTR(矩形序列号) 返回，用 RECT 版本更直接
        # 这里用一个 BSTR 读取兜底
        try:
            r = ctypes.c_void_p()
            fn[_ELI_CurrentBoundingRectangle](com, ctypes.byref(r))
            if r.value:
                s = ctypes.wstring_at(r.value).decode('utf-16-le', 'replace')
                parts = [int(x) for x in s.replace(' ', '').split(',') if x.lstrip('-').isdigit()]
                if len(parts) >= 4:
                    self.rect = Rect(raw=parts[:4])
        except Exception:
            pass

        if self._com and self._uia:
            # 释放 COM 引用
            fn[_IUnknown_Release](com)

    def release(self):
        if self._com:
            try:
                vtable = ctypes.cast(self._com, ctypes.c_void_p).value
                fn = ctypes.cast(
                    ctypes.c_void_p(ctypes.cast(vtable, ctypes.c_void_p).value),
                    ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).value
                fn[_IUnknown_Release](self._com)
            except Exception:
                pass
            self._com = None

    def __repr__(self):
        return '<%s "%s" %s/%s %s>' % (
            self.ref, self.name[:24], self.ct_name, self.cls[:12], self.rect)


class CUIAutomation:
    """IUIAutomation 根对象"""

    def __init__(self):
        _ole.CoInitializeEx(None, 0)
        uia_ptr = ctypes.c_void_p()
        hr = _ole.CoCreateInstance(
            ctypes.byref(CLSID_CUIAutomation), None, ctypes.IUnknown,
            ctypes.byref(GUID_IUIAutomation), out=uia_ptr)
        if hr != 0 and hr != 1:
            raise RuntimeError('CoCreateInstance 失败 hr=%s' % hex(hr))
        self._com = uia_ptr.value
        # 从 COM 指针取 vtable
        vtable = ctypes.cast(self._com, ctypes.c_void_p).value
        self._vt = ctypes.cast(
            ctypes.c_void_p(ctypes.cast(vtable, ctypes.c_void_p).value),
            ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).value

    def element_from_handle(self, hwnd):
        """从窗口句柄拿根元素"""
        el = ctypes.c_void_p()
        hr = self._vt[_IUIA_ElementFromHandle](
            self._com, wintypes.HWND(hwnd), ctypes.byref(el))
        if not el.value:
            raise RuntimeError('ElementFromHandle 失败 hr=%s' % hex(hr))
        return el.value

    def element_from_point(self, x, y):
        el = ctypes.c_void_p()
        pt = ctypes.create_string_buffer(8)
        ctypes.memmove(pt, bytes([int(x) & 0xFF, (int(x) >> 8) & 0xFF,
                                 int(y) & 0xFF, (int(y) >> 8) & 0xFF]) + b'\x00\x00\x00\x00', 8)
        hr = self._vt[_IUIA_ElementFromPoint](
            self._com, pt, ctypes.byref(el))
        if not el.value:
            raise RuntimeError('ElementFromPoint 失败 hr=%s' % hex(hr))
        return el.value

    def release(self):
        if self._com:
            self._vt[_IUnknown_Release](self._com)
            self._com = None


_uia = None


def get_uia():
    global _uia
    if _uia is None:
        _uia = CUIAutomation()
    return _uia