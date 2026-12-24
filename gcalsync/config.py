# gcalsync/config.py
"""Minimal config loader for GcalSync (standalone, no easyatcal dependency)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "easyatcal" / "config.yaml"

# Env overrides you might still want to honour (kept from the original module)
_ENV_OVERRIDES: dict[str, tuple[str, str]] = {
    "EAW_API_URL": ("easyatwork", "api_url"),
    "EAW_CUSTOMER_ID": ("easyatwork", "customer_id"),
    "EAW_EMPLOYEE_ID": ("easyatwork", "employee_id"),
}


class IcsSettings(BaseModel):
    output_path: str = "~/Documents/easyatwork-shifts.ics"


class BackendsSettings(BaseModel):
    ics: IcsSettings = IcsSettings()


class Config(BaseModel):
    backends: BackendsSettings = BackendsSettings()


def load_config(path: Path | None = None) -> Config:
    """Load config from YAML, applying env overrides.

    Unlike the original, a missing file is *not* fatal: the defaults
    (~/Documents/easyatwork-shifts.ics) kick in, so the sync keeps working
    even before you create your own config file.
    """
    path = path or DEFAULT_CONFIG_PATH
    raw: dict[str, Any] = {}
    if path.exists():
        raw = yaml.safe_load(path.read_text()) or {}

    for env_var, (section, key) in _ENV_OVERRIDES.items():
        value = os.environ.get(env_var)
        if value is not None:
            raw.setdefault(section, {})[key] = value

    return Config.model_validate(raw)


def get_ics_path(path: Path | None = None) -> Path:
    """Convenience accessor used by gcal_sync.py."""
    return Path(load_config(path).backends.ics.output_path).expanduser()
