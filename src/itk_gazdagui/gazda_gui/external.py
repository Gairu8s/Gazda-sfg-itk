"""Externé moduly (modulegazda.py, funkcie.py) načítavané za chodu + prihlásenie do ITk."""

import importlib.util
import itkdb
import os

from .paths import BASE_DIR


# Dynamicky načíta externý Python modul (napr. 'funkcie') z priečinka aplikácie.
def load_external_module(module_name):
    module_path = os.path.join(BASE_DIR, f"{module_name}.py")
    if os.path.exists(module_path):
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    return None


mg = load_external_module("modulegazda")


fn_module = load_external_module("funkcie")


def _default_stat_settings():
    """Vráti predvolené hodnoty všetkých parametrov metódy stat() za prvými tromi."""
    if mg is not None and hasattr(mg, "get_extra_stat_params"):
        return dict(mg.get_extra_stat_params())
    return {"z": 1.96, "exclude_incomplete": True}


def _coerce_to_default_type(val, default_val):
    if isinstance(default_val, bool):
        if isinstance(val, bool):
            return val
        if isinstance(val, str):
            return val.strip().lower() in ("1", "true", "yes", "áno", "on")
        return bool(val)
    if isinstance(default_val, int):
        try:
            return int(float(val))
        except (TypeError, ValueError):
            return default_val
    if isinstance(default_val, float):
        try:
            return float(val)
        except (TypeError, ValueError):
            return default_val
    return val if val is not None else default_val


EXTRA_STAT_DEFAULTS = _default_stat_settings()


# Vytvorí klienta itkdb a prihlási používateľa pomocou dvoch prístupových kódov.
def login(code1, code2):
    client = itkdb.Client()
    client.user._access_code1 = code1
    client.user._access_code2 = code2
    client.user.authenticate()
    return client


# Znovu načíta funkcie.py (po prihlásení) a uloží ho do fn_module.
def reload_fn_module():
    global fn_module
    fn_module = load_external_module("funkcie")
    return fn_module
