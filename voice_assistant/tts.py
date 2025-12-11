import os
from gtts import gTTS
from playsound import playsound
from . import utils, config

# Simplified TTS: No complex post-processing, just pure gTTS for clarity and speed.


def tts_cached_play(text: str, lang: str):
    """
    Simplified for speed and clarity.
    1. Check cache (raw/gTTS output).
    2. If missing, generate with gTTS (Google's best standard female voice).
    3. Play immediately.
    """
    # We use a single cache file per text/lang hash
    filename = utils.hash_text(text) + f"_{lang}.mp3"
    file_path = config.CACHE_DIR / filename

    if file_path.exists():
        try:
            playsound(str(file_path))
            return
        except Exception as e:
            print("Cache play error:", e)

    # Generate new
    # Generate new
    try:
        # gTTS defaults to female voice
        # specific tld for better indian english accent
        tld = 'co.in' if lang == 'en' else 'com'
        
        tts = gTTS(text=text, lang=lang, tld=tld, slow=False)
        tts.save(str(file_path))
        
        playsound(str(file_path))
    except Exception as e:
        print("gTTS generation/playback error:", e)
        # Fallback to direct system call if playsound fails
        try:
            if os.name == "nt":
                os.system(f'start "" "{file_path}"')
        except:
            pass

def speak_text(text: str):
    if not text:
        return
    # choose language
    lang = utils.detect_language(text)
    tts_cached_play(text, lang)
