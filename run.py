# run.py
from voice_assistant import stt, llm, tts
from voice_assistant.config import CACHE_DIR
from voice_assistant.utils import ffmpeg_available
import time

def main():
    print("Starting Cinderella assistant. Cache:", CACHE_DIR)
    print("FFmpeg available:", ffmpeg_available())
    intro_played = False

    while True:
        txt = stt.listen_to_user()
        if not txt:
            continue
        txt_stripped = txt.strip()
        if any(w in txt_stripped.lower() for w in ["exit","bye","quit","goodbye"]):
            farewell = {
                "en": "Goodbye! Have a nice day.",
                "hi": "अलविदा! आपका दिन शुभ हो।",
                "mr": "नमस्कार! तुमचा दिवस शुभ असो."
            }
            # choose last used language to say goodbye (detect)
            lang = "en"
            if any('\u0900' <= ch <= '\u097F' for ch in txt_stripped):
                # choose devanagari detection (heuristic)
                lang = "mr" if any(ch in "अआइईउऊएऐओऔ" for ch in txt_stripped) else "hi"
            tts.speak_text(farewell.get(lang, farewell["en"]))
            break

        # If greeting, ask_gemini will return the intro + follow; we want to play intro only once
        reply = llm.ask_gemini(txt_stripped)
        if not reply:
            continue

        # If reply contains the one-line intro + follow on first greeting, ensure we only play the intro portion once:
        lines = reply.splitlines()
        # The design: model replies will either be:
        # 1) "Intro line\nFollow-up" OR
        # 2) just "Answer..."
        to_speak = reply
        # If intro not yet played, and reply begins with Cinderella intro, speak and mark intro_played True
        if not intro_played and len(lines) >= 2:
            # Play intro + second line combined (short)
            tts.speak_text(lines[0] + " " + lines[1])
            intro_played = True
            # if there is more after second line, speak it too (rare)
            if len(lines) > 2:
                remaining = "\n".join(lines[2:])
                tts.speak_text(remaining)
        else:
            # Remove leading intro if any (don't repeat)
            if intro_played and len(lines) >= 2 and ("Cinderella" in lines[0] or "सिंडरेला" in lines[0]):
                # drop first line intro
                to_speak = "\n".join(lines[1:])
            tts.speak_text(to_speak)

if __name__ == "__main__":
    main()
