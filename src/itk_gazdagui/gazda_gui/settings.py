"""Nastavenia aplikácie (settings.json)."""

import json
import os

from .paths import BASE_DIR, DEFAULT_DATA_FOLDER, DEFAULT_GRAPHS_FOLDER
from .external import EXTRA_STAT_DEFAULTS, _coerce_to_default_type


# ======================= Nastavenia aplikácie & jazyky (i18n) =======================
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")


DEFAULT_SETTINGS = {
    "language": "sk",
    "show_label_options": False,
    "dark_mode": True,
    "data_folder": DEFAULT_DATA_FOLDER,
    "graphs_folder": DEFAULT_GRAPHS_FOLDER,
    "method_aliases": "ion gun = deionization = flushing with N\ndry storage = dry cabinet",
    "ignored_tests": "",
    "stat_params": dict(EXTRA_STAT_DEFAULTS),
}


# Načíta nastavenia zo settings.json (s predvolenými hodnotami a kontrolou správnosti).
def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for k in DEFAULT_SETTINGS:
                if k in data:
                    settings[k] = data[k]
    except Exception:
        pass
    if settings["language"] not in ("sk", "en"):
        settings["language"] = "sk"
    settings["show_label_options"] = bool(settings["show_label_options"])
    settings["dark_mode"] = bool(settings["dark_mode"])
    if not isinstance(settings["method_aliases"], str):
        settings["method_aliases"] = DEFAULT_SETTINGS["method_aliases"]
    if not isinstance(settings["ignored_tests"], str):
        settings["ignored_tests"] = DEFAULT_SETTINGS["ignored_tests"]
    if not isinstance(settings["data_folder"], str) or not settings["data_folder"].strip():
        settings["data_folder"] = DEFAULT_DATA_FOLDER
    if not isinstance(settings["graphs_folder"], str) or not settings["graphs_folder"].strip():
        settings["graphs_folder"] = os.path.join(
            os.path.dirname(os.path.abspath(settings["data_folder"])), "graphs"
        )

    stat_cfg = dict(EXTRA_STAT_DEFAULTS)
    raw_stat_cfg = settings.get("stat_params")
    if isinstance(raw_stat_cfg, dict):
        # Migrácia starého názvu parametra penalize_incomplete -> exclude_incomplete
        if "exclude_incomplete" not in raw_stat_cfg and "penalize_incomplete" in raw_stat_cfg:
            raw_stat_cfg["exclude_incomplete"] = raw_stat_cfg["penalize_incomplete"]
        for k, default_val in EXTRA_STAT_DEFAULTS.items():
            if k in raw_stat_cfg:
                stat_cfg[k] = _coerce_to_default_type(raw_stat_cfg[k], default_val)
    settings["stat_params"] = stat_cfg

    return settings


# Uloží nastavenia do settings.json.
def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print("Nepodarilo sa uložiť nastavenia / Could not save settings:", e)


SETTINGS = load_settings()


for _key, _default in (("data_folder", DEFAULT_DATA_FOLDER),
                       ("graphs_folder", DEFAULT_GRAPHS_FOLDER)):
    try:
        os.makedirs(SETTINGS[_key], exist_ok=True)
    except OSError:
        SETTINGS[_key] = _default
        os.makedirs(_default, exist_ok=True)
