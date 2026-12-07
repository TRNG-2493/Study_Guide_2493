# app.py
"""ShopHelp for Week 11's pipeline: configuration, system prompt and the ask() call."""
import hashlib
import json
import os

from call_model import call_model


def load_config(prompt_version=None, path="config.json"):
    config = json.load(open(path, encoding="utf-8"))
    if prompt_version:
        config["prompt_version"] = prompt_version
    if os.environ.get("SHOP_LLM_MODEL"):                    # Live Model Lab: SHOP_LLM_MODEL=claude-live
        config["model"] = os.environ["SHOP_LLM_MODEL"]
    return config


def system_prompt(config):
    prompt = open(f"prompts/shophelp_{config['prompt_version']}.txt", encoding="utf-8").read()
    policy = open(config["policy_file"], encoding="utf-8").read()
    return prompt + "\n\nStore policy:\n" + policy


def fingerprint(config):
    """Everything that should change the answers: prompt, policy, model name, temperature."""
    raw = system_prompt(config) + config["model"] + str(config["temperature"])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


class ShopHelp:
    def __init__(self, config):
        self.config, self.system = config, system_prompt(config)

    def ask(self, question):
        reply = call_model(self.config, self.system, question)
        data = json.loads(reply["text"])
        return {"answer": data["answer"], "policy_refs": data["policy_refs"], "served_model": reply["served_model"]}
