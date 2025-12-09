# voice_assistant/tts_cache.py
from .config import CACHE_DIR
from .utils import detect_devanagari
import hashlib
from pathlib import Path

def hash_text_lang(text: str, lang: str) -> str:
    return hashlib.sha256((lang + "|" + text).encode("utf-8")).hexdigest()

def cache_paths_for(text: str, lang: str):
    key = hash_text_lang(text, lang)
    p_raw = Path(CACHE_DIR) / f"{key}_raw.mp3"
    p_proc = Path(CACHE_DIR) / f"{key}_processed.mp3"
    return str(p_raw), str(p_proc)
