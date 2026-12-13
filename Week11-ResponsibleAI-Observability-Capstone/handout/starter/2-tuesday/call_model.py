# call_model.py
"""The one function every model call goes through, with three modes chosen by SHOP_LLM_MODE:
replay (default: saved replies, no provider call), record (call the provider and save the reply)
and live (call the provider, save nothing)."""
import hashlib
import json
import os

import provider


class InfraError(Exception):
    """A setup or infrastructure problem (missing recording, timeout), not a product failure."""


def request_key(config, system, question):
    raw = "|".join([config["model"], config["prompt_version"], str(config["temperature"]), system, question])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def recordings_path(config):
    return os.path.join("recordings", f"{config['prompt_version']}.json")


def load_recordings(config):
    path = recordings_path(config)
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}


def call_model(config, system, question):
    mode = os.environ.get("SHOP_LLM_MODE", "replay")
    key = request_key(config, system, question)
    if mode == "replay":
        saved = load_recordings(config).get(key)
        if saved is None:
            raise InfraError(f"no recording for key {key} ({config['prompt_version']}): {question[:40]!r}")
        return {**saved, "key": key, "mode": mode}
    try:
        result = provider.complete(config["model"], config["prompt_version"], system, question)
    except provider.ProviderError as e:
        raise InfraError(f"provider error: {e}") from e
    if mode == "record":
        store = load_recordings(config)
        store[key] = {"text": result["text"], "served_model": result["served_model"]}
        os.makedirs("recordings", exist_ok=True)
        json.dump(store, open(recordings_path(config), "w", encoding="utf-8"), indent=1, sort_keys=True)
    return {**result, "key": key, "mode": mode}
