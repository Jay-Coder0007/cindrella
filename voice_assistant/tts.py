# voice_assistant/tts.py
import os
import tempfile
import shutil
import threading
from gtts import gTTS
from playsound import playsound
from . import utils
from .tts_cache import cache_paths_for
from . import tts_processing
import time

# language processing presets (female-friendly tuning, slightly different per language)
LANG_PRESETS = {
    "en": {"pitch": 1.00, "bass": 2,  "noise": 0.01, "speed": 1.0,  "low": 6000, "high": 80},
    "hi": {"pitch": 0.98, "bass": 4,  "noise": 0.02, "speed": 0.99, "low": 5000, "high": 90},
    "mr": {"pitch": 0.98, "bass": 4,  "noise": 0.02, "speed": 0.99, "low": 5000, "high": 90},
}

PYDUB_OK = False
try:
    import numpy as np  # noqa: F401
    from pydub import AudioSegment  # noqa: F401
    PYDUB_OK = utils.ffmpeg_available()
except Exception:
    PYDUB_OK = False

def background_process(raw_path: str, processed_path: str, lang_code: str):
    preset = LANG_PRESETS.get(lang_code, LANG_PRESETS["hi"])
    try:
        out = tts_processing.apply_processing(
            raw_path,
            pitch=preset["pitch"],
            bass=preset["bass"],
            noise=preset["noise"],
            speed=preset["speed"],
            lowpass=preset["low"],
            highpass=preset["high"]
        )
        # move processed to cache
        shutil.move(out, processed_path)
    except Exception as e:
        print("Background processing failed:", e)
        try:
            if os.path.exists(out):
                os.remove(out)
        except:
            pass

def tts_cached_play(text: str, lang: str):
    """
    Strategy:
     - If processed cache exists -> play processed (best quality).
     - Else if raw cache exists -> play raw, start background processing.
     - Else -> generate raw with gTTS, play raw, spawn processing.
    This gives fast perceived response while improving later playback speed.
    """
    raw_p, proc_p = cache_paths_for(text, lang)
    # 1) processed exists
    if os.path.exists(proc_p):
        try:
            playsound(proc_p)
            return
        except Exception:
            pass

    # 2) raw exists -> play it and spawn processing
    if os.path.exists(raw_p):
        try:
            playsound(raw_p)
        except Exception:
            pass
        if PYDUB_OK:
            t = threading.Thread(target=background_process, args=(raw_p, proc_p, lang), daemon=True)
            t.start()
        return

    # 3) create raw (gTTS), play immediately, spawn processing
    try:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tmp_path = tmp.name
        tmp.close()
        gTTS(text=text, lang=lang).save(tmp_path)
        # copy raw to cache
        try:
            shutil.copyfile(tmp_path, raw_p)
        except Exception:
            pass
        try:
            playsound(tmp_path)
        except Exception:
            # fallback: OS open
            if os.name == "nt":
                os.system(f'start "" "{tmp_path}"')
            else:
                os.system(f'xdg-open "{tmp_path}" || open "{tmp_path}"')
        # spawn processing if possible
        if PYDUB_OK:
            t = threading.Thread(target=background_process, args=(raw_p, proc_p, lang), daemon=True)
            t.start()
        # remove tmp file
        try:
            os.remove(tmp_path)
        except:
            pass
    except Exception as e:
        print("gTTS/playback error:", e)

def speak_text(text: str):
    if not text:
        return
    # choose language
    is_deva = utils.detect_devanagari(text)
    if is_deva:
        lang = utils.choose_deva_lang(text)
    else:
        lang = "en"
    tts_cached_play(text, lang)
