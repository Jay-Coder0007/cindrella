import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# Gemini / Google API key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

# FFmpeg location: change if your installation differs.
# If ffmpeg is already in PATH you can set FFBIN = None
FFBIN = r"C:\Users\jaybh\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin"

if FFBIN:
    os.environ["PATH"] = FFBIN + os.pathsep + os.environ.get("PATH", "")
    os.environ["FFMPEG_BINARY"] = os.path.join(FFBIN, "ffmpeg.exe")
    os.environ["FFPROBE_BINARY"] = os.path.join(FFBIN, "ffprobe.exe")

# Cache dir for generated raw/processed TTSS
BASE_DIR = Path.cwd()
CACHE_DIR = BASE_DIR / "tts_cache"
CACHE_DIR.mkdir(exist_ok=True)

# TTS defaults
DEFAULT_EN_RATE = 140  # pyttsx3
