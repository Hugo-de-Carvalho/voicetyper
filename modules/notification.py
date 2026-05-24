import ctypes
import os
import sys
import time
import threading
from ctypes import wintypes

# Windows API constants
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010

NIIF_NONE = 0x00000000
NIIF_INFO = 0x00000001
NIIF_WARNING = 0x00000002
NIIF_ERROR = 0x00000003

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040

class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HANDLE),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeout", wintypes.UINT),  # Union structure, uTimeout is fine
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", wintypes.BYTE * 16),
        ("hBalloonIcon", wintypes.HANDLE),
    ]

# Keep a reference to the active tray handler so it doesn't get garbage collected
_visible_toast = None

def show_toast(title, message, icon_path=None, duration=4, is_error=False):
    """
    Displays a native Windows toast/balloon notification using ctypes.
    Runs asynchronously so it doesn't block the caller.
    """
    def _show():
        global _visible_toast
        
        # Load DLLs
        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        
        # Register a simple dummy window class to receive messages
        # (Needed to attach the notification to a valid handle)
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        
        class WNDCLASSW(ctypes.Structure):
            _fields_ = [
                ("style", wintypes.UINT),
                ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HINSTANCE),
                ("hIcon", wintypes.HANDLE),
                ("hCursor", wintypes.HANDLE),
                ("hbrBackground", wintypes.HANDLE),
                ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR),
            ]
            
        def wnd_proc(hwnd, msg, wparam, lparam):
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
            
        wc = WNDCLASSW()
        wc.lpfnWndProc = WNDPROC(wnd_proc)
        wc.lpszClassName = "VoiceTyperNotificationClass"
        wc.hInstance = user32.GetModuleHandleW(None)
        
        # Unregister class if it exists (ignore errors)
        user32.UnregisterClassW(wc.lpszClassName, wc.hInstance)
        
        class_atom = user32.RegisterClassW(ctypes.byref(wc))
        if not class_atom:
            return
            
        hwnd = user32.CreateWindowExW(
            0, wc.lpszClassName, "VoiceTyper Notification Window",
            0, 0, 0, 0, 0, 0, 0, wc.hInstance, None
        )
        
        if not hwnd:
            return
            
        # Try to load icon
        hicon = None
        if icon_path and os.path.exists(icon_path):
            try:
                hicon = user32.LoadImageW(
                    None, icon_path, IMAGE_ICON,
                    0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE
                )
            except Exception:
                pass
                
        if not hicon:
            # Fallback to standard application icon
            hicon = user32.LoadIconW(None, wintypes.LPCWSTR(32512)) # IDI_APPLICATION
            
        # Initialize NOTIFYICONDATAW structure
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = NIF_ICON | NIF_INFO | NIF_TIP
        nid.hIcon = hicon
        nid.szTip = "VoiceTyper"
        nid.szInfo = message
        nid.szInfoTitle = title
        nid.dwInfoFlags = NIIF_ERROR if is_error else NIIF_INFO
        nid.uTimeout = int(duration * 1000)
        
        # Send NIM_ADD to display the icon and the balloon
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))
        
        # Sleep for duration then clean up
        time.sleep(duration)
        
        # Clean up
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
        user32.DestroyWindow(hwnd)
        user32.UnregisterClassW(wc.lpszClassName, wc.hInstance)
        
    threading.Thread(target=_show, daemon=True).start()

# Test notification function
if __name__ == "__main__":
    show_toast("VoiceTyper", "Este é um teste de notificação nativa do Windows!", duration=3)
    time.sleep(4)
