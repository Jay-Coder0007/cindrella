# voice_assistant/llm.py
import re
import time
from typing import Optional
import google.generativeai as genai
from google.api_core import exceptions as google_exceptions
from . import config, tools, utils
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
except Exception as e:
     print("Could not initialize model:", e)
     _MODEL = None


# greetings and language detection
GREETING_WORDS_EN = {"hi", "hello", "hey"}
GREETING_WORDS_DEVA = {"नमस्ते", "नमस्कार", "हॅलो", "हाय"}

# We use utils.detect_language now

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
        lang = utils.detect_language(user_text)
        intro = get_intro(lang)
        if lang == "en":
            follow = "How can I help you?"
        elif lang == "mr":
            follow = "मला सांगा, मी कशी मदत करू?"
        else:
            follow = "बताइए, मैं कैसे मदद कर सकती हूँ?"
        return f"{intro}\n{follow}"

    # build model prompt - Now dynamic
    system_prompt = read_system_prompt()
    
    # fallback echo if _MODEL not available
    if _MODEL is None:
        lang = utils.detect_language(user_text)
        intro = get_intro(lang)
        return f"{intro}\nI heard: {user_text}"
    
    for attempt in range(max_retries):
        try:
            print(f"Thinking (attempt {attempt+1})...")
            # Tools removed for speed optimization and to avoid initialization errors
            resp = _MODEL.generate_content(
                [system_prompt, user_text]
            )
            
            reply = getattr(resp, "text", None)
            
            # If reply is empty (e.g. tool call happened but no text generated yet - rare in this simple usage), fallback
            if not reply:
                # Sometimes parts contains the answer
                if resp.parts:
                    reply = " ".join([p.text for p in resp.parts if p.text])
            
            if not reply or not reply.strip():
                 return "I'm having trouble accessing that information right now."

            return reply
        except google_exceptions.ResourceExhausted as e:
            print("ResourceExhausted:", e)
            return "I am temporarily limited by quota. Please try again later."
        except Exception as e:
            print("Model call error:", e)
            time.sleep(0.5)
            continue

    # final fallback
    return "Sorry, something went wrong."
