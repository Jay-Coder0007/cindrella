# voice_assistant/tools.py
from google.generativeai.types import content_types
from collections.abc import Iterable

# Tool configuration is simple in the new SDK:
# We just need to signal to the model that it can use Google Search.
# Removed for speed optimization as per request
tools_config = None 
# [
#     {"google_search": {}}
# ]
