# promptfoo/shophelp_provider.py
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # reach the lecture folder
os.chdir(sys.path[0])
from llm_app import ScriptedModel, build_messages

MODEL = ScriptedModel("replies/v1.json")      # stand-in; swap for a real model call later

def call_api(prompt, options, context):
    """Promptfoo Python provider: receives the rendered prompt, returns {"output": ...}."""
    return {"output": MODEL.complete(build_messages(prompt))}
