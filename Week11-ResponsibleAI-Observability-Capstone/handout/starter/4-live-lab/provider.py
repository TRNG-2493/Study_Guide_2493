# provider.py
"""A FAKE model provider, so the course runs with no account, no key and no cost. ILLUSTRATIVE.
- The alias 'shop-llm-latest' points to snapshot 'shop-llm-2026-09'. Set SHOP_LLM_LATEST to
  simulate the provider moving the alias (for example to 'shop-llm-2026-11').
- Set SHOP_LLM_FAIL=timeout to simulate a provider outage.
Live Model Lab: the model name 'claude-live' is NOT fake. It asks a real model through real_shop.py."""
import json
import os

import real_shop
from ci_models import DriftedModel, RegressedModel, ShopModel


class ProviderError(Exception):
    pass


def resolve(model):
    if model == "shop-llm-latest":
        return os.environ.get("SHOP_LLM_LATEST", "shop-llm-2026-09")
    return model


def complete(model, prompt_version, system, question):
    if os.environ.get("SHOP_LLM_FAIL") == "timeout":
        raise ProviderError("timeout after 30s")
    if model == real_shop.LIVE_MODEL:                       # Live Model Lab: a real model
        try:
            return real_shop.complete(prompt_version, system, question)
        except RuntimeError as e:                            # waiting, not signed in, timeout...
            raise ProviderError(str(e)) from e
    snapshot = resolve(model)
    if snapshot == "shop-llm-2026-11":
        llm = DriftedModel()
    elif prompt_version in ("v2.1", "v2.2"):
        llm = RegressedModel()
    else:
        llm = ShopModel()
    answer, refs = llm.answer(system, question)
    return {"text": json.dumps({"answer": answer, "policy_refs": refs}), "served_model": snapshot}
