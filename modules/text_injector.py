import time
import ctypes
import pyperclip
import pyautogui

def get_active_window_class():
    """
    Returns the class name of the active (foreground) window using ctypes.
    """
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        length = 256
        buffer = ctypes.create_unicode_buffer(length)
        user32.GetClassNameW(hwnd, buffer, length)
        return buffer.value
    except Exception:
        return ""

def inject_text(text: str):
    """
    Injects text into the active cursor position.
    1. Detects if foreground window is a terminal/console (which doesn't support Ctrl+V)
    2. If it is a terminal, writes character-by-character using pyautogui
    3. Otherwise, uses the clipboard paste method with a backup and restore
    """
    if not text or not text.strip():
        return
        
    class_name = get_active_window_class()
    # List of known window classes that don't accept standard Ctrl+V (consoles)
    # ConsoleWindowClass = cmd.exe / powershell.exe
    # mintty = git bash
    # VirtualConsoleClass = some emulators
    terminal_classes = {"ConsoleWindowClass", "VirtualConsoleClass", "mintty"}
    
    is_terminal = class_name in terminal_classes
    
    if is_terminal:
        # Fallback: type character by character
        # A small interval ensures it types correctly without overloading the buffer
        pyautogui.write(text, interval=0.001)
    else:
        # Primary method: Clipboard injection (safe & fast)
        try:
            # Backup original clipboard
            original_clipboard = pyperclip.paste()
        except Exception:
            original_clipboard = None
            
        try:
            # Copy new text to clipboard
            pyperclip.copy(text)
            
            # Press Ctrl+V
            # We use a small pause to simulate natural input
            pyautogui.hotkey("ctrl", "v")
            
            # Wait for the paste command to process in the target application
            time.sleep(0.15)
        except Exception as e:
            # If paste fails, write as fallback
            pyautogui.write(text, interval=0.001)
        finally:
            # Restore original clipboard
            if original_clipboard is not None:
                try:
                    pyperclip.copy(original_clipboard)
                except Exception:
                    pass

# Simple test script
if __name__ == "__main__":
    time.sleep(3) # Give user time to focus a text editor
    inject_text("Olá! Este é um teste do injetor de texto do VoiceTyper.")
