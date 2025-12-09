# voice_assistant/stt.py
import speech_recognition as sr

def listen_to_user(language="en-IN", timeout=6, phrase_time_limit=12) -> str | None:
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("\nListening... (Speak in English, Hindi or Marathi)")
        r.adjust_for_ambient_noise(source, duration=1)
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            print("Recognizing...")
            text = r.recognize_google(audio, language=language)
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
