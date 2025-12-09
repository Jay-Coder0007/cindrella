# voice_assistant/llm.py
import re
import time
from typing import Optional
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions
from . import config
from .system_prompt import read_system_prompt

PINNED_MODEL = "gemini-robotics-er-1.5-preview"

# configure Gemini
if not config.GEMINI_API_KEY:
    print("Warning: GEMINI_API_KEY missing in .env -> LLM will fallback to echo.")
else:
    genai.configure(api_key=config.GEMINI_API_KEY)

# try to create model object once
_MODEL = None
try:
    _MODEL = genai.GenerativeModel(PINNED_MODEL)
    print("Using pinned model:", PINNED_MODEL)
except Exception:
    try:
        _MODEL = genai.GenerativeModel(f"models/{PINNED_MODEL}")
        print("Using pinned model:", f"models/{PINNED_MODEL}")
    except Exception as e:
        print("Could not initialize pinned model", PINNED_MODEL)
        print("Reason:", e)
        _MODEL = None

# greetings and language detection
GREETING_WORDS_EN = {"hi", "hello", "hey"}
GREETING_WORDS_DEVA = {"नमस्ते", "नमस्कार", "हॅलो", "हाय"}

def detect_language(text: str) -> str:
    if any('\u0900' <= ch <= '\u097F' for ch in text):
        marathi_markers = {"काय", "कसा", "कशी", "आहे", "मी", "नाही", "कृपया", "सांगा", "सांगतो", "सांगते"}
        tokens = set(re.findall(r'\w+', text))
        if tokens & marathi_markers:
            return "mr"
        return "hi"
    return "en"

def get_intro(lang: str) -> str:
    if lang == "en":
        return "I am Cinderella — ask me anything and I will try to help you."
    if lang == "mr":
        return "मी सिंडरेला आहे — मला काहीही विचारा, मी मदत करेन."
    return "मैं सिंड्रेला हूँ — मुझसे कुछ भी पूछिए, मैं मदद करूँगी।"

def is_greeting(text: str) -> bool:
    if not text:
        return False
    t = text.lower().strip()
    if any(t == w or t.startswith(w + " ") for w in GREETING_WORDS_EN):
        return True
    if any(g in text for g in GREETING_WORDS_DEVA):
        return True
    return False

def ask_gemini(user_text: str, max_retries: int = 2) -> Optional[str]:
    if not user_text:
        return None

    # greeting fast local reply
    if is_greeting(user_text):
        lang = detect_language(user_text)
        intro = get_intro(lang)
        if lang == "en":
            follow = "How can I help you?"
        elif lang == "mr":
            follow = "मला सांगा, मी कशी मदत करू?"
        else:
            follow = "बताइए, मैं कैसे मदद कर सकती हूँ?"
        return f"{intro}\n{follow}"

    # build model prompt
    system_prompt = read_system_prompt()
    user_block = f"User: {user_text}\nAssistant:"
    full_prompt = system_prompt + "\n\n" + user_block

    # fallback echo if _MODEL not available
    if _MODEL is None:
        lang = detect_language(user_text)
        intro = get_intro(lang)
        return f"{intro}\nI heard: {user_text}"

    # call pinned model
    for attempt in range(max_retries):
        try:
            print(f"Calling pinned model (attempt {attempt+1})...")
            resp = _MODEL.generate_content(full_prompt)
            reply = getattr(resp, "text", None) or str(resp)
            if not reply or not reply.strip():
                lang = detect_language(user_text)
                intro = get_intro(lang)
                return f"{intro}\nI couldn't form an answer right now."
            # ensure response language matches detected language; if model produces different language,
            # we still return it (model should follow system prompt), but application may re-detect.
            return reply
        except google_exceptions.ResourceExhausted as e:
            print("ResourceExhausted:", e)
            return "I am temporarily limited by quota. Please try again later."
        except google_exceptions.InvalidArgument as e:
            print("InvalidArgument:", e)
            break
        except Exception as e:
            print("Model call error:", e)
            time.sleep(0.5)
            continue

    # final fallback
    lang = detect_language(user_text)
    intro = get_intro(lang)
    return f"{intro}\nSorry, I'm temporarily unable to answer. I heard: {user_text}"
