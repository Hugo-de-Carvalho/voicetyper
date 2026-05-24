import os
import sys
import subprocess

def run_build():
    """
    Programmatically builds the single standalone Windows executable (.exe)
    for VoiceTyper using PyInstaller.
    """
    print("VoiceTyper: Starting build process...")
    
    # Verify PyInstaller is installed in the virtual environment
    # If not, attempt to install it dynamically in this process
    try:
        import PyInstaller
        print("PyInstaller is already installed.")
    except ImportError:
        print("PyInstaller not found. Installing now...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        import PyInstaller
        
    import PyInstaller.__main__
    
    # Hidden imports that might get missed during standard static parsing of faster-whisper and sounddevice
    hidden_imports = [
        "sounddevice",
        "pystray",
        "pyperclip",
        "pyautogui",
        "keyboard",
        "faster_whisper",
        "PIL",
        "PIL.Image",
        "PIL.ImageDraw",
        "requests",
        "tqdm",
        "huggingface_hub",
        "ctranslate2",
        "onnxruntime"
    ]
    
    args = [
        "main.py",
        "--onefile",
        "--noconsole",
        "--name=VoiceTyper",
        "--clean",
    ]
    
    for imp in hidden_imports:
        args.append(f"--hidden-import={imp}")
        
    print(f"Executing: pyinstaller {' '.join(args)}")
    
    try:
        PyInstaller.__main__.run(args)
        print("\n=========================================")
        print("Build Succeeded!")
        print(f"VoiceTyper.exe is located inside the '{os.path.abspath('dist')}' folder.")
        print("=========================================")
    except Exception as e:
        print(f"\nBuild failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_build()
