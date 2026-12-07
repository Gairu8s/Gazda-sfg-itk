"""Pomocné funkcie: dátumy, sériové čísla, názvy súborov, properties."""

import os
from datetime import datetime


# Zoznam kľúčov, ktoré patria do sekcie "Overall"
OVERALL_KEYS = {
    "id", "state", "stateTs", "stateUserIdentity", "date", "problems", "defects",
    "runNumber", "passed", "cts", "deffects"
}


# Prevedie ISO dátum na text dd/mm/yyyy a vráti aj datetime objekt na zoradenie.
def parse_date(date_str):
    """Prevedie ISO dátum na formát dd/mm/yyyy HH:MM:SS (alebo dd/mm/yyyy) a vráti aj datetime objekt pre správne zoradenie."""
    if not date_str or date_str == "N/A":
        return "N/A", datetime.min
    cleaned = str(date_str).replace(".000Z", "").replace("Z", "").replace("T", " ").strip()
    try:
        dt = datetime.strptime(cleaned[:19], "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%d/%m/%Y %H:%M:%S"), dt
    except ValueError:
        try:
            dt = datetime.strptime(cleaned[:10], "%Y-%m-%d")
            return dt.strftime("%d/%m/%Y"), dt
        except ValueError:
            return cleaned, datetime.min


# Vráti dátum naformátovaný na zobrazenie (dd/mm/yyyy).
def clean_date_str(date_str):
    """Vráti naformátovaný dátumový reťazec dd/mm/yyyy."""
    display_str, _ = parse_date(date_str)
    return display_str


# Získa sériové číslo (SN) modulu z JSON-u alebo z názvu súboru.
def extract_serial_number(data, filename=""):
    """Získa sériové číslo z rôznych štruktúr JSON-u (components, component, názov súboru)."""
    if isinstance(data, dict):
        comps = data.get("components")
        if isinstance(comps, list) and len(comps) > 0 and isinstance(comps[0], dict):
            sn = comps[0].get("serialNumber")
            if sn:
                return str(sn)

        comp = data.get("component")
        if isinstance(comp, dict):
            sn = comp.get("serialNumber") or comp.get("sn") or comp.get("code")
            if sn:
                return str(sn)
        elif isinstance(comp, str) and comp.strip():
            return comp.strip()

    if filename and "_" in filename:
        return filename.split("_")[0]
    return "N/A"


# Odstráni z názvu súboru nepovolené znaky.
def sanitize_filename_base(name, fallback="graph"):
    """Odstráni nepovolené znaky z názvu súboru."""
    if not name or str(name).strip() in ("", "N/A"):
        return fallback
    cleaned = "".join(ch if (ch.isalnum() or ch in ("-", "_")) else "_" for ch in str(name).strip())
    cleaned = cleaned.strip("_")
    return cleaned or fallback


# Vráti voľný názov súboru: SN.png, pri duplicite SN-01.png, SN-02.png ...
def get_unique_filename(directory, base_name, ext=".png"):
    """
    Vráti jedinečný názov súboru v zadanom priečinku:
    ak '<base_name><ext>' neexistuje, vráti '<base_name><ext>';
    inak hľadá '<base_name>-01<ext>', '<base_name>-02<ext>', '<base_name>-03<ext>'...
    """
    if not ext.startswith("."):
        ext = f".{ext}"
    safe_base = sanitize_filename_base(base_name)
    candidate = f"{safe_base}{ext}"
    if not os.path.exists(os.path.join(directory, candidate)):
        return candidate
    idx = 1
    while True:
        candidate = f"{safe_base}-{idx:02d}{ext}"
        if not os.path.exists(os.path.join(directory, candidate)):
            return candidate
        idx += 1


# Premení zoznam 'properties' z JSON-u na slovník kód -> hodnota.
def extract_properties_map(props_raw):
    """Zjednotí properties (dict alebo list slovníkov) na slovník {KĽÚČ: hodnota}."""
    prop_map = {}
    if isinstance(props_raw, dict):
        for k, v in props_raw.items():
            prop_map[str(k).upper()] = v
    elif isinstance(props_raw, list):
        for item in props_raw:
            if isinstance(item, dict):
                code = item.get("code") or item.get("name")
                if code:
                    prop_map[str(code).upper()] = item.get("value")
    return prop_map
