# voice_assistant/utils.py
import shutil

def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

def detect_devanagari(text: str) -> bool:
    return any('\u0900' <= ch <= '\u097F' for ch in text)

def choose_deva_lang(text: str) -> str:
    marathi_chars = set("अआइईउऊएऐओऔ")
    if any(ch in marathi_chars for ch in text):
        return "mr"
    return "hi"
