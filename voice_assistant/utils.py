import shutil
import hashlib

import re

def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

def detect_language(text: str) -> str:
    """
    Robust language detection for English, Hindi, and Marathi.
    """
    if not text:
        return "en"
        
    # Check for Devanagari range
    if any('\u0900' <= ch <= '\u097F' for ch in text):
        # Specific Marathi markers/stop words
        # ळ is very specific to Marathi vs Hindi
        marathi_chars = {"ळ"}
        marathi_words = {
            "आहे", "नाही", "का", "काय", "कसा", "कशी", "कुठे", "मी", 
            "मला", "तुला", "तुम्ही", "आपण", "करायच", "पाहिजे", "असेल", 
            "होय", "नको", "करा", "द्या", "घ्या"
        }
        
        # Check for specific chars
        if any(ch in marathi_chars for ch in text):
            return "mr"
            
        # Check for specific words
        tokens = set(re.findall(r'\w+', text))
        if tokens & marathi_words:
            return "mr"
            
        # Default to Hindi for Devanagari if no strong Marathi signal
        # (Hindi is much more common than generic "Devanagari")
        return "hi"
        
    return "en"

def hash_text(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()
