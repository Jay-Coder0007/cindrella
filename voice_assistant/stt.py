# voice_assistant/stt.py
import speech_recognition as sr

class SpeechEngine:
    def __init__(self):
        self.r = sr.Recognizer()
        self.r.pause_threshold = 0.5  # Snappier (default 0.8)
        self.mic = sr.Microphone()
        print("Calibrating background noise... please wait...")
        with self.mic as source:
            self.r.adjust_for_ambient_noise(source, duration=1)
        print("Calibration done.")
        
    def listen(self, language="en-IN", timeout=6, phrase_time_limit=12) -> str | None:
        with self.mic as source:
            print("\nListening... (Speak now)")
            try:
                # No adjust_for_ambient_noise here! It's already done.
                audio = self.r.listen(source, timeout=5, phrase_time_limit=10)
                print("Recognizing...")
                text = self.r.recognize_google(audio, language=language)
                print("You said:", text)
                return text
            except sr.WaitTimeoutError:
                return None
            except sr.UnknownValueError:
                print("Sorry, I did not understand that.")
                return None
            except sr.RequestError as e:
                print("Speech service error:", e)
                return None
            except Exception as e:
                print("STT error:", e)
                return None

# Global instance for easy import if needed, but better to instantiate in main
# engine = SpeechEngine() 
# def listen_to_user(...): return engine.listen(...) 
# Keeping it compatible:
_engine = None
def listen_to_user(language="en-IN", timeout=6, phrase_time_limit=12) -> str | None:
    global _engine
    if _engine is None:
        _engine = SpeechEngine()
    return _engine.listen(language, timeout, phrase_time_limit)
