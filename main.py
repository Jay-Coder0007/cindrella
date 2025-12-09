# # main.py
# # Voice assistant: STT -> Gemini LLM -> Masculine TTS for EN / HI / MR
# # - English: prefers system male voice (pyttsx3) for best natural male timbre
# # - Hindi/Marathi: gTTS (hi/mr) -> pydub heavy language-tuned processing (ffmpeg required)
# # - If system male voice missing, falls back to processed gTTS for English too

# import os
# import time
# import re
# import tempfile
# import shutil
# from dotenv import load_dotenv

# # ------------------- RUNTIME FFmpeg PATCH -------------------
# # Change FFBIN if your ffmpeg folder differs.
# FFBIN = r"C:\Users\jaybh\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin"

# os.environ["PATH"] = FFBIN + os.pathsep + os.environ.get("PATH", "")
# os.environ["FFMPEG_BINARY"] = os.path.join(FFBIN, "ffmpeg.exe")
# os.environ["FFPROBE_BINARY"] = os.path.join(FFBIN, "ffprobe.exe")

# print("DEBUG ffmpeg:", shutil.which("ffmpeg"), "ffprobe:", shutil.which("ffprobe"))

# # ------------------- Load env -------------------
# load_dotenv()

# # ------------------- Core imports -------------------
# import speech_recognition as sr
# import google.generativeai as genai
# from google.api_core import exceptions as google_exceptions

# from gtts import gTTS
# from playsound import playsound

# # pydub + numpy (audio processing)
# try:
#     from pydub import AudioSegment, effects
#     import numpy as np
#     PYDUB_AVAILABLE = True
# except Exception:
#     PYDUB_AVAILABLE = False

# # pyttsx3 for offline system TTS
# try:
#     import pyttsx3
#     PYTTS3_AVAILABLE = True
# except Exception:
#     PYTTS3_AVAILABLE = False

# # ------------------- Gemini config & discovery -------------------
# GOOGLE_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
# if not GOOGLE_API_KEY:
#     raise ValueError("GEMINI_API_KEY (or GOOGLE_API_KEY) missing. Put it in .env or environment variables.")
# genai.configure(api_key=GOOGLE_API_KEY)

# AVAILABLE_MODELS = []
# current_model_index = 0

# def discover_models():
#     global AVAILABLE_MODELS
#     print("Fetching available models from Gemini API...")
#     try:
#         models = genai.list_models()
#     except Exception as e:
#         print("Failed to list models. Error:", e)
#         return
#     candidates = []
#     try:
#         for m in models:
#             model_id = None
#             if isinstance(m, dict):
#                 model_id = m.get("name") or m.get("id") or m.get("model")
#                 capabilities = m.get("supported_methods") or m.get("features") or m.get("capabilities") or m.get("metadata")
#             else:
#                 model_id = getattr(m, "name", None) or getattr(m, "id", None) or getattr(m, "model", None)
#                 capabilities = getattr(m, "supported_methods", None) or getattr(m, "features", None) or getattr(m, "capabilities", None)
#             if not model_id:
#                 model_id = str(m)
#             if isinstance(model_id, str) and model_id.startswith("models/"):
#                 model_id = model_id.split("/", 1)[1]
#             cap_str = str(capabilities).lower() if capabilities else ""
#             if "generate" in cap_str or "generatecontent" in cap_str or "text" in cap_str or any(tok in str(model_id).lower() for tok in ["flash","gemini","bison","text"]):
#                 if model_id not in candidates:
#                     candidates.append(model_id)
#     except Exception:
#         pass
#     AVAILABLE_MODELS = candidates
#     print("Discovered models (candidates):", AVAILABLE_MODELS)

# discover_models()
# if not AVAILABLE_MODELS:
#     print("Warning: No Gemini models discovered automatically. Gemini calls may be limited or fail.")

# def get_model_by_name(name):
#     try:
#         return genai.GenerativeModel(name)
#     except Exception:
#         return genai.GenerativeModel(f"models/{name}")

# # ------------------- STT -------------------
# def listen_to_user():
#     r = sr.Recognizer()
#     with sr.Microphone() as source:
#         print("\nListening... (Speak in English, Hindi, or Marathi)")
#         r.adjust_for_ambient_noise(source, duration=1)
#         try:
#             audio = r.listen(source, timeout=6, phrase_time_limit=12)
#             print("Recognizing...")
#             text = r.recognize_google(audio, language="en-IN")
#             print(f"You said: {text}")
#             return text
#         except sr.UnknownValueError:
#             print("Sorry, I did not understand that.")
#             return None
#         except sr.RequestError as e:
#             print(f"Could not request results from Google Speech Recognition service: {e}")
#             return None
#         except Exception as e:
#             print(f"STT error: {e}")
#             return None

# # ------------------- Gemini ask (robust) -------------------
# def ask_gemini(text, max_retries=2):
#     if not text:
#         return None
#     global current_model_index
#     prompt = (f"You are a helpful voice assistant. Reply in the same language "
#               f"(English, Hindi, or Marathi) that the user used. Keep the answer short and conversational.\n\nUser said: {text}")
#     if not AVAILABLE_MODELS:
#         return f"I heard: {text}"
#     total = len(AVAILABLE_MODELS)
#     start_idx = current_model_index % total
#     tried = 0
#     idx = start_idx
#     while tried < total:
#         model_name = AVAILABLE_MODELS[idx]
#         for attempt in range(max_retries):
#             try:
#                 print(f"Gemini is thinking... (using {model_name})")
#                 model = get_model_by_name(model_name)
#                 response = model.generate_content(prompt)
#                 reply = getattr(response, "text", None) or str(response)
#                 current_model_index = idx
#                 return reply
#             except google_exceptions.ResourceExhausted as e:
#                 err_str = str(e)
#                 print(f"ResourceExhausted for {model_name}: {err_str}")
#                 break
#             except google_exceptions.NotFound:
#                 print(f"Model {model_name} not found. Trying next.")
#                 break
#             except google_exceptions.InvalidArgument:
#                 print(f"InvalidArgument for {model_name}. Trying next.")
#                 break
#             except Exception as e:
#                 print(f"Error calling {model_name}: {e}")
#                 if attempt < max_retries - 1:
#                     time.sleep(1.0)
#                     continue
#                 break
#         tried += 1
#         idx = (idx + 1) % total
#         print(f"Switching to next model: {AVAILABLE_MODELS[idx]}")
#     return f"Sorry, I'm temporarily limited. I heard: {text}"

# # ------------------- AUDIO PROCESSING (language-tuned male voice) -------------------
# # Default presets (can be tuned)
# LANGUAGE_PRESETS = {
#     "en": {"pitch": 0.78, "bass": 6,  "noise": 0.02, "speed": 0.985, "lowpass": 4500, "highpass": 80},
#     "hi": {"pitch": 0.70, "bass": 10, "noise": 0.04, "speed": 0.97,  "lowpass": 4200, "highpass": 90},
#     "mr": {"pitch": 0.70, "bass": 10, "noise": 0.04, "speed": 0.97,  "lowpass": 4200, "highpass": 90},
# }

# NORMALIZE_OUTPUT = True

# # pyttsx3 engine setup
# _engine = None
# _chosen_voice_id = None
# MALE_NAME_KEYWORDS = ["david","guy","john","mark","paul","mike","michael","robert","tom","alex","raj","ram","male"]

# def init_pyttsx3_engine():
#     global _engine, _chosen_voice_id
#     if not PYTTS3_AVAILABLE:
#         return
#     if _engine:
#         return
#     try:
#         _engine = pyttsx3.init()
#         _engine.setProperty('rate', 140)
#         _engine.setProperty('volume', 1.0)
#         voices = _engine.getProperty('voices')
#         chosen = None
#         # prefer clearly male-sounding voice names/ids
#         for v in voices:
#             name_l = (v.name or "").lower()
#             id_l = (v.id or "").lower()
#             if any(k in name_l for k in MALE_NAME_KEYWORDS) or any(k in id_l for k in MALE_NAME_KEYWORDS):
#                 chosen = v
#                 break
#         if not chosen:
#             # fallback pick an English voice first
#             for v in voices:
#                 try:
#                     langs = "".join(getattr(v, 'languages', [])).lower()
#                 except:
#                     langs = ""
#                 if "english" in (v.name or "").lower() or "en" in langs:
#                     chosen = v
#                     break
#         if not chosen and voices:
#             chosen = voices[0]
#         if chosen:
#             try:
#                 _engine.setProperty('voice', chosen.id)
#                 _chosen_voice_id = chosen.id
#                 print("Selected system voice:", getattr(chosen, "name", chosen.id))
#             except Exception:
#                 _chosen_voice_id = getattr(chosen, "id", None)
#     except Exception as e:
#         print("pyttsx3 init error:", e)

# # pydub helpers (use presets per language)
# def ffmpeg_available():
#     return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

# def change_pitch_and_stretch(sound, pitch_factor, speed_factor=1.0):
#     if pitch_factor != 1.0:
#         new_frame_rate = int(sound.frame_rate * pitch_factor)
#         pitched = sound._spawn(sound.raw_data, overrides={"frame_rate": new_frame_rate})
#         pitched = pitched.set_frame_rate(sound.frame_rate)
#     else:
#         pitched = sound
#     if speed_factor != 1.0:
#         new_frame_rate2 = int(pitched.frame_rate * speed_factor)
#         stretched = pitched._spawn(pitched.raw_data, overrides={"frame_rate": new_frame_rate2})
#         stretched = stretched.set_frame_rate(pitched.frame_rate)
#         return stretched
#     return pitched

# def add_grain_noise(sound, intensity=0.03):
#     samples = np.array(sound.get_array_of_samples()).astype(np.float32)
#     if sound.channels == 2:
#         samples = samples.reshape((-1, 2))
#     noise = np.random.normal(0, 32767 * intensity, size=samples.shape)
#     noisy = samples + noise
#     noisy = np.clip(noisy, -32768, 32767).astype(np.int16)
#     return sound._spawn(noisy.tobytes())

# def chest_layer(sound, pitch_down=0.82, gain_db=-9):
#     try:
#         low = change_pitch_and_stretch(sound, pitch_down, speed_factor=1.0)
#         low = low.low_pass_filter(400)
#         low = low - abs(gain_db)
#         return low
#     except Exception:
#         return sound - 12

# def bass_overlay(sound, boost_db=6, cutoff=200):
#     low = sound.low_pass_filter(cutoff) - 6
#     louder = low + boost_db
#     combined = sound.overlay(louder, gain_during_overlay=-6)
#     return combined

# def apply_male_processing(path_in, lang_code="hi"):
#     preset = LANGUAGE_PRESETS.get(lang_code, LANGUAGE_PRESETS["hi"])
#     pitch = preset["pitch"]
#     bass = preset["bass"]
#     noise = preset["noise"]
#     speed = preset["speed"]
#     lowpass = preset["lowpass"]
#     highpass = preset["highpass"]

#     orig = AudioSegment.from_file(path_in, format="mp3")
#     orig = effects.normalize(orig)

#     primary = change_pitch_and_stretch(orig, pitch, speed_factor=speed)
#     eq = primary.low_pass_filter(lowpass).high_pass_filter(highpass)
#     chest = chest_layer(primary, pitch_down=0.82, gain_db=-9)
#     mixed = eq.overlay(chest)
#     mixed = bass_overlay(mixed, boost_db=bass, cutoff=200)
#     if noise > 0:
#         try:
#             mixed = add_grain_noise(mixed, noise)
#         except Exception:
#             pass
#     final = effects.normalize(mixed) if NORMALIZE_OUTPUT else mixed
#     tmp_out = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
#     tmp_out_path = tmp_out.name
#     tmp_out.close()
#     final.export(tmp_out_path, format="mp3", bitrate="192k")
#     return tmp_out_path

# def chosen_system_voice_is_male():
#     if not PYTTS3_AVAILABLE:
#         return False
#     if not _chosen_voice_id:
#         return False
#     lid = (_chosen_voice_id or "").lower()
#     try:
#         eng = pyttsx3.init()
#         for v in eng.getProperty('voices'):
#             if v.id == _chosen_voice_id or (v.id and lid in v.id.lower()):
#                 name_l = (v.name or "").lower()
#                 if any(k in name_l for k in MALE_NAME_KEYWORDS):
#                     return True
#     except Exception:
#         pass
#     return any(k in lid for k in MALE_NAME_KEYWORDS)

# # unified speak: English prefers system male voice; fallback and all Devanagari use processed gTTS
# def speak_text_sync(text):
#     if not text:
#         return
#     is_devanagari = any('\u0900' <= ch <= '\u097F' for ch in text)

#     # Use system male voice for English if available
#     if not is_devanagari and PYTTS3_AVAILABLE:
#         try:
#             init_pyttsx3_engine()
#             if _engine and chosen_system_voice_is_male():
#                 _engine.say(text)
#                 _engine.runAndWait()
#                 return
#         except Exception as e:
#             print("pyttsx3 runtime error (falling back to processed gTTS):", e)

#     # For all other cases use gTTS + processing tuned per language
#     tmp = None
#     tmp_path = None
#     try:
#         tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
#         tmp_path = tmp.name
#         tmp.close()
#         if is_devanagari:
#             lang = "mr" if any(ch in "अआइईउऊएऐओऔ" for ch in text) else "hi"
#             lang_code = "mr" if lang == "mr" else "hi"
#         else:
#             lang = "en"
#             lang_code = "en"
#         gTTS(text=text, lang=lang).save(tmp_path)

#         if PYDUB_AVAILABLE and ffmpeg_available():
#             try:
#                 out_path = apply_male_processing(tmp_path, lang_code=lang_code)
#                 try:
#                     playsound(out_path)
#                 except Exception:
#                     if os.name == "nt":
#                         os.system(f'start "" "{out_path}"')
#                     else:
#                         os.system(f'xdg-open "{out_path}" || open "{out_path}"')
#                 try:
#                     os.remove(out_path)
#                 except:
#                     pass
#             except Exception as e:
#                 print("Processing error:", e, " — playing raw gTTS")
#                 playsound(tmp_path)
#         else:
#             playsound(tmp_path)
#     except Exception as e:
#         print("gTTS/playsound error:", e)
#     finally:
#         try:
#             if tmp_path and os.path.exists(tmp_path):
#                 os.remove(tmp_path)
#         except:
#             pass

# # ------------------- MAIN LOOP -------------------
# def main():
#     print("Starting assistant. Say 'exit' or 'bye' to quit.")
#     print("pyttsx3 available:", PYTTS3_AVAILABLE, "pydub available:", PYDUB_AVAILABLE, "ffmpeg in PATH:", ffmpeg_available())
#     if PYTTS3_AVAILABLE:
#         init_pyttsx3_engine()
#     while True:
#         user_text = listen_to_user()
#         if not user_text:
#             time.sleep(0.5)
#             continue
#         if any(word in user_text.lower() for word in ["exit", "bye", "quit", "goodbye"]):
#             print("Goodbye!")
#             break
#         ai_reply = ask_gemini(user_text)
#         if ai_reply:
#             speak_text_sync(ai_reply)
#         else:
#             print("Could not get a response from LLM. Please check logs and quota.")

# if __name__ == "__main__":
#     main()



# main.py
# Voice assistant: STT -> Gemini LLM -> Realistic male TTS for EN / HI / MR
# - English: prefer system male voice (pyttsx3) when clearly male
# - Hindi/Marathi: gTTS -> pydub heavy language-tuned processing (ffmpeg required)
# - Caches processed files for speed & consistency

import os, time, re, tempfile, shutil, hashlib, json
from dotenv import load_dotenv

# --------- FFmpeg runtime patch (change if ffmpeg elsewhere) ----------
FFBIN = r"C:\Users\jaybh\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin"
os.environ["PATH"] = FFBIN + os.pathsep + os.environ.get("PATH", "")
os.environ["FFMPEG_BINARY"] = os.path.join(FFBIN, "ffmpeg.exe")
os.environ["FFPROBE_BINARY"] = os.path.join(FFBIN, "ffprobe.exe")

print("DEBUG ffmpeg:", shutil.which("ffmpeg"), "ffprobe:", shutil.which("ffprobe"))

load_dotenv()

# --------- Core imports ----------
import speech_recognition as sr
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions

from gtts import gTTS
from playsound import playsound

# pydub + numpy (for processing)
try:
    from pydub import AudioSegment, effects
    import numpy as np
    PYDUB_AVAILABLE = True
except Exception:
    PYDUB_AVAILABLE = False

# pyttsx3 for system voice
try:
    import pyttsx3
    PYTTS3_AVAILABLE = True
except Exception:
    PYTTS3_AVAILABLE = False

# --------- Gemini config & model discovery ----------
GOOGLE_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("GEMINI_API_KEY (or GOOGLE_API_KEY) missing in .env")
genai.configure(api_key=GOOGLE_API_KEY)

AVAILABLE_MODELS = []
current_model_index = 0

def discover_models():
    global AVAILABLE_MODELS
    try:
        models = genai.list_models()
    except Exception as e:
        print("Could not list Gemini models:", e)
        return
    candidates = []
    for m in models:
        model_id = None
        if isinstance(m, dict):
            model_id = m.get("name") or m.get("id") or m.get("model")
            caps = m.get("supported_methods") or m.get("features") or m.get("capabilities") or m.get("metadata")
        else:
            model_id = getattr(m, "name", None) or getattr(m, "id", None) or getattr(m, "model", None)
            caps = getattr(m, "supported_methods", None) or getattr(m, "features", None) or getattr(m, "capabilities", None)
        if not model_id:
            model_id = str(m)
        if isinstance(model_id, str) and model_id.startswith("models/"):
            model_id = model_id.split("/",1)[1]
        cap_str = str(caps).lower() if caps else ""
        if "generate" in cap_str or "text" in cap_str or any(tok in str(model_id).lower() for tok in ["gemini","flash","bison","text"]):
            if model_id not in candidates:
                candidates.append(model_id)
    AVAILABLE_MODELS = candidates
    print("Discovered models:", AVAILABLE_MODELS)

discover_models()
if not AVAILABLE_MODELS:
    print("Warning: no Gemini models discovered; LLM replies will fallback to echo.")

def get_model_by_name(name):
    try:
        return genai.GenerativeModel(name)
    except Exception:
        return genai.GenerativeModel(f"models/{name}")

# --------- STT ----------
def listen_to_user():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("\nListening... (Speak in English, Hindi or Marathi)")
        r.adjust_for_ambient_noise(source, duration=1)
        try:
            audio = r.listen(source, timeout=6, phrase_time_limit=12)
            print("Recognizing...")
            text = r.recognize_google(audio, language="en-IN")
            print("You said:", text)
            return text
        except sr.UnknownValueError:
            print("Sorry, I did not understand that.")
            return None
        except sr.RequestError as e:
            print("Speech service error:", e)
            return None
        except Exception as e:
            print("STT error:", e)
            return None

# --------- Gemini ask (concise, same-language reply) ----------
def ask_gemini(text, max_retries=2):
    if not text:
        return None
    global current_model_index
    prompt = (
        "You are a short, friendly voice assistant. Reply in the same language the user used "
        "(English, Hindi or Marathi). Keep answers short (1-3 sentences), natural and conversational.\n\n"
        f"User: {text}\nAssistant:"
    )
    if not AVAILABLE_MODELS:
        return text  # echo fallback
    total = len(AVAILABLE_MODELS)
    idx = current_model_index % total
    tried = 0
    while tried < total:
        model_name = AVAILABLE_MODELS[idx]
        for attempt in range(max_retries):
            try:
                print(f"Gemini thinking with {model_name}...")
                model = get_model_by_name(model_name)
                resp = model.generate_content(prompt)
                reply = getattr(resp, "text", None) or str(resp)
                current_model_index = idx
                return reply
            except google_exceptions.ResourceExhausted as e:
                print("Quota on", model_name, "-", e)
                break
            except google_exceptions.NotFound:
                print(model_name, "not found; skipping")
                break
            except Exception as e:
                print("Model call error:", e)
                if attempt < max_retries - 1:
                    time.sleep(1.0)
                    continue
                break
        tried += 1
        idx = (idx + 1) % total
        print("Switching model to", AVAILABLE_MODELS[idx])
    return text  # fallback echo

# --------- Audio processing utilities & caching ----------
CACHE_DIR = os.path.join(os.getcwd(), "tts_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

LANG_PRESETS = {
    "en": {"pitch": 0.80, "bass": 6,  "noise": 0.015, "speed": 0.99, "low": 4500, "high": 80},
    "hi": {"pitch": 0.70, "bass": 10, "noise": 0.035, "speed": 0.97, "low": 4200, "high": 90},
    "mr": {"pitch": 0.68, "bass": 11, "noise": 0.04,  "speed": 0.965,"low": 4200, "high": 90},
}
NORMALIZE_OUTPUT = True

_engine = None
_chosen_voice_id = None
MALE_KEYWORDS = ["david","john","mark","paul","mike","michael","robert","tom","alex","raj","ram","male"]

def init_pyttsx3_engine():
    global _engine, _chosen_voice_id
    if not PYTTS3_AVAILABLE: 
        return
    if _engine:
        return
    try:
        _engine = pyttsx3.init()
        _engine.setProperty("rate", 140)
        _engine.setProperty("volume", 1.0)
        voices = _engine.getProperty("voices")
        chosen = None
        for v in voices:
            name = (v.name or "").lower()
            vid = (v.id or "").lower()
            if any(k in name for k in MALE_KEYWORDS) or any(k in vid for k in MALE_KEYWORDS):
                chosen = v
                break
        if not chosen:
            for v in voices:
                try:
                    langs = "".join(getattr(v, "languages", [])).lower()
                except:
                    langs = ""
                if "english" in (v.name or "").lower() or "en" in langs:
                    chosen = v
                    break
        if not chosen and voices:
            chosen = voices[0]
        if chosen:
            try:
                _engine.setProperty("voice", chosen.id)
                _chosen_voice_id = chosen.id
                print("Selected system voice:", getattr(chosen, "name", chosen.id))
            except Exception:
                _chosen_voice_id = getattr(chosen, "id", None)
    except Exception as e:
        print("pyttsx3 init error:", e)

def ffmpeg_available():
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

def _hash_text_lang(text, lang):
    h = hashlib.sha256((lang + "|" + text).encode("utf-8")).hexdigest()
    return h

def change_pitch_keep_length(sound, pitch_factor, speed_factor=1.0):
    # lower pitch while keeping duration similar using frame_rate trick + subtle resampling
    if pitch_factor != 1.0:
        new_frame = int(sound.frame_rate * pitch_factor)
        pitched = sound._spawn(sound.raw_data, overrides={"frame_rate": new_frame})
        pitched = pitched.set_frame_rate(sound.frame_rate)
    else:
        pitched = sound
    if speed_factor != 1.0:
        new_frame2 = int(pitched.frame_rate * speed_factor)
        stretched = pitched._spawn(pitched.raw_data, overrides={"frame_rate": new_frame2})
        stretched = stretched.set_frame_rate(pitched.frame_rate)
        return stretched
    return pitched

def add_noise(sound, intensity=0.03):
    samples = np.array(sound.get_array_of_samples()).astype(np.float32)
    if sound.channels == 2:
        samples = samples.reshape((-1,2))
    noise = np.random.normal(0, 32767 * intensity, size=samples.shape)
    noisy = samples + noise
    noisy = np.clip(noisy, -32768, 32767).astype(np.int16)
    return sound._spawn(noisy.tobytes())

def chest_underlay(sound, factor=0.82, gain_db=-10):
    low = change_pitch_keep_length(sound, factor, speed_factor=1.0)
    low = low.low_pass_filter(450)
    low = low - abs(gain_db)
    return low

def bass_enrich(sound, boost_db=6, cutoff=200):
    low = sound.low_pass_filter(cutoff) - 6
    louder = low + boost_db
    return sound.overlay(louder, gain_during_overlay=-6)

def apply_processing(src_mp3_path, lang_code="hi"):
    preset = LANG_PRESETS.get(lang_code, LANG_PRESETS["hi"])
    pitch = preset["pitch"]
    bass = preset["bass"]
    noise = preset["noise"]
    speed = preset["speed"]
    lowpass = preset["low"]
    highpass = preset["high"]

    orig = AudioSegment.from_file(src_mp3_path, format="mp3")
    orig = effects.normalize(orig)

    # main lowered voice
    main = change_pitch_keep_length(orig, pitch, speed_factor=speed)
    # EQ to remove extremes
    main_eq = main.low_pass_filter(lowpass).high_pass_filter(highpass)

    # chest underlay (deeper, quieter)
    chest = chest_underlay(main, factor=max(0.7, pitch - 0.1), gain_db=-10)

    # overlay chest
    mixed = main_eq.overlay(chest)

    # add bass warmth
    mixed = bass_enrich(mixed, boost_db=bass, cutoff=220)

    # subtle grain to add texture
    if noise > 0:
        try:
            mixed = add_noise(mixed, noise)
        except Exception:
            pass

    final = effects.normalize(mixed) if NORMALIZE_OUTPUT else mixed

    out_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    out_path = out_tmp.name
    out_tmp.close()
    final.export(out_path, format="mp3", bitrate="192k")
    return out_path

# caching wrapper
def tts_cached_play(text, lang):
    key = _hash_text_lang(text, lang)
    cached_processed = os.path.join(CACHE_DIR, key + "_processed.mp3")
    cached_raw = os.path.join(CACHE_DIR, key + "_raw.mp3")

    # if processed cache exists, play immediately
    if os.path.exists(cached_processed):
        try:
            playsound(cached_processed)
            return
        except Exception:
            pass

    # if raw cache exists but processed missing, generate processing
    if os.path.exists(cached_raw):
        try:
            if PYDUB_AVAILABLE and ffmpeg_available():
                out = apply_processing(cached_raw, lang_code=lang)
                shutil.move(out, cached_processed)
                playsound(cached_processed)
                return
            else:
                playsound(cached_raw)
                return
        except Exception:
            pass

    # else create raw using gTTS, then process & cache
    try:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        raw_path = tmp.name
        tmp.close()
        gTTS(text=text, lang=lang).save(raw_path)
        shutil.copyfile(raw_path, cached_raw)
        if PYDUB_AVAILABLE and ffmpeg_available():
            out = apply_processing(raw_path, lang_code=lang)
            shutil.move(out, cached_processed)
            try:
                playsound(cached_processed)
            except Exception:
                if os.name == "nt":
                    os.system(f'start "" "{cached_processed}"')
                else:
                    os.system(f'xdg-open "{cached_processed}" || open "{cached_processed}"')
        else:
            playsound(raw_path)
        try:
            os.remove(raw_path)
        except:
            pass
    except Exception as e:
        print("TTS creation/playback error:", e)

# detect whether chosen system voice looks male
def chosen_system_voice_is_male():
    if not PYTTS3_AVAILABLE:
        return False
    if not _chosen_voice_id:
        return False
    lid = (_chosen_voice_id or "").lower()
    if any(k in lid for k in MALE_KEYWORDS):
        return True
    try:
        eng = pyttsx3.init()
        for v in eng.getProperty("voices"):
            if v.id == _chosen_voice_id:
                name_l = (v.name or "").lower()
                return any(k in name_l for k in MALE_KEYWORDS)
    except Exception:
        pass
    return False

# unified speak function
def speak_text_sync(text):
    if not text:
        return
    is_deva = any('\u0900' <= ch <= '\u097F' for ch in text)
    # prefer system male voice for English when clearly male
    if not is_deva and PYTTS3_AVAILABLE:
        try:
            init_pyttsx3_engine()
            if _engine and chosen_system_voice_is_male():
                _engine.say(text)
                _engine.runAndWait()
                return
        except Exception as e:
            print("pyttsx3 error:", e)

    # otherwise use gTTS + processed cache (lang selection)
    if is_deva:
        lang = "mr" if any(ch in "अआइईउऊएऐओऔ" for ch in text) else "hi"
        tts_cached_play(text, lang)
    else:
        # use processed English preset for consistency
        tts_cached_play(text, "en")

# ----------------- Main loop -----------------
def main():
    print("Starting assistant. Say 'exit' or 'bye' to quit.")
    print("pyttsx3:", PYTTS3_AVAILABLE, "pydub:", PYDUB_AVAILABLE, "ffmpeg:", ffmpeg_available())
    if PYTTS3_AVAILABLE:
        init_pyttsx3_engine()

    while True:
        user_text = listen_to_user()
        if not user_text:
            time.sleep(0.5)
            continue
        if any(w in user_text.lower() for w in ["exit","bye","quit","goodbye"]):
            print("Goodbye!")
            break
        reply = ask_gemini(user_text)
        if reply:
            print("Assistant:", reply)
            speak_text_sync(reply)
        else:
            print("No reply from LLM.")

if __name__ == "__main__":
    main()
