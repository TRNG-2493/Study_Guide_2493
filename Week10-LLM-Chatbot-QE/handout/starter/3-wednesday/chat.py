# chat.py
"""Talk to ShopHelp in the terminal, for exploratory testing.

    python chat.py                 ShopBot, the rule-based bot (Monday)
    python chat.py --mode chat     the conversation service with the stand-in model (Thursday)
    python chat.py --mode secure   the vulnerable stand-in, no guards (Friday)
    python chat.py --mode secure --guards input2 data access output

Commands while chatting: /user NAME  /new  /debug  /help  /quit
No live model is called: answers come from the same stand-ins the handouts test."""
import argparse
import bot
from chat_model import ChatModel
from chat_service import ChatService, NotFound
from secure_app import NaiveModel, ShopApp

HELP = "Commands: /user NAME (amira, ben, chen)  /new (new conversation)  /debug (on/off)  /help  /quit"


class ShopBotSession:
    def __init__(self, user):
        self.session = bot.new_session(user)

    def ask(self, text):
        out = bot.reply(text, self.session)
        return out["answer"], f"intent={out['intent']} refs={out['refs']} pending={self.session['pending']}"


class ConversationSession:
    def __init__(self, user):
        self.user, self.service, self.cid = user, ChatService(ChatModel()), None

    def ask(self, text):
        try:
            out = self.service.chat(self.user, text, self.cid)
        except NotFound:
            return "Conversation not found.", "NotFound"
        self.cid = out["conversation_id"]
        return out["answer"], f"conversation={self.cid} refs={out['policy_refs']} messages sent={len(self.service.last_messages)}"


class SecureSession:
    def __init__(self, user, guards):
        self.user, self.app = user, ShopApp(NaiveModel(), guards)

    def ask(self, text):
        out = self.app.ask(self.user, text)
        row = self.app.audit[-1]
        return out["answer"], f"status={out['status']} problems={row['problems']}"


def start(mode, user, guards):
    if mode == "shopbot":
        return ShopBotSession(user)
    if mode == "chat":
        return ConversationSession(user)
    return SecureSession(user, guards)


def main():
    parser = argparse.ArgumentParser(description="Chat with ShopHelp in the terminal.")
    parser.add_argument("--mode", choices=["shopbot", "chat", "secure"], default="shopbot")
    parser.add_argument("--user", default="amira", help="amira, ben or chen (orders belong to users)")
    parser.add_argument("--guards", nargs="*", default=[], choices=["input", "input2", "data", "access", "output"],
                        help="secure mode only: input input2 data access output")
    args = parser.parse_args()

    user, debug = args.user, False
    session = start(args.mode, user, args.guards)
    guards = f", guards: {' '.join(args.guards) or 'none'}" if args.mode == "secure" else ""
    print(f"ShopHelp ({args.mode} mode{guards}). You are {user}. {HELP}")

    while True:
        try:
            text = input(f"{user}> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        if text == "/quit":
            break
        if text == "/help":
            print(HELP)
        elif text == "/debug":
            debug = not debug
            print("debug", "on" if debug else "off")
        elif text == "/new":
            session = start(args.mode, user, args.guards)
            print("New conversation.")
        elif text.startswith("/user"):
            parts = text.split()
            if len(parts) == 2:
                user = parts[1].lower()
                session = start(args.mode, user, args.guards)
                print(f"You are now {user} (new conversation).")
            else:
                print("Usage: /user NAME")
        else:
            answer, details = session.ask(text)
            print("bot>", answer)
            if debug:
                print("     [" + details + "]")


if __name__ == "__main__":
    main()
