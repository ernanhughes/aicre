import json
import os
import re

from .extraction import FixtureProvider
from .providers import UNSUPPORTED_HARNESSES, UnsupportedProvider, configured_provider


PROFILE_ID = re.compile(r"[a-zA-Z0-9_-]{1,60}")
FIELDS = {"mode", "model", "base_url", "provider_name", "billing_mode", "api_key_env"}


def load_profiles(path, default):
    profiles = {"default": FixtureProvider() if default == "fixture" else configured_provider(default, path)}
    entries = json.loads(os.getenv("AIRCE_MODEL_PROFILES", "{}"))
    if not isinstance(entries, dict) or len(entries) > 20:
        raise ValueError("AIRCE_MODEL_PROFILES must be an object with at most 20 named profiles")
    for key, entry in entries.items():
        if (key == "default" or not PROFILE_ID.fullmatch(key) or not isinstance(entry, dict)
                or "mode" not in entry or set(entry) - FIELDS
                or not all(isinstance(value, str) and value for value in entry.values())):
            raise ValueError("Invalid owner-configured model profile")
        mode = entry["mode"]
        profiles[key] = FixtureProvider() if mode == "fixture" else configured_provider(mode, path, entry)
    return profiles


def describe_profile(provider):
    return {
        "provider": provider.version, "mode": getattr(provider, "mode", "fixture" if provider.synthetic else "custom"),
        "model": getattr(provider, "model", None),
        "billing_mode": getattr(provider, "billing_mode", None),
        "availability": "unsupported" if isinstance(provider, UnsupportedProvider) else "configured",
        "reason": getattr(provider, "reason", None),
    }


def settings_view(profiles, selected):
    return {"selected_profile": selected,
            "selection_status": "configured" if selected in profiles else "unavailable",
            "profiles": {key: describe_profile(provider) for key, provider in profiles.items()},
            "unsupported_harnesses": UNSUPPORTED_HARNESSES}
