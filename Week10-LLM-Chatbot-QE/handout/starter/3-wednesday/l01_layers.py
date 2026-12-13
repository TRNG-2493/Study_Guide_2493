# l01_layers.py
import bot
from nlu import parse

def trace(user, text):
    session = bot.new_session(user)
    print("Message :", text)
    print("1 NLU   :", parse(text))
    out = bot.reply(text, session)
    print("2 Dialog:", "pending =", session["pending"], "| last intent =", session["last_intent"])
    print("3 Reply :", out["answer"])
    print("4 Refs  :", out["refs"])
    print()

trace("ben", "Can I return ORD-1003?")
trace("chen", "Where is my parcel ORD-1005?")
trace("chen", "Where is my order ORD-1005?")
