# provider.py
"""A FAKE model provider, so the course runs with no account, no key and no cost. ILLUSTRATIVE.
- The alias 'shop-llm-latest' points to snapshot 'shop-llm-2026-09'. Set SHOP_LLM_LATEST to
  simulate the provider moving the alias (for example to 'shop-llm-2026-11').
- Set SHOP_LLM_FAIL=timeout to simulate a provider outage."""
import json
import os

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
    snapshot = resolve(model)
    if snapshot == "shop-llm-2026-11":
        llm = DriftedModel()
    elif prompt_version in ("v2.1", "v2.2"):
        llm = RegressedModel()
    else:
        llm = ShopModel()
    answer, refs = llm.answer(system, question)
    return {"text": json.dumps({"answer": answer, "policy_refs": refs}), "served_model": snapshot}
