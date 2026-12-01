import inspect
import json
import math
import os
import sys
import subprocess
import importlib.util
import argparse
import threading
import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
import itkdb
import ttkbootstrap as ttk
import webbrowser
import tkinter.font as tkfont
import matplotlib
matplotlib.use("TkAgg")

UI_FONT_FAMILY = "TkDefaultFont"

# Binárka z PyInstalleru prepisuje LD_LIBRARY_PATH, čo rozbíja systémové programy.
def _clean_env():
    env = dict(os.environ)
    if "LD_LIBRARY_PATH_ORIG" in env:
        env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
    else:
        env.pop("LD_LIBRARY_PATH", None)
    return env

# Zistí cez fontconfig (fc-list), ktoré fonty podporujú slovenčinu.
def _fonts_supporting_slovak():
    """Vráti množinu rodín fontov, ktoré podľa fontconfigu podporujú slovenčinu."""
    try:
        out = subprocess.run(["fc-list", ":lang=sk", "family"], capture_output=True,
                             text=True, timeout=5, env=_clean_env()).stdout
    except Exception:
        return set()
    fams = set()
    for line in out.splitlines():
        for part in line.split(","):
            part = part.strip()
            if part:
                fams.add(part)
    return fams


# Nastaví pre celé GUI font s podporou slovenskej diakritiky (vrátane fixného fontu).
def apply_unicode_font(root, size=10):
    """Nastaví font s plnou podporou diakritiky (č, ť, ž, ľ, š...) pre všetky widgety."""
    global UI_FONT_FAMILY
    available = set(tkfont.families(root))
    sk_fonts = _fonts_supporting_slovak() & available

    preferred = ("DejaVu Sans", "Noto Sans", "Liberation Sans", "Ubuntu", "Cantarell",
                 "Open Sans", "Roboto", "Segoe UI", "Arial", "Helvetica")
    family = next((f for f in preferred if f in sk_fonts), None)
    if family is None:
        cands = sorted(f for f in sk_fonts
                       if "mono" not in f.lower() and "code" not in f.lower()
                       and not f.startswith("@"))
        family = cands[0] if cands else None
    if family is None:
        family = next((f for f in preferred if f in available), None)
    if family is None:
        family = tkfont.nametofont("TkDefaultFont").actual("family")
    UI_FONT_FAMILY = family

    mono = next((f for f in ("DejaVu Sans Mono", "Noto Sans Mono", "Liberation Mono")
                 if f in available), family)

    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                 "TkCaptionFont", "TkTooltipFont", "TkIconFont", "TkSmallCaptionFont"):
        try:
            tkfont.nametofont(name).configure(family=family, size=size)
        except tk.TclError:
            pass
    try:
        tkfont.nametofont("TkFixedFont").configure(family=mono, size=size)
    except tk.TclError:
        pass
    try:
        root.option_add("*Font", (family, size))
        style = ttk.Style()
        style.configure(".", font=(family, size))
        for st in ("TLabel", "TButton", "TEntry", "TCombobox", "TCheckbutton",
                   "TRadiobutton", "TNotebook.Tab", "Treeview", "Treeview.Heading",
                   "TLabelframe.Label", "TMenubutton", "Toolbutton"):
            style.configure(st, font=(family, size))
    except Exception:
        pass
    return family


if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_JSON_FILE = ""
DEFAULT_DATA_FOLDER = os.path.join(BASE_DIR, "data")
DEFAULT_GRAPHS_FOLDER = os.path.join(os.path.dirname(DEFAULT_DATA_FOLDER), "graphs")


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

LANG = SETTINGS["language"]
LANG_CODES = ["sk", "en"]
LANG_NAMES = {"sk": "Slovenčina", "en": "English"}
_LANG_IDX = {"sk": 0, "en": 1}

# Interné kódy pre rozbaľovacie zoznamy (nezávislé od jazyka)
STATUS_CODES = ["all", "passed", "failed"]
STATUS_KEYS = ["flt_all", "flt_passed", "flt_failed"]
SORT_CODES = ["sn", "date", "type", "filename"]
SORT_KEYS = ["sort_sn", "sort_date", "sort_type", "sort_file"]
ORDER_CODES = ["asc", "desc"]
ORDER_KEYS = ["ord_asc", "ord_desc"]

# kľúč: (slovensky, anglicky)
TR = {
    # --- záložky ---
    "tab_file": (" 📄 Json inspector ", " 📄 Json inspector "),
    "tab_folder": (" 📁 Hromadná kontrola ", " 📁 Bulk check "),
    "tab_stats": (" 📊 Štatistika ", " 📊 Statistics "),
    "tab_functions": (" \u2699\ufe0f Funkcie ", " \u2699\ufe0f Functions "),
    "tab_class": (" 🔍 Class Inspector ", " 🔍 Class Inspector "),
    "tab_about": (" \u2139\ufe0f About ", " \u2139\ufe0f About "),
    "tab_settings": (" 🔧 Nastavenia ", " 🔧 Settings "),

    # --- spoločné ---
    "warn_title": ("Upozornenie", "Warning"),
    "err_title": ("Chyba", "Error"),
    "browse": ("Prehliadať...", "Browse..."),
    "open_os": ("📂 Otvoriť v systéme", "📂 Open in OS"),
    "load": ("Načítať", "Load"),
    "reload": ("Obnoviť", "Refresh"),
    "sel_class": ("Vyber triedu (Class):", "Select class:"),
    "connect_iv": ("Spojiť body (I-V)", "Connect points (I-V)"),
    "connect_hv": ("Spojiť body (HV stability)", "Connect points (HV stability)"),
    "theme_dark": ("🌙 Tmavý režim", "🌙 Dark mode"),
    "theme_light": ("\u2600\ufe0f Svetlý režim", "\u2600\ufe0f Light mode"),

    # --- vyhľadávací dialóg ---
    "find_title": ("🔍 Vyhľadávanie v JSON (Ctrl+F)", "🔍 Search in JSON (Ctrl+F)"),
    "find_label": ("Hľadať text:", "Search text:"),
    "find_prev": ("◀ Predchádzajúci", "◀ Previous"),
    "find_next": ("Ďalší ▶", "Next ▶"),
    "find_close": ("Zatvoriť", "Close"),
    "find_none": ("Nenájdené žiadne zhody.", "No matches found."),
    "find_found": ("Nájdené: {i} / {n}", "Found: {i} / {n}"),

    # --- kontextové menu ---
    "ctx_sn": ("📋 Kopírovať sériové číslo (SN)", "📋 Copy serial number (SN)"),
    "ctx_name": ("📄 Kopírovať názov súboru", "📄 Copy file name"),
    "ctx_path": ("📂 Kopírovať celú cestu k súboru", "📂 Copy full file path"),

    # --- záložka Json inspector ---
    "file_frame": (" Načítanie súboru ", " Load file "),
    "file_label": ("Súbor / Cesta:", "File / Path:"),
    "sel_frame": (" Výber sekcie / triedy z JSON súboru ", " Select section / class from JSON file "),
    "btn_find": ("🔍 Hľadať (Ctrl+F)", "🔍 Search (Ctrl+F)"),
    "btn_plot": ("📈 Vytvoriť graf", "📈 Create graph"),
    "detail_frame": (" Detail súboru (Stlačte Ctrl+F pre vyhľadávanie v texte) ", " File detail (Press Ctrl+F to search in text) "),
    "dlg_choose_json": ("Vyberte JSON súbor", "Select JSON file"),
    "st_pass": ("✓ TEST PREŠIEL (PASSED)", "✓ TEST PASSED"),
    "st_fail": ("✗ TEST NEPREŠIEL (FAILED)", "✗ TEST FAILED"),
    "st_unknown": ("? STAV NEZNÁMY / NETESTOVANÉ", "? STATUS UNKNOWN / NOT TESTED"),
    "msg_enter_path": ("Zadajte názov alebo cestu k súboru.", "Enter a file name or path."),
    "msg_file_missing": ("Súbor '{p}' neexistuje!", "File '{p}' does not exist!"),
    "err_processing": ("Chyba spracovania", "Processing error"),
    "msg_load_fail": ("Nepodarilo sa načítať JSON súbor:\n{e}", "Failed to load JSON file:\n{e}"),
    "sec_summary": ("-- Súhrn --", "-- Summary --"),
    "sec_full": ("-- Celý JSON --", "-- Full JSON --"),
    "sum_title": ("=== ŠTRUKTÚROVANÝ PREHĽAD SÚBORU ===", "=== STRUCTURED FILE OVERVIEW ==="),
    "sum_id": ("ID Testu: {v}", "Test ID: {v}"),
    "sum_date": ("Dátum / Čas: {v}", "Date / Time: {v}"),
    "p_pass": ("PASSED (Prešiel)", "PASSED"),
    "p_fail": ("FAILED (Neprešiel)", "FAILED"),
    "p_na": ("N/A (Neuvedené)", "N/A (Not specified)"),
    "sum_result": ("Výsledok testu: {v}", "Test result: {v}"),
    "sum_type": ("Typ Testu: {v}", "Test type: {v}"),
    "sum_sn": ("Sériové číslo (SN): {v}", "Serial number (SN): {v}"),
    "sum_method": ("Recovery Metóda: {v}", "Recovery method: {v}"),
    "sum_duration": ("Trvanie testu (Duration): {v}", "Test duration: {v}"),
    "sum_sections": ("\n--- Dostupné sekcie / triedy v súbore ---", "\n--- Available sections / classes in file ---"),
    "hdr_overall": ("=== VŠEOBECNÉ INFORMÁCIE (Overall) ===\n\n", "=== GENERAL INFORMATION (Overall) ===\n\n"),
    "hdr_section": ("=== TRIEDA / SEKCIA: {v} ===\n\n", "=== CLASS / SECTION: {v} ===\n\n"),

    # --- grafy ---
    "msg_graph_load_first": ("Najprv načítajte JSON súbor.", "Load a JSON file first."),
    "msg_no_results": ("V načítanom súbore sa nenachádza sekcia 'results'.", "The loaded file has no 'results' section."),
    "err_library": ("Chyba knižnice", "Library error"),
    "msg_matplotlib": (
        "Na vykreslenie grafu je potrebná knižnica 'matplotlib'.\nNainštalujte ju v termináli pomocou: pip install matplotlib",
        "The 'matplotlib' library is required to draw the graph.\nInstall it in the terminal with: pip install matplotlib"),
    "msg_pick_curve": ("Zvoľte aspoň jednu krivku na vykreslenie (CURRENT alebo CURRENT_RMS).",
                       "Select at least one curve to plot (CURRENT or CURRENT_RMS)."),
    "err_data": ("Chyba dát", "Data error"),
    "msg_no_quantity": ("Zvolená veličina (CURRENT / CURRENT_RMS) sa v tomto súbore nenachádza.",
                        "The selected quantity (CURRENT / CURRENT_RMS) is not present in this file."),
    "msg_no_valid_plot": ("V sekcii 'results' sa nenájdu platné dáta pre graf (I-V ani HV stability).",
                          "No valid graph data found in 'results' (neither I-V nor HV stability)."),
    "plot_iv_curve": ("I-V Charakteristika", "I-V characteristic"),
    "plot_iv_title": ("Volt-Ampérová charakteristika (I-V)", "Current-voltage characteristic (I-V)"),
    "plot_ylabel_ps": ("Current [nA] (z PS_CURRENT)", "Current [nA] (from PS_CURRENT)"),
    "plot_date": ("Dátum: {v}", "Date: {v}"),
    "plot_status": ("Stav: {v}", "Status: {v}"),
    "plot_duration": (" | Trvanie: {v}", " | Duration: {v}"),
    "plot_method_line": ("λ Metóda: {m}{dur} | Dátum: {d} |", "λ Method: {m}{dur} | Date: {d} |"),
    "plot_method_line2": ("λ Metóda: {m} | Trvanie: {dur} | Dátum: {d} | Posun: 0V",
                          "λ Method: {m} | Duration: {dur} | Date: {d} | Shift: 0V"),
    "plot_hv_line": ("HV stability: Vset: {v} V | Trvanie: {dur} | Dátum: {d} |",
                     "HV stability: Vset: {v} V | Duration: {dur} | Date: {d} |"),
    "plot_hv_line2": ("HV stability: Vset: {v} V | Trvanie: {dur} | Dátum: {d} | Posun: 0V",
                      "HV stability: Vset: {v} V | Duration: {dur} | Date: {d} | Shift: 0V"),
    "hv_frame": (" HV stability graf (CURRENT / CURRENT_RMS platia iba pre HV stability) ",
                 " HV stability graph (CURRENT / CURRENT_RMS apply to HV stability only) "),
    "hv_current": ("HV stability graf: CURRENT", "HV stability graph: CURRENT"),
    "hv_rms": ("HV stability graf: CURRENT_RMS", "HV stability graph: CURRENT_RMS"),
    "same_window": ("Jedno okno (I-V + HV stability)", "Single window (I-V + HV stability)"),
    "plot_title_sn": ("Modul SN: {sn} — I-V charakteristiky", "Module SN: {sn} — I-V characteristics"),
    "plot_title_cmp": ("Porovnanie I-V charakteristík", "I-V characteristics comparison"),
    "plot_vbd_shift": ("Posun VBD{s}: {d}", "VBD shift{s}: {d}"),
    "msg_hv_pick_curve": ("Pre HV stability graf zvoľte aspoň jednu krivku (CURRENT alebo CURRENT_RMS).",
                          "For the HV stability graph select at least one curve (CURRENT or CURRENT_RMS)."),
    "msg_no_quantity_folder": ("Zvolená veličina sa v označených súboroch nenachádza.",
                               "The selected quantity is not present in the selected files."),
    "msg_no_valid_folder": ("V označených súboroch sa nenájdu žiadne platné dáta na zobrazenie.",
                            "No valid data to display in the selected files."),

    # --- záložka Hromadná kontrola ---
    "folder_frame": (" Nastavenie priečinka (Dáta) ", " Folder settings (Data) "),
    "folder_label": ("Priečinok dát:", "Data folder:"),
    "graphs_folder_frame": (" Nastavenie priečinka pre grafy ", " Graphs folder settings "),
    "graphs_folder_label": ("Priečinok grafov:", "Graphs folder:"),
    "dlg_choose_graphs_folder": ("Vyberte priečinok pre ukladanie grafov", "Select folder for saving graphs"),
    "loaded_files_count": ("Načítané súbory: {n} (.json)   |   Moduly: {m}",
                           "Loaded files: {n} (.json)   |   Modules: {m}"),
    "loaded_files_none": ("Načítané súbory: 0 (.json)", "Loaded files: 0 (.json)"),
    "err_open_dir": ("Nepodarilo sa otvoriť priečinok:\n{e}", "Failed to open folder:\n{e}"),
    "scan_btn": ("🔄 Načítať znova", "🔄 Reload"),
    "expand_all": ("➕ Rozbaliť všetko", "➕ Expand all"),
    "collapse_all": ("➖ Zbaliť všetko", "➖ Collapse all"),
    "filter_frame": (" Vyhľadávanie, Filtrovanie & Zoraďovanie ", " Search, Filter & Sort "),
    "flt_search": ("🔍 Vyhľadať:", "🔍 Search:"),
    "flt_status": ("🚦 Stav:", "🚦 Status:"),
    "flt_all": ("Všetky moduly", "All modules"),
    "flt_passed": ("Iba prešlé (ALL PASSED)", "Only passed (ALL PASSED)"),
    "flt_failed": ("Iba zlyhané (FAILED)", "Only failed (FAILED)"),
    "only_recovery": ("\U0001F6E0\ufe0f Len 'Module Recovery'", "\U0001F6E0\ufe0f Only 'Module Recovery'"),
    "only_hv": ("⚡ Len 'HvStability'", "⚡ Only 'HvStability'"),
    "sort_label": ("📊 Zoradiť:", "📊 Sort by:"),
    "sort_sn": ("Sériového čísla (SN)", "Serial number (SN)"),
    "sort_date": ("Dátumu / Času", "Date / Time"),
    "sort_type": ("Typu testu", "Test type"),
    "sort_file": ("Názvu súboru", "File name"),
    "ord_asc": ("Vzostupne (A-Z)", "Ascending (A-Z)"),
    "ord_desc": ("Zostupne (Z-A)", "Descending (Z-A)"),
    "graph_frame": (" 📈 Hromadný graf: Výber & Legendy ", " 📈 Bulk graph: Selection & Legends "),
    "sel_all": ("☑ Označiť všetko", "☑ Select all"),
    "desel_all": ("☐ Odoznačiť všetko", "☐ Deselect all"),
    "plot_multi": ("📈 Vykresliť označené testy v grafe", "📈 Plot selected tests"),
    "loading": ("Načítavam...", "Loading..."),
    "table_frame": (" Zoznam testov ", " Test list "),
    "col_module": (" Modul / SN", " Module / SN"),
    "col_select": ("Výber (☑)", "Select (☑)"),
    "col_file": ("Názov Súboru", "File name"),
    "col_type": ("Typ Testu", "Test type"),
    "col_date": ("Dátum / Čas", "Date / Time"),
    "col_passed": ("Výsledok (Passed)", "Result (Passed)"),
    "err_folder_missing": ("\u26a0\ufe0f Priečinok '{p}' neexistuje!", "\u26a0\ufe0f Folder '{p}' does not exist!"),
    "err_no_json": ("V priečinku '{p}' sa nenachádzajú žiadne .json súbory.", "No .json files found in folder '{p}'."),
    "dlg_choose_folder": ("Vyberte priečinok s JSON súbormi", "Select folder with JSON files"),
    "unknown_module": ("Neznámy Modul", "Unknown module"),
    "load_error_module": ("Chyba Načítania", "Load error"),
    "file_error": ("Chyba súboru", "File error"),
    "mod_failed": ("✗ FAILED ({p}/{t} Prešlo)", "✗ FAILED ({p}/{t} passed)"),
    "module_node": ("📦 Modul: {sn}", "📦 Module: {sn}"),
    "n_tests": ("({n} testov)", "({n} tests)"),
    "row_pass": ("✓ PASSED (Prešiel)", "✓ PASSED"),
    "row_fail": ("✗ FAILED (Neprešiel)", "✗ FAILED"),
    "stats": (
        "Zobrazené Moduly: {m}   |   Súbory: {f}   |   ✓ PASSED: {p}   |   ✗ FAILED: {fa}   |   ? Neznáme: {u}",
        "Modules shown: {m}   |   Files: {f}   |   ✓ PASSED: {p}   |   ✗ FAILED: {fa}   |   ? Unknown: {u}"),
    "copy_title": ("Kopírovanie", "Copy"),
    "copied_sn": ("Sériové číslo ' {v} ' bolo skopírované.", "Serial number ' {v} ' was copied."),
    "copied_name": ("Názov súboru ' {v} ' bol skopírovaný.", "File name ' {v} ' was copied."),
    "copied_path": ("Cesta k súboru bola skopírovaná:\n{v}", "File path was copied:\n{v}"),
    "msg_select_files": ("Označte najprv súbory pomocou políčok ☑ v tabuľke alebo vyberte riadky v tabuľke!",
                         "First check files using the ☑ boxes in the table, or select rows in the table!"),

    # --- záložka Funkcie ---
    "user_frame": (" Aktuálny používateľ ", " Current user "),
    "auth_frame": (" Autentifikácia & Načítanie funkcií ", " Authentication & Loading functions "),
    "show_codes": ("Zobraziť access kódy", "Show access codes"),
    "login_btn": ("Overiť & Načítať funkcie.py", "Verify & Load funkcie.py"),
    "avail_frame": (" Dostupné funkcie z funkcie.py ", " Available functions from funkcie.py "),
    "sel_fn": ("Vyber funkciu:", "Select function:"),
    "fn_args": ("Argumenty (oddelené čiarkou):", "Arguments (comma-separated):"),
    "fn_args_hint": ("Napr.: args (k dispozícii sú: client, args, verbose, bad_connection, w_data)",
                     "E.g.: args (available: client, args, verbose, bad_connection, w_data)"),
    "fn_desc_label": ("Popis funkcie:", "Function description:"),
    "fn_exec": ("Spustiť zvolenú funkciu", "Run selected function"),
    "fn_ready": ("Stav: Pripravené", "Status: Ready"),
    "fn_running": ("Stav: ⏳ Funkcia prebieha...", "Status: ⏳ Function is running..."),
    "fn_done": ("Stav: ✅ Hotovo", "Status: ✅ Done"),
    "fn_error": ("Stav: ❌ Chyba", "Status: ❌ Error"),
    "msg_codes": ("Zadajte oba Access kódy.", "Enter both Access codes."),
    "msg_fn_file_missing": ("Súbor 'funkcie.py' nebol nájdený v priečinku aplikácie!",
                            "File 'funkcie.py' was not found in the application folder!"),
    "ok_title": ("Úspech", "Success"),
    "msg_auth_ok": ("Autentifikácia prebehla úspešne a funkcie boli načítané!",
                    "Authentication succeeded and the functions were loaded!"),
    "auth_fail": ("Autentifikácia alebo načítanie zlyhalo:\n{e}", "Authentication or loading failed:\n{e}"),
    "no_doc_fn": ("Bez popisu (docstring).", "No description (docstring)."),
    "fn_desc_fmt": ("Funkcia: {fn}\n\nPopis:\n{doc}", "Function: {fn}\n\nDescription:\n{doc}"),
    "msg_pick_fn": ("Zvoľte platnú funkciu zo zoznamu.", "Select a valid function from the list."),
    "result_title": ("Výsledok", "Result"),
    "fn_success_msg": ("Funkcia '{fn}' úspešne prebehla.\nVýsledok: {r}", "Function '{fn}' finished successfully.\nResult: {r}"),
    "err_fn_exec": ("Chyba pri vykonávaní funkcie '{fn}':\n{e}", "Error while running function '{fn}':\n{e}"),

    # --- záložka Class Inspector ---
    "class_frame": (" Inšpekcia tried v modulegazda ", " Class inspection in modulegazda "),
    "class_detail": ("Detail vybranej class:", "Selected class detail:"),
    "cls_module_missing": (
        "ERROR: Modul 'modulegazda' nebol nájdený!\nUistite sa, že súbor 'modulegazda.py' je v rovnakom priečinku ako tento skript.",
        "ERROR: Module 'modulegazda' was not found!\nMake sure the file 'modulegazda.py' is in the same folder as this script."),
    "cls_none": ("V module 'modulegazda' sa nenachádzajú žiadne triedy.", "No classes found in module 'modulegazda'."),
    "cls_no_doc": ("Bez dokumentácie (docstring).", "No documentation (docstring)."),
    "cls_header": ("=== TRIEDA: {n} ===", "=== CLASS: {n} ==="),
    "cls_inherits": ("Dedičnosť od: {v}", "Inherits from: {v}"),
    "cls_doc_hdr": ("\n--- Dokumentácia ---", "\n--- Documentation ---"),
    "cls_methods_hdr": ("\n--- Metódy ({n}) ---", "\n--- Methods ({n}) ---"),
    "cls_no_methods": ("Žiadne metódy.", "No methods."),
    "cls_attrs_hdr": ("\n--- Atribúty / Polia ({n}) ---", "\n--- Attributes / Fields ({n}) ---"),
    "cls_no_attrs": ("Žiadne špeciálne atribúty.", "No special attributes."),

    # --- záložka About ---
    "about_frame": (" O aplikácii & Prehľad ovládania ", " About & Controls overview "),
    "about_text": (
        "=== 📄 1. JSON INSPECTOR ===\n"
        "• Načítanie súboru: Možnosť zadať cestu ručne alebo vybrať JSON súbor cez tlačidlo „Prehliadať...“.\n"
        "• Výber sekcie/triedy: Zobrazenie konkrétnych častí JSON súboru (Súhrn, Overall, Celý JSON alebo špecifické triedy).\n"
        "• Vizuálny stav testu: Farebné označenie, či test prešiel (PASSED) alebo zlyhal (FAILED).\n"
        "• Vyhľadávanie (Ctrl+F): Pokročilé vyhľadávanie reťazcov v texte JSON súboru s podsvietením zhôd.\n"
        "• Vykreslenie grafu: Generovanie I-V charakteristiky alebo priebehu HV stability (CURRENT / CURRENT_RMS, spájanie bodov).\n"
        "\n"
        "=== 📁 2. HROMADNÁ KONTROLA ===\n"
        "• Prehľad všetkých JSON súborov z priečinka dát zoskupených podľa sériového čísla (SN) modulu.\n"
        "• Rozbaľovanie / zbaľovanie modulov, vyhľadávanie, stavové filtre a filtre „Len 'Module Recovery'“ / „Len 'HvStability'“.\n"
        "• Zoraďovanie (s formátom dátumu dd/mm/yyyy a predvoleným zoradením zostupne) a zaškrtávanie pre hromadné vykresľovanie testov.\n"
        "\n"
        "=== \u2699\ufe0f 3. FUNKCIE ===\n"
        "• Autentifikácia pomocou Access Code 1 & Access Code 2.\n"
        "• Dynamické načítanie funkcií zo súboru funkcie.py.\n"
        "\n"
        "=== 🔍 4. CLASS INSPECTOR ===\n"
        "• Inšpekcia tried v module modulegazda.\n"
        "\n"
        "=== \u2139\ufe0f 5. ABOUT ===\n"
        "• Informácie o aplikácii a prehľad ovládania.\n"
        "\n"
        "=== 🔧 6. NASTAVENIA ===\n"
        "• Výber jazyka aplikácie (slovenčina / angličtina) a prepínanie tmavého / svetlého režimu.\n"
        "• Nastavenie priečinka dát (s počtom načítaných súborov) a priečinka pre ukladanie grafov s priamym otvorením v systéme.\n"
        "• Zapnutie / vypnutie prepínačov popisov grafu (SN, Dátum, Stav, VBD) v hromadnej kontrole.\n"
        "• Všetky nastavenia sa automaticky ukladajú do súboru settings.json.\n"
        "\n"
        "=== 🌐 7. GIT ===\n"
        "• Link pre GitLab MFFUK: https://gitlab.mff.cuni.cz/gazdag/itk-gazdagui\n"
        "• Link pre GitHub: https://github.com/Gairu8s/Gazda-sfg-itk",

        "=== 📄 1. JSON INSPECTOR ===\n"
        "• Loading a file: Enter the path manually or choose a JSON file with the \"Browse...\" button.\n"
        "• Section/class selection: Shows specific parts of the JSON file (Summary, Overall, Full JSON or specific classes).\n"
        "• Visual test status: Colour label showing whether the test passed (PASSED) or failed (FAILED).\n"
        "• Search (Ctrl+F): Advanced string search in the JSON text with highlighted matches.\n"
        "• Graph: Generates the I-V characteristic or the HV stability trend (CURRENT / CURRENT_RMS, connecting points).\n"
        "\n"
        "=== 📁 2. BULK CHECK ===\n"
        "• Overview of all JSON files from the data folder, grouped by module serial number (SN).\n"
        "• Expand / collapse modules, search, status filters and \"Only 'Module Recovery'\" / \"Only 'HvStability'\" filters.\n"
        "• Sorting (date format dd/mm/yyyy, descending by default) and check boxes for bulk plotting of tests.\n"
        "\n"
        "=== \u2699\ufe0f 3. FUNCTIONS ===\n"
        "• Authentication using Access Code 1 & Access Code 2.\n"
        "• Dynamic loading of functions from the funkcie.py file.\n"
        "\n"
        "=== 🔍 4. CLASS INSPECTOR ===\n"
        "• Inspection of classes in the modulegazda module.\n"
        "\n"
        "=== \u2139\ufe0f 5. ABOUT ===\n"
        "• Information about the application and controls overview.\n"
        "\n"
        "=== 🔧 6. SETTINGS ===\n"
        "• Application language selection (Slovak / English) and dark / light mode switch.\n"
        "• Data folder settings (showing loaded file count) and graphs folder settings with direct OS folder opening.\n"
        "• Show / hide the graph label toggles (SN, Date, Status, VBD) in the bulk check.\n"
        "• All settings are automatically stored in the settings.json file.\n"
        "\n"
        "=== 🌐 7. GIT ===\n"
        "• Link for GitLab MFFUK: https://gitlab.mff.cuni.cz/gazdag/itk-gazdagui\n"
        "• Link for GitHub: https://github.com/Gairu8s/Gazda-sfg-itk"),

    # --- záložka Nastavenia ---
    "set_lang_frame": (" Jazyk & Vzhľad ", " Language & Appearance "),
    "set_lang_label": ("Jazyk aplikácie:", "Application language:"),
    "set_theme_label": ("Farebný režim:", "Color theme:"),
    "set_graph_frame": (" Hromadný graf ", " Bulk graph "),
    "set_label_opts": ("Zobraziť prepínače popisov grafu (SN, Dátum, Stav, VBD)",
                       "Show graph label toggles (SN, Date, Status, VBD)"),
    "set_label_hint": ("Prepínače sa zobrazia v záložke Hromadná kontrola pri hromadnom grafe a určujú, čo sa zobrazí v legende.",
                       "The toggles appear in the Bulk check tab next to the bulk graph and control what is shown in the legend."),
    "set_stat_frame": (" Parametre odhadu (stat) ", " Estimator parameters (stat) "),
    "set_stat_save": ("💾 Uložiť parametre do JSON", "💾 Save parameters to JSON"),
    "lbl_sn": ("SN", "SN"),
    "lbl_date": ("Dátum", "Date"),
    "lbl_status": ("Stav", "Status"),
    "lbl_vbd": ("VBD", "VBD"),

    # --- záložka Štatistika ---
    "st_alias_frame": (" 🔗 Ekvivalentné názvy metód & Ignorované testy ", " 🔗 Equivalent method names & Ignored tests "),
    "st_alias_hint": ("Jedna skupina na riadok, názvy oddeľ znakom = (prvý názov je hlavný). "
                      "Veľkosť písmen sa ignoruje, riadky začínajúce # sa preskočia.",
                      "One group per line, separate names with = (the first name is the main one). "
                      "Case is ignored, lines starting with # are skipped."),
    "st_ignore_label": ("🚫 Ignorované testy / metódy (názvy oddelené čiarkou alebo novým riadkom):",
                        "🚫 Ignored tests / methods (names separated by comma or new line):"),
    "st_alias_save": ("💾 Uložiť a prepočítať", "💾 Save & recalculate"),
    "st_plot_metrics": ("📊 Graf úspešnosti a pomoci", "📊 Plot success & help graph"),
    "st_plot_title": ("Porovnanie metrík podľa metódy (s Wilsonovým intervalom spoľahlivosti)",
                      "Comparison of metrics by method (with Wilson confidence interval)"),
    "st_leg_success": ("Úspešnosť (vrátane ostalo OK)", "Success rate (incl. stayed OK)"),
    "st_leg_help": ("Pomoc pri FAILED (hlavná účinnosť)", "Help when FAILED (main efficacy)"),
    "st_leg_after": ("PASSED po recovery (všetky po)", "PASSED after recovery (all after)"),
    "st_leg_ci": ("Wilsonov interval (z = {z})", "Wilson interval (z = {z})"),
    "st_leg_stat": ("Dolný odhad: úspešnosť", "Lower bound: success rate"),
    "st_leg_stat_help": ("Dolný odhad: pomoc pri FAILED", "Lower bound: help when FAILED"),
    "st_leg_stat_after": ("Dolný odhad: PASSED po recovery", "Lower bound: PASSED after recovery"),
    "st_stat_title": ("Dolný Wilsonov odhad (3 metriky) podľa metódy", "Wilson lower bound (3 metrics) by method"),
    "st_axis_counts": ("{name}\n(celkom: {tot} | neúplné: {inc})", "{name}\n(total: {tot} | incomplete: {inc})"),
    "st_scope_label": ("Rozsah:", "Scope:"),
    "st_scope_all": ("Všetky recovery zásahy", "All recovery interventions"),
    "st_scope_last": ("Len posledný recovery na module", "Only the last recovery per module"),
    "st_include_hv": ("Zahrnúť HV stability testy ako zásah", "Include HV stability tests as intervention"),
    "st_hv_name": ("HV stability", "HV stability"),
    "st_refresh": ("🔄 Prepočítať", "🔄 Recalculate"),
    "st_result_frame": (" 📈 Výsledky podľa metódy ", " 📈 Results by method "),
    "st_col_method": ("🧪 Metóda", "🧪 Method"),
    "st_col_count": ("Počet", "Count"),
    "st_col_improved": ("✅ Zlepšilo", "✅ Improved"),
    "st_col_kept": ("🟢 Ostalo OK", "🟢 Stayed OK"),
    "st_col_worse": ("🔴 Zhoršilo", "🔴 Got worse"),
    "st_col_still": ("⚪ Stále FAILED", "⚪ Still FAILED"),
    "st_col_unknown": ("❔ Neúplné dáta", "❔ Incomplete"),
    "st_col_success": ("🎯 Úspešnosť", "🎯 Success rate"),
    "st_col_help": ("💊 Pomoc pri FAILED", "💊 Help when FAILED"),
    "st_col_after_pass": ("📈 PASSED po recovery", "📈 PASSED after recovery"),
    "st_total": ("Σ Spolu", "Σ Total"),
    "st_summary": ("📊 Zásahov: {n} | z toho HV stability testov: {h} | Modulov: {m} | Vyhodnotených: {e}",
                   "📊 Interventions: {n} | of which HV stability tests: {h} | Modules: {m} | Evaluated: {e}"),
    "st_legend": ("ℹ️ Úspešnosť zahŕňa aj „Ostalo OK“ (moduly OK už pred zásahom). "
                  "O účinnosti metódy vypovedá najmä „Pomoc pri FAILED“ = zlepšilo / (zlepšilo + stále FAILED). "
                  "Pozn.: Udalosti nie sú nezávislé a metódy sa nenasadzujú náhodne — ide o popisný prehľad pozorovaní.",
                  "ℹ️ Success rate also includes 'Stayed OK' (modules already OK before intervention). "
                  "Method efficacy is best reflected by 'Help when FAILED' = improved / (improved + still FAILED). "
                  "Note: Events are not independent and methods are not assigned randomly — this is an observational summary."),
    "st_no_data": ("Žiadne recovery zásahy v načítaných dátach.", "No recovery interventions in the loaded data."),
    "st_detail_frame": (" 🗂 Detail zásahov vybranej metódy ", " 🗂 Interventions of the selected method "),
    "st_d_sn": ("Modul (SN)", "Module (SN)"),
    "st_d_date": ("Dátum zásahu", "Intervention date"),
    "st_d_method": ("Pôvodný názov metódy", "Original method name"),
    "st_d_before": ("Test pred", "Test before"),
    "st_d_after": ("Test po", "Test after"),
    "st_d_result": ("Výsledok", "Result"),
    "st_d_file": ("Súbor testu", "Test file"),
    "st_m_cell": ("📋 Kopírovať túto bunku", "📋 Copy this cell"),
    "st_m_sn": ("📋 Kopírovať SN", "📋 Copy SN"),
    "st_m_raw": ("📋 Kopírovať pôvodný názov metódy", "📋 Copy original method name"),
    "st_m_main": ("📋 Kopírovať hlavný názov metódy", "📋 Copy main method name"),
    "st_m_file": ("📄 Kopírovať názov súboru", "📄 Copy file name"),
    "st_m_rows": ("📑 Kopírovať vybrané riadky", "📑 Copy selected rows"),
    "st_m_open": ("🔍 Otvoriť test v Json inspectore", "🔍 Open test in Json inspector"),
    "st_m_open_before": ("⏮ Otvoriť test PRED zásahom", "⏮ Open test BEFORE intervention"),
    "st_m_open_after": ("⏭ Otvoriť test PO zásahu", "⏭ Open test AFTER intervention"),
    "st_m_method": ("📋 Kopírovať názov metódy", "📋 Copy method name"),
    "st_copied": ("✔ Skopírované: {v}", "✔ Copied: {v}"),
    "st_no_file": ("Súbor testu sa nenašiel.", "Test file not found."),
    "st_res_improved": ("✅ zlepšilo", "✅ improved"),
    "st_res_kept": ("🟢 ostalo OK", "🟢 stayed OK"),
    "st_res_worse": ("🔴 zhoršilo", "🔴 got worse"),
    "st_res_still": ("⚪ stále FAILED", "⚪ still FAILED"),
    "st_res_unknown": ("❔ neúplné dáta", "❔ incomplete"),
}

# spätné vyhľadávanie: text (sk aj en) -> kľúč; používa sa pri prepnutí jazyka
REV = {}
for _k, _v in TR.items():
    for _t in _v:
        REV.setdefault(_t, _k)


# Vráti text pre daný kľúč v aktuálnom jazyku (voliteľne s dosadením hodnôt cez format).
def tr(key, **kw):
    entry = TR.get(key)
    if entry is None:
        return key
    text = entry[_LANG_IDX.get(LANG, 0)]
    return text.format(**kw) if kw else text


# Vytvorí klienta itkdb a prihlási používateľa pomocou dvoch prístupových kódov.
def login(code1, code2):
    client = itkdb.Client()
    client.user._access_code1 = code1
    client.user._access_code2 = code2
    client.user.authenticate()
    return client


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


# Vytiahne z HV stability záznamu prúdy (CURRENT, CURRENT_RMS), časovú os a parametre testu.
def extract_hv_stability_data(data):
    """
    Spracuje dáta pre HV stability test a vráti slovník:
    {
        "time_vals": list[float],
        "current_vals": list[float] | None,
        "current_rms_vals": list[float] | None,
        "xlabel": str,
        "ylabel": str,
        "set_voltage": Any,
        "test_time": Any,
        "interval": float,
        "ps_ilimit": float | None,
    }
    """
    if not isinstance(data, dict):
        return None

    results = data.get("results")
    props_map = extract_properties_map(data.get("properties"))

    current_vals = None
    current_rms_vals = None
    ylabel = "Current"

    # Prevedie zoznam na absolútne hodnoty čísel; neplatné hodnoty preskočí.
    def _to_float_list(raw):
        if not isinstance(raw, list):
            return None
        out = []
        for x in raw:
            if x is not None:
                try:
                    out.append(abs(float(x)))
                except (TypeError, ValueError):
                    pass
        return out if out else None

    if isinstance(results, dict):
        for k, v in results.items():
            ku = str(k).upper()
            if ku in ("CURRENT_RMS", "I_RMS", "RMS_CURRENT"):
                current_rms_vals = _to_float_list(v)
            elif ku in ("CURRENT", "I", "PS_CURRENT", "HV_CURRENT"):
                current_vals = _to_float_list(v)
    elif isinstance(results, list):
        for item in results:
            if not isinstance(item, dict):
                continue
            code = str(item.get("code", "")).upper()
            name = str(item.get("name", ""))
            val = item.get("value")
            if code in ("CURRENT_RMS", "I_RMS", "RMS_CURRENT"):
                current_rms_vals = _to_float_list(val)
            elif code in ("CURRENT", "I", "PS_CURRENT", "HV_CURRENT"):
                current_vals = _to_float_list(val)
                if name:
                    ylabel = name

    if current_vals is None and current_rms_vals is None:
        return None

    n_pts = max(
        len(current_vals) if current_vals else 0,
        len(current_rms_vals) if current_rms_vals else 0,
    )

    interval_raw = props_map.get("MEASUREMENT_INTERVAL")
    try:
        interval_val = float(interval_raw) if interval_raw is not None else 1.0
        if interval_val <= 0:
            interval_val = 1.0
    except (TypeError, ValueError):
        interval_val = 1.0

    time_vals = [i * interval_val for i in range(n_pts)]

    ilimit_raw = props_map.get("PS_ILIMIT")
    try:
        ilimit_val = float(ilimit_raw) if ilimit_raw is not None else None
    except (TypeError, ValueError):
        ilimit_val = None

    return {
        "time_vals": time_vals,
        "current_vals": current_vals,
        "current_rms_vals": current_rms_vals,
        "xlabel": "Time [s]",
        "ylabel": ylabel,
        "set_voltage": props_map.get("SET_VOLTAGE"),
        "test_time": props_map.get("TEST_TIME"),
        "interval": interval_val,
        "ps_ilimit": ilimit_val,
    }


# Rozpozná, či ide o záznam HV stability testu.
def is_hv_stability_record(data, filename=""):
    """Rozpozná, či ide o HV stability záznam."""
    if not isinstance(data, dict):
        return False
    tt = data.get("testType")
    tt_str = ""
    if isinstance(tt, dict):
        tt_str = f"{tt.get('code', '')} {tt.get('name', '')}".upper()
    elif isinstance(tt, str):
        tt_str = tt.upper()

    if "STABILITY" in tt_str or "HVSTABILITY" in tt_str or "STABILITY" in filename.upper():
        return True

    results = data.get("results")
    if isinstance(results, dict):
        keys_upper = {str(k).upper() for k in results.keys()}
        if "CURRENT_RMS" in keys_upper or ("CURRENT" in keys_upper and "VOLTAGE" not in keys_upper):
            return True

    return False


# Prevedie hodnotu "passed" z JSON-u na True / False / None (neznáme).
def _to_pass(value):
    if value is True or str(value).lower() == "true":
        return True
    if value is False or str(value).lower() == "false":
        return False
    return None


# Prevedie zoznam na absolútne hodnoty (záporný prúd sa preklopí do kladnej časti), voliteľne ho prenásobí.
def _abs_float_list(raw, scale=1.0):
    """Vráti zoznam absolútnych hodnôt (záporný prúd sa preklopí do kladnej časti)."""
    out = []
    for x in raw:
        try:
            out.append(abs(float(x)) * scale)
        except (TypeError, ValueError):
            out.append(float("nan"))
    return out


# Z 'results' vytiahne napätie, prúd (absolútne hodnoty), VBD a popisy osí pre I-V graf.
def extract_iv_data_from_results(results_list):
    """
    Spracuje výsledky z JSONu a vráti tuple:
    (voltage_vals, current_vals, vbd_val, xlabel, ylabel)
    Napätie preklápa na absolútnu hodnotu a RHD ignoruje.
    """
    voltage_vals = None
    current_vals = None
    vbd_val = None

    xlabel = "Voltage [V]"
    ylabel = "Current [nA]"

    if not isinstance(results_list, list):
        return None, None, None, xlabel, ylabel

    for item in results_list:
        if not isinstance(item, dict):
            continue

        code = str(item.get("code", "")).upper()
        name = str(item.get("name", ""))
        val = item.get("value")

        if code in ("VOLTAGE", "V") and isinstance(val, list):
            voltage_vals = []
            for x in val:
                try:
                    voltage_vals.append(abs(float(x)))
                except (TypeError, ValueError):
                    pass
            if name:
                xlabel = name

        elif code in ("CURRENT", "I") and isinstance(val, list):
            current_vals = _abs_float_list(val)
            if name:
                ylabel = name
        elif code in ("PS_CURRENT", "PS_I") and isinstance(val, list) and current_vals is None:
            if "[UA]" in name.upper() or "uA" in name:
                current_vals = _abs_float_list(val, 1000.0)
                ylabel = tr("plot_ylabel_ps")
            else:
                current_vals = _abs_float_list(val)
                ylabel = name or "PS Current"

        elif code == "VBD":
            if isinstance(val, (int, float)) and abs(val) < 1e6:
                vbd_val = abs(val)
            else:
                vbd_val = None

    return voltage_vals, current_vals, vbd_val, xlabel, ylabel


# Vyhľadávacie okno pre hľadanie textu v zobrazenom JSON-e.
class FindDialog(tk.Toplevel):
    """Okno pre vyhľadávanie v JSON texte (Ctrl+F)."""
    # Vytvorí vyhľadávacie okno (Ctrl+F) pre textové pole s JSON-om.
    def __init__(self, parent, text_widget):
        super().__init__(parent)
        self.parent = parent
        self.text_widget = text_widget
        self.title(tr("find_title"))
        self.geometry("420x150")
        self.resizable(False, False)
        self.transient(parent)

        self.matches = []
        self.current_index = -1

        frame = ttk.Frame(self, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=tr("find_label")).grid(row=0, column=0, sticky="w", pady=5)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.on_search_change)

        self.entry = ttk.Entry(frame, textvariable=self.search_var, width=28)
        self.entry.grid(row=0, column=1, columnspan=2, sticky="ew", pady=5, padx=5)
        self.entry.focus_set()

        self.lbl_status = ttk.Label(frame, text="", font=(UI_FONT_FAMILY, 9, "italic"))
        self.lbl_status.grid(row=1, column=0, columnspan=3, sticky="w", pady=2)

        btn_prev = ttk.Button(frame, text=tr("find_prev"), command=self.find_prev, bootstyle="outline-secondary")
        btn_prev.grid(row=2, column=0, pady=10, padx=2)

        btn_next = ttk.Button(frame, text=tr("find_next"), command=self.find_next, bootstyle="primary")
        btn_next.grid(row=2, column=1, pady=10, padx=2)

        btn_close = ttk.Button(frame, text=tr("find_close"), command=self.close, bootstyle="outline-danger")
        btn_close.grid(row=2, column=2, pady=10, padx=2)

        self.entry.bind("<Return>", lambda e: self.find_next())
        self.entry.bind("<Shift-Return>", lambda e: self.find_prev())
        self.bind("<Escape>", lambda e: self.close())

        self.text_widget.tag_configure("find_match", background="#ffe082", foreground="#000000")
        self.text_widget.tag_configure("find_current", background="#ff9800", foreground="#ffffff")

        self.protocol("WM_DELETE_WINDOW", self.close)

    # Pri zmene hľadaného textu znovu vyhľadá a zvýrazní všetky zhody.
    def on_search_change(self, *args):
        query = self.search_var.get()
        self.clear_highlights()
        self.matches.clear()
        self.current_index = -1

        if not query:
            self.lbl_status.config(text="")
            return

        start_pos = "1.0"
        while True:
            pos = self.text_widget.search(query, start_pos, stopindex=tk.END, nocase=True)
            if not pos:
                break
            end_pos = f"{pos}+{len(query)}c"
            self.matches.append((pos, end_pos))
            self.text_widget.tag_add("find_match", pos, end_pos)
            start_pos = end_pos

        if self.matches:
            self.current_index = 0
            self.highlight_current()
        else:
            self.lbl_status.config(text=tr("find_none"))

    # Zvýrazní aktuálnu zhodu a posunie na ňu text.
    def highlight_current(self):
        self.text_widget.tag_remove("find_current", "1.0", tk.END)
        if 0 <= self.current_index < len(self.matches):
            pos, end_pos = self.matches[self.current_index]
            self.text_widget.tag_add("find_current", pos, end_pos)
            self.text_widget.see(pos)
            self.lbl_status.config(text=tr("find_found", i=self.current_index + 1, n=len(self.matches)))

    # Prejde na ďalšiu zhodu.
    def find_next(self):
        if not self.matches:
            return
        self.current_index = (self.current_index + 1) % len(self.matches)
        self.highlight_current()

    # Prejde na predchádzajúcu zhodu.
    def find_prev(self):
        if not self.matches:
            return
        self.current_index = (self.current_index - 1) % len(self.matches)
        self.highlight_current()

    # Odstráni všetky zvýraznenia z textu.
    def clear_highlights(self):
        self.text_widget.tag_remove("find_match", "1.0", tk.END)
        self.text_widget.tag_remove("find_current", "1.0", tk.END)

    # Zruší zvýraznenia a zatvorí vyhľadávacie okno.
    def close(self):
        self.clear_highlights()
        self.destroy()


# Hlavné okno aplikácie (Json inspector, hromadná kontrola, funkcie, class inspector, nastavenia).
class GazdaAppGUI(ttk.Window):
    # Vytvorí hlavné okno aplikácie: premenné, záložky, motív a načíta dáta z priečinka.
    def __init__(self):
        self.is_dark_mode = bool(SETTINGS["dark_mode"])
        super().__init__(themename="darkly" if self.is_dark_mode else "flatly")
        apply_unicode_font(self)

        self.base_title = "Gazda GUI - File Viewer & Tools"
        self.title(self.base_title)
        self.geometry("1150x780")
        self.minsize(950, 600)

        self.current_json_data = None
        self.client_instance = None
        self.bad_connection = False
        self.w_data = []
        self.raw_folder_data = {}
        self.checked_paths = set()

        self.folder_path_var = tk.StringVar(value=SETTINGS["data_folder"])
        self.graphs_folder_var = tk.StringVar(value=SETTINGS["graphs_folder"])

        self.filter_recovery_var = tk.BooleanVar(value=False)
        self.filter_hvstability_var = tk.BooleanVar(value=False)

        self.plot_show_module_var = tk.BooleanVar(value=True)
        self.plot_show_date_var = tk.BooleanVar(value=True)
        self.plot_show_status_var = tk.BooleanVar(value=True)
        self.plot_show_vbd_var = tk.BooleanVar(value=True)
        self.show_label_options_var = tk.BooleanVar(value=SETTINGS["show_label_options"])

        # Prepínače pre graf HV stability (CURRENT / CURRENT_RMS), spojenie bodov a rozloženie okien
        self.plot_hv_current_var = tk.BooleanVar(value=True)
        self.plot_hv_rms_var = tk.BooleanVar(value=True)
        self.plot_connect_iv_var = tk.BooleanVar(value=True)   # spájanie bodov v I-V grafe
        self.plot_connect_hv_var = tk.BooleanVar(value=True)   # spájanie bodov v HV stability grafe
        # True = I-V a HV stability graf v jednom okne (subplot_mosaic), False = dva samostatné okná
        self.plot_same_window_var = tk.BooleanVar(value=True)

        self.loaded_functions = {}

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_file = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_file, text=tr("tab_file"))
        self.setup_file_tab()

        self.tab_folder = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_folder, text=tr("tab_folder"))
        self.setup_folder_tab()

        self.tab_stats = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_stats, text=tr("tab_stats"))
        self.setup_stats_tab()

        self.tab_functions = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_functions, text=tr("tab_functions"))
        self.setup_functions_tab()

        self.tab_class = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_class, text=tr("tab_class"))
        self.setup_class_tab()

        self.tab_about = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_about, text=tr("tab_about"))
        self.setup_about_tab()

        self.tab_settings = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_settings, text=tr("tab_settings"))
        self.setup_settings_tab()

        self.apply_theme_colors()
        self.setup_context_menu()

        self.bind_all("<Control-f>", self.open_find_dialog)
        self.bind_all("<Control-F>", self.open_find_dialog)

        self.file_path_var.set(DEFAULT_JSON_FILE)
        if os.path.exists(DEFAULT_JSON_FILE):
            self.load_json_file()

        self.scan_folder_json_files()

    # Otvorí priečinok v správcovi súborov operačného systému.
    def open_directory_in_os(self, path_str):
        """Otvorí zadaný priečinok v natívnom správcovi súborov operačného systému."""
        target = os.path.abspath(path_str.strip()) if path_str and path_str.strip() else BASE_DIR
        try:
            os.makedirs(target, exist_ok=True)
            if sys.platform.startswith("win"):
                os.startfile(target)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", target], env=_clean_env())
            else:
                subprocess.Popen(["xdg-open", target], env=_clean_env())
        except Exception as e:
            messagebox.showerror(tr("err_title"), tr("err_open_dir", e=e))

    # Vráti priečinok pre grafy z nastavení (a vytvorí ho, ak neexistuje).
    def get_graphs_folder(self):
        """Vráti priečinok pre grafy z nastavení (predvolene 'graphs' na rovnakej úrovni ako 'data')."""
        raw_graphs = self.graphs_folder_var.get().strip()
        if raw_graphs:
            graphs_dir = os.path.abspath(raw_graphs)
            os.makedirs(graphs_dir, exist_ok=True)
            return graphs_dir

        raw_data = self.folder_path_var.get().strip()
        if raw_data:
            base_of_data = os.path.dirname(os.path.abspath(raw_data))
            graphs_dir = os.path.join(base_of_data, "graphs")
            os.makedirs(graphs_dir, exist_ok=True)
            return graphs_dir

        os.makedirs(DEFAULT_GRAPHS_FOLDER, exist_ok=True)
        return DEFAULT_GRAPHS_FOLDER

    # Nastaví ukladanie grafu z lišty matplotlibu: otvorí sa priečinok 'graphs' a predvyplní sa názov SN.png
    # (pri duplicite SN-01.png, SN-02.png ...). Názov sa určuje až pri kliknutí na uloženie.
    def configure_figure_save_action(self, fig, base_name="graph"):
        import matplotlib as mpl
        mpl.rcParams["savefig.directory"] = self.get_graphs_folder()
        fig.canvas.get_default_filename = lambda: get_unique_filename(
            mpl.rcParams["savefig.directory"], base_name, ".png"
        )

    # Otvorí vyhľadávacie okno (Ctrl+F) pre práve zobrazený JSON text.
    def open_find_dialog(self, event=None):
        if hasattr(self, 'find_dialog') and self.find_dialog and self.find_dialog.winfo_exists():
            self.find_dialog.lift()
            self.find_dialog.entry.focus_set()
        else:
            self.find_dialog = FindDialog(self, self.file_text)

    # Prepne tmavý/svetlý režim aplikácie a uloží voľbu do nastavení.
    def toggle_theme(self):
        self.is_dark_mode = not self.is_dark_mode
        SETTINGS["dark_mode"] = self.is_dark_mode
        save_settings(SETTINGS)

        if self.is_dark_mode:
            self.style.theme_use("darkly")
            if hasattr(self, "btn_theme"):
                self.btn_theme.config(text=tr("theme_dark"), bootstyle="outline-light")
        else:
            self.style.theme_use("flatly")
            if hasattr(self, "btn_theme"):
                self.btn_theme.config(text=tr("theme_light"), bootstyle="outline-dark")

        self.apply_theme_colors()

    # Nastaví farby textových polí, tabuľky a odkazov podľa aktuálneho režimu.
    def apply_theme_colors(self):
        apply_unicode_font(self)
        self.style.configure("Treeview", rowheight=28)

        if self.is_dark_mode:
            parent_fg = "#61afef"
            pass_bg = "#113a26"
            pass_fg = "#2ee59d"
            fail_bg = "#3d1414"
            fail_fg = "#ff4d4d"
            unknown_fg = "#aaaaaa"
            tree_bg = "#222222"
            tree_fg = "#ffffff"
            tree_field_bg = "#222222"
            tree_sel_bg = "#375a7f"
            tree_sel_fg = "#ffffff"
            head_bg = "#303030"
            head_fg = "#ffffff"
        else:
            parent_fg = "#0b5ed7"
            pass_bg = "#e6f4ea"
            pass_fg = "#137333"
            fail_bg = "#fce8e6"
            fail_fg = "#c5221f"
            unknown_fg = "#5f6368"
            tree_bg = "#ffffff"
            tree_fg = "#1f2328"
            tree_field_bg = "#ffffff"
            tree_sel_bg = "#cfe2ff"
            tree_sel_fg = "#052c65"
            head_bg = "#e9ecef"
            head_fg = "#212529"

        self.style.configure(
            "Treeview",
            background=tree_bg,
            foreground=tree_fg,
            fieldbackground=tree_field_bg,
        )
        self.style.configure(
            "Treeview.Heading",
            background=head_bg,
            foreground=head_fg,
            font=(UI_FONT_FAMILY, 9, "bold"),
        )
        self.style.map(
            "Treeview",
            background=[("selected", tree_sel_bg)],
            foreground=[("selected", tree_sel_fg)],
        )

        text_widgets = [
            getattr(self, 'file_text', None),
            getattr(self, 'class_info_text', None),
            getattr(self, 'about_text', None),
            getattr(self, 'fn_desc_text', None),
            getattr(self, 'stats_alias_text', None),
            getattr(self, 'stats_ignore_text', None),
        ]
        for widget in text_widgets:
            if widget is not None:
                widget.config(
                    bg="#1e1e1e" if self.is_dark_mode else "#ffffff",
                    fg="#ffffff" if self.is_dark_mode else "#1f2328",
                    insertbackground="#ffffff" if self.is_dark_mode else "#000000",
                    selectbackground="#005fb8" if self.is_dark_mode else "#b6d4fe",
                    selectforeground="#ffffff" if self.is_dark_mode else "#052c65",
                    relief="flat",
                    highlightthickness=1,
                    highlightbackground="#333333" if self.is_dark_mode else "#ced4da"
                )

        if hasattr(self, 'tree_folder'):
            self.tree_folder.tag_configure("module_parent", foreground=parent_fg, font=(UI_FONT_FAMILY, 10, "bold"))
            self.tree_folder.tag_configure("passed", background=pass_bg, foreground=pass_fg, font=(UI_FONT_FAMILY, 9, "bold"))
            self.tree_folder.tag_configure("failed", background=fail_bg, foreground=fail_fg, font=(UI_FONT_FAMILY, 9, "bold"))
            self.tree_folder.tag_configure("unknown", foreground=unknown_fg)

        if hasattr(self, "tree_stats"):
            good, mid, bad = (("#2ee59d", "#f0ad4e", "#ff4d4d") if self.is_dark_mode
                              else ("#137333", "#b06000", "#c5221f"))
            self.tree_stats.tag_configure("good", foreground=good)
            self.tree_stats.tag_configure("mid", foreground=mid)
            self.tree_stats.tag_configure("bad", foreground=bad)
            self.tree_stats.tag_configure("total", foreground=parent_fg, font=(UI_FONT_FAMILY, 10, "bold"))

        if hasattr(self, "about_text"):
            link_fg = "#66b2ff" if self.is_dark_mode else "#0a58ca"
            self.about_text.tag_configure("git_link", foreground=link_fg, underline=True)

    # Vytvorí kontextové menu tabuľky (kopírovanie SN, názvu a cesty súboru).
    def setup_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label=tr("ctx_sn"), command=self.copy_selected_sn)
        self.context_menu.add_command(label=tr("ctx_name"), command=self.copy_selected_filename)
        self.context_menu.add_command(label=tr("ctx_path"), command=self.copy_selected_filepath)

    # ======================= Záložka Štatistika =======================
    STATS_SCOPE_CODES = ["all", "last"]
    STATS_SCOPE_KEYS = ["st_scope_all", "st_scope_last"]
    STATS_COL_KEYS = {
        "method": "st_col_method", "count": "st_col_count", "improved": "st_col_improved",
        "kept": "st_col_kept", "worse": "st_col_worse", "still": "st_col_still",
        "unknown": "st_col_unknown", "success": "st_col_success", "help": "st_col_help",
        "after_pass": "st_col_after_pass",
    }
    STATS_DETAIL_KEYS = {
        "sn": "st_d_sn", "date": "st_d_date", "method": "st_d_method", "file": "st_d_file",
        "before": "st_d_before", "after": "st_d_after", "result": "st_d_result",
    }

    # Odhad pre dolný graf v mosaic – deleguje na StatEstimator.stat v modulegazda
    # a odovzdá registrované parametre zo SETTINGS["stat_params"].
    @staticmethod
    def stat(probability, total, incomplete, **kwargs):
        params = dict(SETTINGS.get("stat_params", {}))
        params.update(kwargs)
        if mg is not None and hasattr(mg, "StatEstimator") and hasattr(mg.StatEstimator, "stat"):
            return mg.StatEstimator.stat(probability, total, incomplete, **params)
        if mg is not None and callable(getattr(mg, "stat", None)):
            return mg.stat(probability, total, incomplete, **params)

        if total <= 0:
            return 0.0
        exclude_inc = params.get("exclude_incomplete", True)
        n = max(0, total - incomplete) if exclude_inc else total
        if n <= 0:
            return 0.0
        lower, _ = GazdaAppGUI.wilson_interval(probability, n, z=params.get("z", 1.96))
        return lower

    # Vráti (lower_pct, upper_pct) – dolnú a hornú hranicu Wilsonovho intervalu v % (0.0 .. 100.0).
    @staticmethod
    def wilson_interval(probability, n, z=None):
        if z is None:
            z = SETTINGS.get("stat_params", {}).get("z", 1.96)
        if mg is not None and hasattr(mg, "StatEstimator") and hasattr(mg.StatEstimator, "wilson_interval"):
            return mg.StatEstimator.wilson_interval(probability, n, z=z)

        if n <= 0:
            return 0.0, 0.0
        p = min(max(float(probability), 0.0), 1.0)
        z_val = float(z)
        z2 = z_val * z_val
        denom = 1.0 + z2 / n
        center = p + z2 / (2.0 * n)
        margin = z_val * math.sqrt(max(0.0, (p * (1.0 - p) / n) + (z2 / (4.0 * n * n))))
        lower = max(0.0, (center - margin) / denom) * 100.0
        upper = min(1.0, (center + margin) / denom) * 100.0
        return lower, upper

    # Vytvorí záložku Štatistika (ekvivalentné názvy metód, ignorované testy, graf, tabuľka výsledkov, detail zásahov).
    def setup_stats_tab(self):
        self._stats_events = []
        self._stats_plot_rows = []

        alias_frame = ttk.LabelFrame(self.tab_stats, text=tr("st_alias_frame"))
        alias_frame.pack(fill="x", padx=10, pady=(10, 5))

        ttk.Label(alias_frame, text=tr("st_alias_hint"), justify="left",
                  wraplength=1000).pack(anchor="w", padx=8, pady=(6, 2))

        self.stats_alias_text = tk.Text(alias_frame, height=3, wrap="word")
        self.stats_alias_text.pack(fill="x", padx=8, pady=2)
        self.stats_alias_text.insert("1.0", SETTINGS.get("method_aliases", ""))

        ttk.Label(alias_frame, text=tr("st_ignore_label"), justify="left",
                  wraplength=1000).pack(anchor="w", padx=8, pady=(4, 2))

        self.stats_ignore_text = tk.Text(alias_frame, height=2, wrap="word")
        self.stats_ignore_text.pack(fill="x", padx=8, pady=2)
        self.stats_ignore_text.insert("1.0", SETTINGS.get("ignored_tests", ""))
        self.stats_ignore_text.bind("<KeyRelease>", lambda e: self.refresh_stats())

        ctrl = ttk.Frame(alias_frame)
        ctrl.pack(fill="x", padx=8, pady=(6, 8))
        ttk.Button(ctrl, text=tr("st_alias_save"), bootstyle="success",
                   command=self.save_aliases_and_refresh).pack(side="left")
        ttk.Button(ctrl, text=tr("st_plot_metrics"), bootstyle="info",
                   command=self.plot_stats_metrics).pack(side="left", padx=(8, 0))
        ttk.Label(ctrl, text=tr("st_scope_label")).pack(side="left", padx=(18, 5))
        self.stats_scope_combo = ttk.Combobox(
            ctrl, state="readonly", width=32,
            values=[tr(k) for k in self.STATS_SCOPE_KEYS])
        self.stats_scope_combo.current(0)
        self.stats_scope_combo.pack(side="left")
        self.stats_scope_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_stats())
        ttk.Button(ctrl, text=tr("st_refresh"), bootstyle="outline-primary",
                   command=self.refresh_stats).pack(side="left", padx=8)
        self.stats_include_hv_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(ctrl, text=tr("st_include_hv"), variable=self.stats_include_hv_var,
                        command=self.refresh_stats).pack(side="left", padx=8)

        self.stats_summary_label = ttk.Label(self.tab_stats, text="", font=(UI_FONT_FAMILY, 10, "bold"))
        self.stats_summary_label.pack(anchor="w", padx=12, pady=(2, 2))

        res_frame = ttk.LabelFrame(self.tab_stats, text=tr("st_result_frame"))
        res_frame.pack(fill="both", expand=True, padx=10, pady=5)

        cols = tuple(self.STATS_COL_KEYS)
        self.tree_stats = ttk.Treeview(res_frame, columns=cols, show="headings", height=8)
        widths = {"method": 210, "count": 65, "improved": 90, "kept": 95, "worse": 90,
                  "still": 110, "unknown": 110, "success": 170, "help": 170, "after_pass": 175}
        for c in cols:
            self.tree_stats.heading(c, text=tr(self.STATS_COL_KEYS[c]))
            self.tree_stats.column(c, width=widths[c], minwidth=60, anchor="w" if c == "method" else "center",
                                   stretch=(c in ("method", "success", "help", "after_pass")))
        sb = ttk.Scrollbar(res_frame, orient="vertical", command=self.tree_stats.yview)
        self.tree_stats.configure(yscrollcommand=sb.set)
        self.tree_stats.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        sb.pack(side="right", fill="y", padx=(0, 8), pady=8)
        self.tree_stats.bind("<<TreeviewSelect>>", self.on_stats_method_selected)

        ttk.Label(self.tab_stats, text=tr("st_legend"), justify="left",
                  wraplength=1050).pack(anchor="w", padx=12, pady=2)

        det_frame = ttk.LabelFrame(self.tab_stats, text=tr("st_detail_frame"))
        det_frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))
        dcols = tuple(self.STATS_DETAIL_KEYS)
        self.tree_stats_detail = ttk.Treeview(det_frame, columns=dcols, show="headings", height=6,
                                             selectmode="extended")
        dwidths = {"sn": 150, "date": 150, "method": 200, "file": 260, "before": 100, "after": 100, "result": 150}
        for c in dcols:
            self.tree_stats_detail.heading(c, text=tr(self.STATS_DETAIL_KEYS[c]))
            self.tree_stats_detail.column(c, width=dwidths[c], minwidth=60, anchor="center")
        dsb = ttk.Scrollbar(det_frame, orient="vertical", command=self.tree_stats_detail.yview)
        self.tree_stats_detail.configure(yscrollcommand=dsb.set)
        self.tree_stats_detail.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        dsb.pack(side="right", fill="y", padx=(0, 8), pady=8)

        # kopírovanie a otvorenie testu v Json inspectore
        self._stats_detail_map = {}
        self._stats_click_col = None
        self.stats_copy_label = ttk.Label(self.tab_stats, text="", bootstyle="success")
        self.stats_copy_label.pack(anchor="w", padx=12, pady=(0, 6))

        self.stats_detail_menu = tk.Menu(self, tearoff=0)
        for key, cmd in (("st_m_cell", self.stats_copy_cell), ("st_m_sn", self.stats_copy_sn),
                         ("st_m_raw", self.stats_copy_raw_method), ("st_m_main", self.stats_copy_main_method),
                         ("st_m_file", self.stats_copy_file), ("st_m_rows", self.stats_copy_detail_rows)):
            self.stats_detail_menu.add_command(label=tr(key), command=cmd)
        self.stats_detail_menu.add_separator()
        for key, which in (("st_m_open", "path"), ("st_m_open_before", "before_path"),
                           ("st_m_open_after", "after_path")):
            self.stats_detail_menu.add_command(label=tr(key), command=lambda w=which: self.stats_open_selected(w))

        self.stats_method_menu = tk.Menu(self, tearoff=0)
        self.stats_method_menu.add_command(label=tr("st_m_method"), command=self.stats_copy_method_rows)
        self.stats_method_menu.add_command(label=tr("st_m_rows"), command=self.stats_copy_method_table)

        self.tree_stats_detail.bind("<Button-3>", self.stats_detail_context)
        self.tree_stats_detail.bind("<Double-1>", lambda e: self.stats_open_selected("path"))
        self.tree_stats_detail.bind("<Control-c>", lambda e: self.stats_copy_detail_rows())
        self.tree_stats_detail.bind("<Control-a>", lambda e: (self.tree_stats_detail.selection_set(
            self.tree_stats_detail.get_children()), "break")[1])
        self.tree_stats.bind("<Button-3>", self.stats_method_context)
        self.tree_stats.bind("<Control-c>", lambda e: self.stats_copy_method_rows())

    # Vráti množinu normalizovaných názvov ignorovaných testov / metód.
    def _get_ignored_tests(self):
        raw = self.stats_ignore_text.get("1.0", "end-1c") if hasattr(self, "stats_ignore_text") else SETTINGS.get("ignored_tests", "")
        ignored = set()
        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            for part in line.split(","):
                norm = self._norm_method(part)
                if norm:
                    ignored.add(norm)
        return ignored

    # Zistí, či je záznam testu (alebo metódy) zaradený medzi ignorované položky.
    def _is_ignored_record(self, rec, ignored_set, mapping=None):
        if not ignored_set:
            return False
        raw_method = tr("st_hv_name") if rec.get("is_hv_stability") else (rec.get("method") or "")
        canon_method = mapping.get(self._norm_method(raw_method), raw_method) if (mapping and raw_method) else raw_method
        candidates = [
            rec.get("test_type"),
            rec.get("tt_code"),
            rec.get("tt_name"),
            rec.get("filename"),
            raw_method,
            canon_method,
        ]
        for cand in candidates:
            if cand:
                norm = self._norm_method(cand)
                if norm in ignored_set or any(ign in norm for ign in ignored_set):
                    return True
        return False

    # Uloží ekvivalentné názvy metód a ignorované testy do settings.json a prepočíta štatistiku.
    def save_aliases_and_refresh(self):
        SETTINGS["method_aliases"] = self.stats_alias_text.get("1.0", "end-1c").strip()
        if hasattr(self, "stats_ignore_text"):
            SETTINGS["ignored_tests"] = self.stats_ignore_text.get("1.0", "end-1c").strip()
        save_settings(SETTINGS)
        self.refresh_stats()

    # Zjednotí názov metódy na porovnávanie (malé písmená, jedna medzera medzi slovami).
    @staticmethod
    def _norm_method(name):
        return " ".join(str(name).lower().split())

    # Z textu "a = b = c" (jedna skupina na riadok) vytvorí slovník {normalizovaný názov: hlavný názov}.
    def _parse_method_aliases(self, text):
        mapping = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            names = [n.strip() for n in line.split("=") if n.strip()]
            for n in names:
                mapping[self._norm_method(n)] = names[0]
        return mapping

    # Vyhodnotí každý recovery zásah: porovná najbližší test pred ním a po ňom (I-V / HV stability).
    # Vráti (zoznam zásahov, počet modulov s recovery, počet HV stability testov).
    def compute_method_statistics(self, scope="all"):
        mapping = self._parse_method_aliases(self.stats_alias_text.get("1.0", "end-1c"))
        ignored = self._get_ignored_tests()
        events, modules, hv_count = [], set(), 0

        include_hv = self.stats_include_hv_var.get()
        hv_name = tr("st_hv_name")

        for sn, records in self.raw_folder_data.items():
            recs = [r for r in records if not self._is_ignored_record(r, ignored, mapping)]
            recs = sorted(recs, key=lambda r: r["date_dt"])
            hv_tests = [r for r in recs if r.get("is_hv_stability")]
            hv_count += len(hv_tests)
            recoveries = [r for r in recs if r.get("is_recovery")]
            interventions = [(r, False) for r in recoveries]
            if include_hv:
                interventions += [(r, True) for r in hv_tests]
            if not interventions:
                continue
            modules.add(sn)
            refs = [r for r in recs if not r.get("is_recovery") and _to_pass(r["passed"]) is not None]
            if scope == "last":
                last = {}
                for item in sorted(interventions, key=lambda x: x[0]["date_dt"]):
                    last[item[1]] = item
                interventions = list(last.values())

            for rv, is_hv in interventions:
                raw = hv_name if is_hv else (rv.get("method") or "N/A")
                norm = self._norm_method(raw)
                canon = mapping.get(norm, raw)
                if self._norm_method(canon) in ignored or any(ign in self._norm_method(canon) for ign in ignored):
                    continue
                others = [r for r in refs if r["full_path"] != rv["full_path"]]
                before = [r for r in others if r["date_dt"] < rv["date_dt"]]
                after = [r for r in others if r["date_dt"] > rv["date_dt"]]
                b = _to_pass(before[-1]["passed"]) if before else None
                a = _to_pass(after[0]["passed"]) if after else None

                if a is None or b is None:
                    outcome = "unknown"
                elif not b and a:
                    outcome = "improved"
                elif b and a:
                    outcome = "kept"
                elif b and not a:
                    outcome = "worse"
                else:
                    outcome = "still"

                events.append({
                    "key": self._norm_method(canon), "method": canon, "raw": raw, "sn": sn,
                    "date": rv["date"], "before": b, "after": a, "outcome": outcome,
                    "file": rv["filename"], "path": rv["full_path"],
                    "before_path": before[-1]["full_path"] if before else None,
                    "after_path": after[0]["full_path"] if after else None,
                })
        return events, len(modules), hv_count

    # Prepočíta a vykreslí tabuľku štatistiky podľa metód.
    def refresh_stats(self):
        if not hasattr(self, "tree_stats"):
            return
        scope_i = self.stats_scope_combo.current()
        scope = self.STATS_SCOPE_CODES[scope_i] if 0 <= scope_i < len(self.STATS_SCOPE_CODES) else "all"
        events, n_modules, hv_count = self.compute_method_statistics(scope)
        self._stats_events = events
        self._stats_plot_rows = []

        for item in self.tree_stats.get_children():
            self.tree_stats.delete(item)
        for item in self.tree_stats_detail.get_children():
            self.tree_stats_detail.delete(item)

        evaluated = sum(1 for e in events if e["outcome"] != "unknown")
        self.stats_summary_label.config(
            text=tr("st_summary", n=len(events), h=hv_count, m=n_modules, e=evaluated))

        if not events:
            self.tree_stats.insert("", "end", values=(tr("st_no_data"),) + ("",) * 9)
            return

        groups = {}
        for e in events:
            g = groups.setdefault(e["key"], {"name": e["method"], "ev": []})
            g["ev"].append(e)

        def stats_row(name, evs):
            cnt = {k: sum(1 for e in evs if e["outcome"] == k)
                   for k in ("improved", "kept", "worse", "still", "unknown")}
            ok_total = cnt["improved"] + cnt["kept"] + cnt["worse"] + cnt["still"]
            success = (cnt["improved"] + cnt["kept"]) / ok_total * 100 if ok_total else None
            failed_before = cnt["improved"] + cnt["still"]
            help_pct = cnt["improved"] / failed_before * 100 if failed_before else None

            after_tests = [e["after"] for e in evs if e["after"] is not None]
            after_passed = sum(1 for v in after_tests if v is True)
            after_pass_pct = (after_passed / len(after_tests) * 100) if after_tests else None

            def bar(p):
                if p is None:
                    return "–"
                n = int(round(p / 10))
                return f"{'█' * n}{'░' * (10 - n)} {p:.0f}%"

            tag = "total" if name is None else (
                "" if success is None else "good" if success >= 70 else "mid" if success >= 40 else "bad")
            row_vals = (
                name if name is not None else tr("st_total"),
                len(evs), cnt["improved"], cnt["kept"], cnt["worse"], cnt["still"], cnt["unknown"],
                bar(success), bar(help_pct), bar(after_pass_pct)
            )
            return row_vals, tag, {
                "name": name if name is not None else tr("st_total"),
                "total_count": len(evs),
                "after_count": len(after_tests),
                "incomplete_count": cnt["unknown"],
                "success": success,            # None ak chýbajú dáta (ok_total == 0)
                "help": help_pct,              # None ak chýbajú dáta (failed_before == 0)
                "after_pass": after_pass_pct,  # None ak chýbajú dáta (len(after_tests) == 0)
                "failed_before_count": failed_before,
                "eval_count": ok_total,
            }

        for key, g in sorted(groups.items(), key=lambda kv: -len(kv[1]["ev"])):
            values, tag, metric_info = stats_row(g["name"], g["ev"])
            self._stats_plot_rows.append(metric_info)
            self.tree_stats.insert("", "end", iid=key, values=values, tags=(tag,))
        values, tag, total_metric = stats_row(None, events)
        self._stats_plot_rows.append(total_metric)
        self.tree_stats.insert("", "end", iid="__total__", values=values, tags=(tag,))

    # Vykreslí cez subplot_mosaic dva grafy pod sebou:
    # - "top": 3 metriky s Wilsonovým intervalom spoľahlivosti (dolná aj horná hranica ako chybové úsečky)
    #          a označením "n/a" namiesto 0 % pri chýbajúcich dátach (None)
    # - "stat": dolný Wilsonov odhad cez metódu self.stat() (taktiež s "n/a" pri None)
    def plot_stats_metrics(self):
        if not self._stats_plot_rows:
            messagebox.showwarning(tr("warn_title"), tr("st_no_data"))
            return
        try:
            import matplotlib.pyplot as plt
            import numpy as np
        except ImportError:
            messagebox.showerror(tr("err_library"), tr("msg_matplotlib"))
            return

        plt.close("all")
        grid_alpha = self._apply_plot_style()
        z_val = float(SETTINGS.get("stat_params", {}).get("z", 1.96))

        labels = [
            tr("st_axis_counts", name=r["name"], tot=r["total_count"], inc=r["incomplete_count"])
            for r in self._stats_plot_rows
        ]

        # Vráti (hodnoty_na_vykreslenie, maska_platných, yerr_dolná, yerr_horná, dolný_odhad_stat)
        def prepare_series(val_key, count_key):
            heights = []
            valid_mask = []
            err_low = []
            err_high = []
            stat_heights = []

            for r in self._stats_plot_rows:
                raw_pct = r[val_key]
                n_eff = r[count_key]
                if raw_pct is None or n_eff <= 0:
                    heights.append(0.0)
                    valid_mask.append(False)
                    err_low.append(0.0)
                    err_high.append(0.0)
                    stat_heights.append(0.0)
                else:
                    heights.append(raw_pct)
                    valid_mask.append(True)
                    lo, hi = self.wilson_interval(raw_pct / 100.0, n_eff, z=z_val)
                    err_low.append(max(0.0, raw_pct - lo))
                    err_high.append(max(0.0, hi - raw_pct))
                    stat_heights.append(
                        self.stat(probability=raw_pct / 100.0, total=n_eff, incomplete=0)
                    )
            return heights, valid_mask, [err_low, err_high], stat_heights

        s_vals, s_valid, s_err, stat_s_vals = prepare_series("success", "eval_count")
        h_vals, h_valid, h_err, stat_h_vals = prepare_series("help", "failed_before_count")
        a_vals, a_valid, a_err, stat_a_vals = prepare_series("after_pass", "after_count")

        x = np.arange(len(labels))
        width = 0.26

        cb_colors = ("#0072B2", "#E69F00", "#009E73")
        stat_colors = ("#56B4E9", "#F0E442", "#CC79A7")
        hatches = ("", "//", "..")
        stat_hatches = ("xx", "\\\\", "++")
        edge_col = "#ffffff" if self.is_dark_mode else "#1f2328"
        err_col = "#ffffff" if self.is_dark_mode else "#111111"
        na_col = "#bbbbbb" if self.is_dark_mode else "#666666"
        sep_color = "#888888" if self.is_dark_mode else "#9aa0a6"
        figsize = (max(11, len(labels) * 1.6), 9.8)

        fig, axes = plt.subplot_mosaic([["top"], ["stat"]], figsize=figsize, sharex=True)
        ax = axes["top"]
        ax_stat = axes["stat"]

        def draw_bar_group(target_ax, x_pos, vals, valid_mask, label, color, hatch, yerr=None, fmt="{:.0f}%"):
            bars = target_ax.bar(
                x_pos, vals, width,
                label=label,
                color=color, edgecolor=edge_col, linewidth=0.8, hatch=hatch
            )
            if yerr is not None:
                valid_x = [xp for xp, ok in zip(x_pos, valid_mask) if ok]
                valid_y = [v for v, ok in zip(vals, valid_mask) if ok]
                valid_lo = [lo for lo, ok in zip(yerr[0], valid_mask) if ok]
                valid_hi = [hi for hi, ok in zip(yerr[1], valid_mask) if ok]
                if valid_x:
                    target_ax.errorbar(
                        valid_x, valid_y,
                        yerr=[valid_lo, valid_hi],
                        fmt="none", ecolor=err_col, elinewidth=1.3, capsize=3.5, capthick=1.2, zorder=4
                    )

            for idx, (rect, ok) in enumerate(zip(bars, valid_mask)):
                cx = rect.get_x() + rect.get_width() / 2
                if not ok:
                    rect.set_alpha(0.0)
                    target_ax.annotate(
                        "n/a",
                        xy=(cx, 1.5),
                        ha="center", va="bottom", fontsize=7.5, style="italic", color=na_col
                    )
                else:
                    h = rect.get_height()
                    top_y = h + (yerr[1][idx] if yerr is not None else 0.0)
                    target_ax.annotate(
                        fmt.format(h),
                        xy=(cx, top_y),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha="center", va="bottom", fontsize=8, fontweight="bold"
                    )
            return bars

        # --- Horný graf (3 metriky + Wilsonove chybové úsečky) ---
        draw_bar_group(ax, x - width, s_vals, s_valid, tr("st_leg_success"),
                       cb_colors[0], hatches[0], yerr=s_err, fmt="{:.0f}%")
        draw_bar_group(ax, x, h_vals, h_valid, tr("st_leg_help"),
                       cb_colors[1], hatches[1], yerr=h_err, fmt="{:.0f}%")
        draw_bar_group(ax, x + width, a_vals, a_valid, tr("st_leg_after"),
                       cb_colors[2], hatches[2], yerr=a_err, fmt="{:.0f}%")

        # fiktívny prvok do legendy pre vysvetlenie chybových úsečiek
        ax.errorbar([], [], yerr=[[1], [1]], fmt="none", ecolor=err_col,
                    elinewidth=1.3, capsize=3.5, label=tr("st_leg_ci", z=f"{z_val:g}"))

        for i in range(len(labels) - 1):
            ax.axvline(x=i + 0.5, color=sep_color, linestyle="-", linewidth=1.1, alpha=0.65)

        ax.set_title(tr("st_plot_title"), fontsize=13, fontweight="bold", pad=12)
        ax.set_ylabel("[%]")
        ax.set_ylim(0, 118)
        ax.set_xlim(-0.55, len(labels) - 0.45)
        ax.grid(True, axis="y", linestyle="--", alpha=grid_alpha)
        ax.legend(loc="best", frameon=True, fontsize=8.5)

        # --- Dolný mosaic graf (dolný Wilsonov odhad cez stat()) ---
        draw_bar_group(ax_stat, x - width, stat_s_vals, s_valid, tr("st_leg_stat"),
                       stat_colors[0], stat_hatches[0], fmt="{:.1f}%")
        draw_bar_group(ax_stat, x, stat_h_vals, h_valid, tr("st_leg_stat_help"),
                       stat_colors[1], stat_hatches[1], fmt="{:.1f}%")
        draw_bar_group(ax_stat, x + width, stat_a_vals, a_valid, tr("st_leg_stat_after"),
                       stat_colors[2], stat_hatches[2], fmt="{:.1f}%")

        for i in range(len(labels) - 1):
            ax_stat.axvline(x=i + 0.5, color=sep_color, linestyle="-", linewidth=1.1, alpha=0.65)

        all_stat = stat_s_vals + stat_h_vals + stat_a_vals
        ax_stat.set_title(tr("st_stat_title"), fontsize=11, fontweight="bold", pad=10)
        ax_stat.set_ylabel("[%]")
        ax_stat.set_ylim(0, max(114.0, (max(all_stat) * 1.18) if all_stat else 114.0))
        ax_stat.set_xticks(x)
        ax_stat.set_xticklabels(labels, rotation=15, ha="right", fontsize=9)
        ax_stat.grid(True, axis="y", linestyle="--", alpha=grid_alpha)
        ax_stat.legend(loc="best", frameon=True, fontsize=8.5)

        fig.tight_layout()
        self.configure_figure_save_action(fig, base_name="statistics_metrics")
        plt.show()

    # Po kliknutí na metódu zobrazí zoznam jej zásahov (modul, dátum, test pred/po, výsledok).
    def on_stats_method_selected(self, event=None):
        for item in self.tree_stats_detail.get_children():
            self.tree_stats_detail.delete(item)
        sel = self.tree_stats.selection()
        if not sel:
            return
        key = sel[0]
        evs = self._stats_events if key == "__total__" else [e for e in self._stats_events if e["key"] == key]

        def state(v):
            return "—" if v is None else ("PASSED" if v else "FAILED")

        self._stats_detail_map = {}
        for e in sorted(evs, key=lambda x: (x["sn"], x["date"])):
            iid = self.tree_stats_detail.insert("", "end", values=(
                e["sn"], e["date"], e["raw"], e["file"], state(e["before"]), state(e["after"]),
                tr("st_res_" + e["outcome"])))
            self._stats_detail_map[iid] = e

    # Skopíruje text do schránky a krátko ho ukáže pod tabuľkou (bez rušivého okna).
    def _stats_to_clipboard(self, text):
        if not text:
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        shown = text.replace("\n", " ⏎ ").replace("\t", " | ")
        if len(shown) > 90:
            shown = shown[:87] + "..."
        self.stats_copy_label.config(text=tr("st_copied", v=shown))
        self.after(4000, lambda: self.stats_copy_label.config(text=""))

    # Vráti zásahy vybrané v detailnej tabuľke.
    def _stats_selected_events(self):
        return [self._stats_detail_map[i] for i in self.tree_stats_detail.selection()
                if i in self._stats_detail_map]

    # Pravý klik v detaile: vyberie riadok a zapamätá si stĺpec, na ktorý sa kliklo.
    def stats_detail_context(self, event):
        row = self.tree_stats_detail.identify_row(event.y)
        if not row:
            return
        if row not in self.tree_stats_detail.selection():
            self.tree_stats_detail.selection_set(row)
        self._stats_click_col = self.tree_stats_detail.identify_column(event.x)
        self.stats_detail_menu.post(event.x_root, event.y_root)

    def stats_copy_cell(self):
        rows = self.tree_stats_detail.selection()
        if not rows or not self._stats_click_col:
            return
        idx = int(self._stats_click_col.replace("#", "")) - 1
        vals = [str(self.tree_stats_detail.item(r, "values")[idx]) for r in rows]
        self._stats_to_clipboard("\n".join(vals))

    def stats_copy_sn(self):
        self._stats_to_clipboard("\n".join(dict.fromkeys(e["sn"] for e in self._stats_selected_events())))

    def stats_copy_raw_method(self):
        self._stats_to_clipboard("\n".join(dict.fromkeys(e["raw"] for e in self._stats_selected_events())))

    def stats_copy_main_method(self):
        self._stats_to_clipboard("\n".join(dict.fromkeys(e["method"] for e in self._stats_selected_events())))

    def stats_copy_file(self):
        self._stats_to_clipboard("\n".join(e["file"] for e in self._stats_selected_events()))

    # Skopíruje vybrané riadky detailu ako text oddelený tabulátormi (vložiteľné do Excelu).
    def stats_copy_detail_rows(self):
        rows = self.tree_stats_detail.selection()
        self._stats_to_clipboard("\n".join(
            "\t".join(str(v) for v in self.tree_stats_detail.item(r, "values")) for r in rows))

    # Otvorí vybraný test (recovery / pred / po) v záložke Json inspector.
    def stats_open_selected(self, which="path"):
        evs = self._stats_selected_events()
        if not evs:
            return
        path = evs[0].get(which)
        if not path or not os.path.exists(path):
            messagebox.showwarning(tr("warn_title"), tr("st_no_file"))
            return
        self.file_path_var.set(path)
        self.load_json_file()
        self.notebook.select(self.tab_file)

    # Pravý klik v tabuľke metód.
    def stats_method_context(self, event):
        row = self.tree_stats.identify_row(event.y)
        if not row:
            return
        if row not in self.tree_stats.selection():
            self.tree_stats.selection_set(row)
        self.stats_method_menu.post(event.x_root, event.y_root)

    def stats_copy_method_rows(self):
        names = [str(self.tree_stats.item(r, "values")[0]) for r in self.tree_stats.selection()
                 if r != "__total__"]
        self._stats_to_clipboard("\n".join(names))

    def stats_copy_method_table(self):
        self._stats_to_clipboard("\n".join(
            "\t".join(str(v) for v in self.tree_stats.item(r, "values")) for r in self.tree_stats.selection()))

    # Prepíše hlavičky a rozbaľovací zoznam záložky Štatistika po zmene jazyka.
    def retranslate_stats(self):
        if not hasattr(self, "tree_stats"):
            return
        for c, k in self.STATS_COL_KEYS.items():
            self.tree_stats.heading(c, text=tr(k))
        for c, k in self.STATS_DETAIL_KEYS.items():
            self.tree_stats_detail.heading(c, text=tr(k))
        for i, key in enumerate(("st_m_cell", "st_m_sn", "st_m_raw", "st_m_main", "st_m_file", "st_m_rows")):
            self.stats_detail_menu.entryconfigure(i, label=tr(key))
        for i, key in enumerate(("st_m_open", "st_m_open_before", "st_m_open_after")):
            self.stats_detail_menu.entryconfigure(i + 7, label=tr(key))
        self.stats_method_menu.entryconfigure(0, label=tr("st_m_method"))
        self.stats_method_menu.entryconfigure(1, label=tr("st_m_rows"))
        idx = max(self.stats_scope_combo.current(), 0)
        self.stats_scope_combo.configure(values=[tr(k) for k in self.STATS_SCOPE_KEYS])
        self.stats_scope_combo.current(idx)

    # Vytvorí záložku Json inspector (výber súboru, sekcie, tlačidlo grafu a voľby HV stability).
    def setup_file_tab(self):
        input_frame = ttk.LabelFrame(self.tab_file, text=tr("file_frame"), padding=10)
        input_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(input_frame, text=tr("file_label")).grid(row=0, column=0, sticky="w", padx=5, pady=5)

        self.file_path_var = tk.StringVar()
        self.file_entry = ttk.Entry(input_frame, textvariable=self.file_path_var, width=30)
        self.file_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)

        browse_btn = ttk.Button(input_frame, text=tr("browse"), command=self.browse_file)
        browse_btn.grid(row=0, column=2, padx=5, pady=5)

        load_btn = ttk.Button(input_frame, text=tr("load"), command=self.load_json_file)
        load_btn.grid(row=0, column=3, padx=5, pady=5)

        input_frame.columnconfigure(1, weight=1)

        self.select_frame = ttk.LabelFrame(self.tab_file, text=tr("sel_frame"), padding=10)
        self.select_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(self.select_frame, text=tr("sel_class"), anchor="w").pack(side="left", padx=(0, 5))

        self.selected_section_var = tk.StringVar()
        self.json_section_combo = ttk.Combobox(
            self.select_frame,
            textvariable=self.selected_section_var,
            state="readonly",
            width=25
        )
        self.json_section_combo.pack(side="left", padx=5)
        self.json_section_combo.bind("<<ComboboxSelected>>", self.display_json_section)

        reload_json_btn = ttk.Button(self.select_frame, text=tr("reload"), command=self.display_json_section)
        reload_json_btn.pack(side="left", padx=5)

        btn_find = ttk.Button(self.select_frame, text=tr("btn_find"), command=self.open_find_dialog, bootstyle="outline-info")
        btn_find.pack(side="left", padx=5)

        self.btn_plot_results = ttk.Button(self.select_frame, text=tr("btn_plot"), command=self.create_graph_from_results)
        self.btn_plot_results.pack(side="left", padx=5)

        ttk.Checkbutton(
            self.select_frame,
            text=tr("hv_current"),
            variable=self.plot_hv_current_var,
            bootstyle="square-toggle"
        ).pack(side="left", padx=(8, 4))

        ttk.Checkbutton(
            self.select_frame,
            text=tr("hv_rms"),
            variable=self.plot_hv_rms_var,
            bootstyle="square-toggle"
        ).pack(side="left", padx=4)

        ttk.Checkbutton(
            self.select_frame,
            text=tr("connect_iv"),
            variable=self.plot_connect_iv_var,
            bootstyle="square-toggle"
        ).pack(side="left", padx=4)

        ttk.Checkbutton(
            self.select_frame,
            text=tr("connect_hv"),
            variable=self.plot_connect_hv_var,
            bootstyle="square-toggle"
        ).pack(side="left", padx=4)

        self.status_label = ttk.Label(
            self.select_frame,
            text="",
            font=(UI_FONT_FAMILY, 10, "bold"),
            padding=(12, 6)
        )
        self.status_label.pack(side="right", padx=10)

        display_frame = ttk.LabelFrame(self.tab_file, text=tr("detail_frame"), padding=10)
        display_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.file_text = tk.Text(display_frame, wrap="word")
        self.file_text.pack(side="left", fill="both", expand=True)

        v_scroll = ttk.Scrollbar(display_frame, orient="vertical", command=self.file_text.yview)
        v_scroll.pack(side="right", fill="y")

        self.file_text.config(yscrollcommand=v_scroll.set)

    # Otvorí dialóg na výber JSON súboru a načíta ho.
    def browse_file(self):
        filename = filedialog.askopenfilename(
            title=tr("dlg_choose_json"),
            initialdir=self.folder_path_var.get().strip() or BASE_DIR,
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            self.file_path_var.set(filename)
            self.load_json_file()

    # Zobrazí stav testu (PASSED / FAILED) podľa načítaného JSON-u.
    def update_test_status(self):
        if not self.current_json_data or not isinstance(self.current_json_data, dict):
            self.status_label.config(text="", bootstyle="secondary")
            return

        passed = self.current_json_data.get("passed")

        if passed is True or str(passed).lower() == "true":
            self.status_label.config(
                text=tr("st_pass"),
                bootstyle="success-inverse"
            )
        elif passed is False or str(passed).lower() == "false":
            self.status_label.config(
                text=tr("st_fail"),
                bootstyle="danger-inverse"
            )
        else:
            self.status_label.config(
                text=tr("st_unknown"),
                bootstyle="secondary-inverse"
            )

    # Načíta JSON súbor z uvedenej cesty a pripraví zoznam sekcií.
    def load_json_file(self):
        filepath = self.file_path_var.get().strip()

        if not filepath:
            messagebox.showwarning(tr("warn_title"), tr("msg_enter_path"))
            return

        if not os.path.exists(filepath):
            messagebox.showerror(tr("err_title"), tr("msg_file_missing", p=filepath))
            return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                self.current_json_data = json.load(f)

            options = [tr("sec_summary"), tr("sec_full"), "Overall"]

            if isinstance(self.current_json_data, dict):
                other_keys = [k for k in self.current_json_data.keys() if k not in OVERALL_KEYS]
                options.extend(other_keys)

            self.json_section_combo['values'] = options
            self.json_section_combo.current(0)

            self.update_test_status()
            self.display_json_section()

        except Exception as e:
            messagebox.showerror(tr("err_processing"), tr("msg_load_fail", e=e))

    # Zobrazí vybranú sekciu JSON-u (súhrn, celý JSON, Overall alebo konkrétnu triedu).
    def display_json_section(self, event=None):
        if self.current_json_data is None:
            return

        selected = self.selected_section_var.get()
        self.file_text.delete("1.0", tk.END)

        idx = self.json_section_combo.current()
        if idx <= 0 or not selected:
            data = self.current_json_data
            fname = os.path.basename(self.file_path_var.get())
            summary = []
            summary.append(tr("sum_title"))
            summary.append(tr("sum_id", v=data.get('id', 'N/A')))

            raw_date = data.get('date') or data.get('cts') or 'N/A'
            summary.append(tr("sum_date", v=clean_date_str(raw_date)))

            passed_val = data.get('passed')
            if passed_val is True or str(passed_val).lower() == "true":
                p_str = tr("p_pass")
            elif passed_val is False or str(passed_val).lower() == "false":
                p_str = tr("p_fail")
            else:
                p_str = tr("p_na")
            summary.append(tr("sum_result", v=p_str))

            test_type = data.get('testType', {})
            if isinstance(test_type, dict):
                summary.append(tr("sum_type", v=f"{test_type.get('code', 'N/A')} - {test_type.get('name', 'N/A')}"))
            elif isinstance(test_type, str) and test_type:
                summary.append(tr("sum_type", v=test_type))
            else:
                found_tt = "N/A"
                for known in ["HVSTABILITY", "MODULE_IV_AMAC", "ATLAS18_RECOVERY", "MODULE_IV_PS_V1", "MODULE_IV_PS_BONDED"]:
                    if known in fname:
                        found_tt = known
                        break
                summary.append(tr("sum_type", v=found_tt))

            sn = extract_serial_number(data, fname)
            summary.append(tr("sum_sn", v=sn))

            hv_data = extract_hv_stability_data(data) if is_hv_stability_record(data, fname) else None
            if hv_data:
                summary.append(f"SET_VOLTAGE: {hv_data.get('set_voltage', 'N/A')}")
                summary.append(f"TEST_TIME: {hv_data.get('test_time', 'N/A')}")
                summary.append(f"MEASUREMENT_INTERVAL: {hv_data.get('interval', 'N/A')} s")
                if hv_data.get("ps_ilimit") is not None:
                    summary.append(f"PS_ILIMIT: {hv_data.get('ps_ilimit')}")
                if hv_data.get("current_vals"):
                    c_vals = hv_data["current_vals"]
                    summary.append(f"CURRENT min/max/avg: {min(c_vals):.6g} / {max(c_vals):.6g} / {sum(c_vals)/len(c_vals):.6g}")
                if hv_data.get("current_rms_vals"):
                    r_vals = hv_data["current_rms_vals"]
                    summary.append(f"CURRENT_RMS min/max/avg: {min(r_vals):.6g} / {max(r_vals):.6g} / {sum(r_vals)/len(r_vals):.6g}")
            else:
                results_list = data.get("results", []) if isinstance(data.get("results"), list) else []
                _, _, vbd_val, _, _ = extract_iv_data_from_results(results_list)
                summary.append(f"VBD (Breakdown Voltage): {vbd_val if vbd_val is not None else 'N/A'} V")

                method_val = None
                duration_val = None
                for item in results_list:
                    if isinstance(item, dict):
                        code_val = str(item.get("code", "")).upper()
                        if code_val == "METHOD":
                            method_val = item.get("value")
                        elif code_val == "DURATION":
                            duration_val = item.get("value")

                if method_val:
                    summary.append(tr("sum_method", v=method_val))
                if duration_val is not None:
                    summary.append(tr("sum_duration", v=duration_val))

            summary.append(tr("sum_sections"))
            for option in list(self.json_section_combo['values'])[2:]:
                summary.append(f"• {option}")

            self.file_text.insert(tk.END, "\n".join(summary))

        elif idx == 2:
            overall_data = {
                k: self.current_json_data[k]
                for k in OVERALL_KEYS
                if k in self.current_json_data
            }
            self.file_text.insert(tk.END, tr("hdr_overall"))
            formatted_overall = json.dumps(overall_data, indent=4, ensure_ascii=False)
            self.file_text.insert(tk.END, formatted_overall)

        elif idx == 1:
            formatted_json = json.dumps(self.current_json_data, indent=4, ensure_ascii=False)
            self.file_text.insert(tk.END, formatted_json)

        else:
            section_data = self.current_json_data.get(selected)
            self.file_text.insert(tk.END, tr("hdr_section", v=selected))
            formatted_section = json.dumps(section_data, indent=4, ensure_ascii=False)
            self.file_text.insert(tk.END, formatted_section)

    # Nastaví štýl grafu podľa tmavého/svetlého režimu a vráti priehľadnosť mriežky.
    def _apply_plot_style(self):
        import matplotlib.pyplot as plt
        plt.style.use("dark_background" if self.is_dark_mode else "default")
        return 0.3 if self.is_dark_mode else 0.5

    # Zistí, či záznam HV stability obsahuje aspoň jednu z práve zvolených kriviek (CURRENT / CURRENT_RMS).
    def _hv_has_data(self, hv):
        return bool(
            (self.plot_hv_current_var.get() and hv["current_vals"] is not None)
            or (self.plot_hv_rms_var.get() and hv["current_rms_vals"] is not None)
        )

    # Vykreslí HV stability graf (prúd v čase) do osí ax. Prepínače CURRENT / CURRENT_RMS
    # platia výlučne pre tento graf. items = zoznam (popis_do_legendy, hv_data); prázdny popis = bez predpony.
    def _draw_hv_stability(self, ax, items, grid_alpha, title=None):
        show_curr = self.plot_hv_current_var.get()
        show_rms = self.plot_hv_rms_var.get()
        connect_pts = self.plot_connect_hv_var.get()

        for prefix, hv in items:
            t_vals = hv["time_vals"]
            for key, enabled, name, marker, style in (
                ("current_vals", show_curr, "CURRENT", "o", "-"),
                ("current_rms_vals", show_rms, "CURRENT_RMS", "s", "--"),
            ):
                vals = hv[key]
                if enabled and vals is not None:
                    ax.plot(
                        t_vals[:len(vals)], vals,
                        marker=marker, markersize=3,
                        linestyle=style if connect_pts else "None",
                        linewidth=1.5,
                        label=f"{prefix} — {name}" if prefix else name
                    )

        active = [n for n, on in (("CURRENT", show_curr), ("CURRENT_RMS", show_rms)) if on]
        ax.set_title(title or f"HV Stability — {' & '.join(active)}", fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel("Time [s]", fontsize=10)
        ax.set_ylabel("Current", fontsize=10)
        ax.grid(True, linestyle='--', alpha=grid_alpha)
        ax.legend(loc='best', fontsize=8)

    # Vytvorí graf z jedného načítaného JSON súboru (HV stability alebo I-V charakteristika).
    def create_graph_from_results(self):
        if not self.current_json_data:
            messagebox.showwarning(tr("warn_title"), tr("msg_graph_load_first"))
            return

        results = self.current_json_data.get("results")
        if not results:
            messagebox.showwarning(tr("warn_title"), tr("msg_no_results"))
            return

        try:
            import matplotlib.pyplot as plt
        except ImportError:
            messagebox.showerror(tr("err_library"), tr("msg_matplotlib"))
            return

        fname = os.path.basename(self.file_path_var.get())
        sn = extract_serial_number(self.current_json_data, fname)
        sn_base = sn if sn and sn != "N/A" else "graph"

        # --- HV stability: zobrazí zvolené krivky CURRENT / CURRENT_RMS ---
        if is_hv_stability_record(self.current_json_data, fname):
            if not self.plot_hv_current_var.get() and not self.plot_hv_rms_var.get():
                messagebox.showwarning(tr("warn_title"), tr("msg_pick_curve"))
                return

            hv_data = extract_hv_stability_data(self.current_json_data)
            if hv_data:
                if not self._hv_has_data(hv_data):
                    messagebox.showwarning(tr("err_data"), tr("msg_no_quantity"))
                    return

                plt.close("all")
                grid_alpha = self._apply_plot_style()
                fig, ax = plt.subplots(figsize=(9, 6))

                title_parts = ["HV Stability"]
                if sn and sn != "N/A":
                    title_parts.append(f"SN: {sn}")
                if hv_data.get("set_voltage") is not None:
                    title_parts.append(f"Vset: {hv_data['set_voltage']} V")

                self._draw_hv_stability(ax, [("", hv_data)], grid_alpha, title=" | ".join(title_parts))
                plt.tight_layout()
                self.configure_figure_save_action(fig, base_name=sn_base)
                plt.show()
                return

        # --- I-V charakteristika ---
        voltage_vals, current_vals, vbd_val, xlabel, ylabel = extract_iv_data_from_results(results)
        if voltage_vals is None or current_vals is None:
            messagebox.showerror(tr("err_data"), tr("msg_no_valid_plot"))
            return

        plt.close("all")
        grid_alpha = self._apply_plot_style()
        dark = self.is_dark_mode
        line_color = "#3399ff" if dark else "#0056b3"
        vbd_color = "#ff4d4d" if dark else "#c5221f"

        fig, ax = plt.subplots(figsize=(9, 6))
        ax.plot(
            voltage_vals, current_vals,
            marker='o', markersize=3,
            linestyle='-' if self.plot_connect_iv_var.get() else 'None',
            color=line_color, label=tr("plot_iv_curve")
        )

        if vbd_val is not None:
            ax.axvline(x=vbd_val, color=vbd_color, linestyle='--', linewidth=1.8, label=f'VBD ({vbd_val} V)')
            y_max = max(current_vals) if current_vals else 0
            ax.text(vbd_val, y_max * 0.5, f'  VBD = {vbd_val} V', color=vbd_color,
                    fontweight='bold', verticalalignment='center')
            props = dict(boxstyle='round,pad=0.5', facecolor="#222222" if dark else "#f8f9fa",
                         edgecolor="#555555" if dark else "#adb5bd", alpha=0.9)
            ax.text(0.04, 0.92, f"VBD: {vbd_val} V", transform=ax.transAxes, fontsize=10, fontweight='bold',
                    color="white" if dark else "#212529", verticalalignment='top', bbox=props)

        ax.set_title(tr("plot_iv_title"), fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel(xlabel, fontsize=10)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.grid(True, linestyle='--', alpha=grid_alpha)
        ax.legend(loc='lower right')

        plt.tight_layout()
        self.configure_figure_save_action(fig, base_name=sn_base)
        plt.show()

    # Vytvorí záložku Hromadná kontrola (filtre, voľby grafu, HV stability voľby a tabuľka testov).
    def setup_folder_tab(self):
        filter_frame = ttk.LabelFrame(self.tab_folder, text=tr("filter_frame"), padding=8)
        filter_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(filter_frame, text=tr("flt_search")).grid(row=0, column=0, sticky="w", padx=(5, 2), pady=2)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.refresh_tree_display())
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=16)
        search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=2)

        ttk.Label(filter_frame, text=tr("flt_status")).grid(row=0, column=2, sticky="w", padx=(0, 2), pady=2)
        self.status_filter_var = tk.StringVar()
        status_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.status_filter_var,
            values=[tr(k) for k in STATUS_KEYS],
            state="readonly",
            width=18
        )
        status_combo.grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=2)
        status_combo.current(0)
        self.status_combo = status_combo
        status_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree_display())

        ttk.Checkbutton(
            filter_frame,
            text=tr("only_recovery"),
            variable=self.filter_recovery_var,
            command=self.refresh_tree_display,
            bootstyle="square-toggle"
        ).grid(row=0, column=4, sticky="w", padx=(0, 10), pady=2)

        ttk.Checkbutton(
            filter_frame,
            text=tr("only_hv"),
            variable=self.filter_hvstability_var,
            command=self.refresh_tree_display,
            bootstyle="square-toggle"
        ).grid(row=0, column=5, sticky="w", padx=(0, 15), pady=2)

        ttk.Label(filter_frame, text=tr("sort_label")).grid(row=0, column=6, sticky="w", padx=(0, 2), pady=2)
        self.sort_by_var = tk.StringVar()
        sort_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.sort_by_var,
            values=[tr(k) for k in SORT_KEYS],
            state="readonly",
            width=16
        )
        sort_combo.grid(row=0, column=7, sticky="ew", padx=(0, 5), pady=2)
        sort_combo.current(1)
        self.sort_combo = sort_combo
        sort_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree_display())

        self.sort_order_var = tk.StringVar()
        order_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.sort_order_var,
            values=[tr(k) for k in ORDER_KEYS],
            state="readonly",
            width=14
        )
        order_combo.grid(row=0, column=8, sticky="ew", padx=(0, 5), pady=2)
        order_combo.current(1)
        self.order_combo = order_combo
        order_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree_display())

        filter_frame.columnconfigure(1, weight=1)
        filter_frame.columnconfigure(3, weight=1)

        graph_options_frame = ttk.LabelFrame(self.tab_folder, text=tr("graph_frame"), padding=8)
        graph_options_frame.pack(fill="x", padx=10, pady=5)

        ttk.Button(graph_options_frame, text=tr("sel_all"), command=self.select_all_visible_items, bootstyle="outline-info").pack(side="left", padx=4)
        ttk.Button(graph_options_frame, text=tr("desel_all"), command=self.deselect_all_items, bootstyle="outline-secondary").pack(side="left", padx=4)

        # Prepínače popisov grafu (SN / Dátum / Stav / VBD) - zapínajú sa v záložke Nastavenia
        self.graph_sep_main = ttk.Separator(graph_options_frame, orient="vertical")
        self.graph_sep_main.pack(side="left", fill="y", padx=8)

        self.label_opts_frame = ttk.Frame(graph_options_frame)
        ttk.Separator(self.label_opts_frame, orient="vertical").pack(side="left", fill="y", padx=8)
        ttk.Checkbutton(self.label_opts_frame, text=tr("lbl_sn"), variable=self.plot_show_module_var, bootstyle="square-toggle").pack(side="left", padx=4)
        ttk.Checkbutton(self.label_opts_frame, text=tr("lbl_date"), variable=self.plot_show_date_var, bootstyle="square-toggle").pack(side="left", padx=4)
        ttk.Checkbutton(self.label_opts_frame, text=tr("lbl_status"), variable=self.plot_show_status_var, bootstyle="square-toggle").pack(side="left", padx=4)
        ttk.Checkbutton(self.label_opts_frame, text=tr("lbl_vbd"), variable=self.plot_show_vbd_var, bootstyle="square-toggle").pack(side="left", padx=4)
        self.apply_label_options_visibility()

        ttk.Checkbutton(graph_options_frame, text=tr("connect_iv"), variable=self.plot_connect_iv_var, bootstyle="square-toggle").pack(side="left", padx=4)

        btn_plot_multiple = ttk.Button(
            graph_options_frame,
            text=tr("plot_multi"),
            command=self.plot_selected_folder_results,
            bootstyle="success"
        )
        btn_plot_multiple.pack(side="left", padx=12)

        # Voľby HV stability grafu: CURRENT / CURRENT_RMS platia iba pre HV stability graf
        hv_options_frame = ttk.LabelFrame(self.tab_folder, text=tr("hv_frame"), padding=8)
        hv_options_frame.pack(fill="x", padx=10, pady=5)
        ttk.Checkbutton(hv_options_frame, text=tr("hv_current"), variable=self.plot_hv_current_var, bootstyle="square-toggle").pack(side="left", padx=4)
        ttk.Checkbutton(hv_options_frame, text=tr("hv_rms"), variable=self.plot_hv_rms_var, bootstyle="square-toggle").pack(side="left", padx=4)
        ttk.Checkbutton(hv_options_frame, text=tr("connect_hv"), variable=self.plot_connect_hv_var, bootstyle="square-toggle").pack(side="left", padx=4)
        ttk.Separator(hv_options_frame, orient="vertical").pack(side="left", fill="y", padx=8)
        ttk.Checkbutton(hv_options_frame, text=tr("same_window"), variable=self.plot_same_window_var, bootstyle="square-toggle").pack(side="left", padx=4)

        stats_bar = ttk.Frame(self.tab_folder)
        stats_bar.pack(fill="x", padx=10, pady=(2, 5))

        self.stats_label = ttk.Label(
            stats_bar,
            text=tr("loading"),
            font=(UI_FONT_FAMILY, 10, "bold"),
            padding=(5, 2)
        )
        self.stats_label.pack(side="left", fill="x", expand=True)

        ttk.Button(
            stats_bar,
            text=tr("collapse_all"),
            command=self.collapse_all_nodes,
            bootstyle="outline-secondary"
        ).pack(side="right", padx=3)

        ttk.Button(
            stats_bar,
            text=tr("expand_all"),
            command=self.expand_all_nodes,
            bootstyle="outline-secondary"
        ).pack(side="right", padx=3)

        table_frame = ttk.LabelFrame(self.tab_folder, text=tr("table_frame"), padding=8)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("chk", "filename", "test_type", "date", "passed")
        self.tree_folder = ttk.Treeview(table_frame, columns=columns, show="tree headings", selectmode="extended")

        self.tree_folder.heading("#0", text=tr("col_module"), command=lambda: self.set_sort_column("sn"))
        self.tree_folder.heading("chk", text=tr("col_select"), command=self.toggle_all_checkboxes)
        self.tree_folder.heading("filename", text=tr("col_file"), command=lambda: self.set_sort_column("filename"))
        self.tree_folder.heading("test_type", text=tr("col_type"), command=lambda: self.set_sort_column("type"))
        self.tree_folder.heading("date", text=tr("col_date"), command=lambda: self.set_sort_column("date"))
        self.tree_folder.heading("passed", text=tr("col_passed"))

        self.tree_folder.column("#0", width=220, minwidth=180, stretch=True, anchor="w")
        self.tree_folder.column("chk", width=75, minwidth=60, stretch=False, anchor="center")
        self.tree_folder.column("filename", width=260, minwidth=200, stretch=True, anchor="w")
        self.tree_folder.column("test_type", width=220, minwidth=160, stretch=True, anchor="w")
        self.tree_folder.column("date", width=180, minwidth=150, stretch=False, anchor="center")
        self.tree_folder.column("passed", width=170, minwidth=140, stretch=False, anchor="center")

        v_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree_folder.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree_folder.xview)
        self.tree_folder.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        self.tree_folder.pack(side="left", fill="both", expand=True)

        self.tree_folder.bind("<Double-1>", self.on_tree_row_double_click)
        self.tree_folder.bind("<Button-1>", self.on_tree_click)
        self.tree_folder.bind("<Button-3>", self.show_context_menu)
        self.tree_folder.bind("<Button-2>", self.show_context_menu)

    # Vytvorí záložku Funkcie (prihlásenie a spúšťanie funkcií z modulu 'funkcie').
    def setup_functions_tab(self):
        self.user_info_frame = ttk.LabelFrame(self.tab_functions, text=tr("user_frame"), padding=12)
        self.user_info_frame.pack(fill="x", padx=10, pady=10)

        user_info_inner = ttk.Frame(self.user_info_frame)
        user_info_inner.pack(fill="x", expand=True)

        self.lbl_logged_user = ttk.Label(user_info_inner, text="user: ", font=(UI_FONT_FAMILY, 11, "bold"))
        self.lbl_logged_user.pack(side="left", padx=5)

        self.auth_frame = ttk.LabelFrame(self.tab_functions, text=tr("auth_frame"), padding=15)
        self.auth_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(self.auth_frame, text="Access Code 1:").grid(row=0, column=0, sticky="w", padx=5, pady=8)
        self.access_code1_var = tk.StringVar()
        self.entry_code1 = ttk.Entry(self.auth_frame, textvariable=self.access_code1_var, show="*", width=35)
        self.entry_code1.grid(row=0, column=1, sticky="ew", padx=5, pady=8)
        self.entry_code1.bind("<Return>", lambda e: self.on_login_and_load_functions())

        ttk.Label(self.auth_frame, text="Access Code 2:").grid(row=1, column=0, sticky="w", padx=5, pady=8)
        self.access_code2_var = tk.StringVar()
        self.entry_code2 = ttk.Entry(self.auth_frame, textvariable=self.access_code2_var, show="*", width=35)
        self.entry_code2.grid(row=1, column=1, sticky="ew", padx=5, pady=8)
        self.entry_code2.bind("<Return>", lambda e: self.on_login_and_load_functions())

        self.show_codes_var = tk.BooleanVar(value=False)
        show_checkbox = ttk.Checkbutton(
            self.auth_frame,
            text=tr("show_codes"),
            variable=self.show_codes_var,
            command=self.toggle_show_codes,
            bootstyle="square-toggle"
        )
        show_checkbox.grid(row=2, column=1, sticky="w", padx=5, pady=5)

        btn_login = ttk.Button(self.auth_frame, text=tr("login_btn"), command=self.on_login_and_load_functions, bootstyle="primary")
        btn_login.grid(row=3, column=1, sticky="w", padx=5, pady=12)

        self.auth_frame.columnconfigure(1, weight=1)

        exec_frame = ttk.LabelFrame(self.tab_functions, text=tr("avail_frame"), padding=15)
        exec_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        ttk.Label(exec_frame, text=tr("sel_fn")).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.selected_fn_var = tk.StringVar()
        self.fn_combo = ttk.Combobox(exec_frame, textvariable=self.selected_fn_var, state="readonly", width=40)
        self.fn_combo.grid(row=0, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        self.fn_combo.bind("<<ComboboxSelected>>", self.display_function_description)

        ttk.Label(exec_frame, text=tr("fn_args")).grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.fn_args_var = tk.StringVar(value="args")
        fn_args_entry = ttk.Entry(exec_frame, textvariable=self.fn_args_var, width=40)
        fn_args_entry.grid(row=1, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        ttk.Label(exec_frame, text=tr("fn_args_hint"), font=(UI_FONT_FAMILY, 8, "italic")).grid(row=2, column=1, columnspan=2, sticky="w", padx=5, pady=0)

        ttk.Label(exec_frame, text=tr("fn_desc_label")).grid(row=3, column=0, sticky="nw", padx=5, pady=5)

        desc_container = ttk.Frame(exec_frame)
        desc_container.grid(row=3, column=1, columnspan=2, sticky="nsew", padx=5, pady=5)

        self.fn_desc_text = tk.Text(desc_container, wrap="word", height=6)
        self.fn_desc_text.pack(side="left", fill="both", expand=True)

        fn_scroll = ttk.Scrollbar(desc_container, orient="vertical", command=self.fn_desc_text.yview)
        fn_scroll.pack(side="right", fill="y")
        self.fn_desc_text.config(yscrollcommand=fn_scroll.set)
        self.fn_desc_text.config(state="disabled")

        status_box = ttk.Frame(exec_frame)
        status_box.grid(row=4, column=1, columnspan=2, sticky="ew", padx=5, pady=5)

        self.fn_status_label = ttk.Label(status_box, text=tr("fn_ready"), font=(UI_FONT_FAMILY, 9, "bold"))
        self.fn_status_label.pack(side="left", padx=(0, 15))

        self.fn_progress = ttk.Progressbar(status_box, mode='indeterminate', length=220, bootstyle="success-striped")
        self.fn_progress.pack(side="left", padx=5)

        btn_box = ttk.Frame(exec_frame)
        btn_box.grid(row=5, column=1, columnspan=2, sticky="w", padx=5, pady=10)

        self.btn_exec = ttk.Button(btn_box, text=tr("fn_exec"), command=self.execute_selected_function, bootstyle="success")
        self.btn_exec.pack(side="left", padx=(0, 10))

        exec_frame.columnconfigure(1, weight=1)
        exec_frame.rowconfigure(3, weight=1)

    # Zobrazí/skryje zadávané prístupové kódy.
    def toggle_show_codes(self):
        show_char = "" if self.show_codes_var.get() else "*"
        self.entry_code1.config(show=show_char)
        self.entry_code2.config(show=show_char)

    # Prihlási používateľa do ITk DB a načíta zoznam funkcií z externého modulu.
    def on_login_and_load_functions(self):
        code1 = self.access_code1_var.get().strip()
        code2 = self.access_code2_var.get().strip()

        if not code1 or not code2:
            messagebox.showwarning(tr("warn_title"), tr("msg_codes"))
            return

        try:
            self.client_instance = login(code1, code2)
            global fn_module
            fn_module = load_external_module("funkcie")

            if fn_module is None:
                messagebox.showerror(tr("err_title"), tr("msg_fn_file_missing"))
                return

            try:
                user_data = self.client_instance.get("getUser", json={"userIdentity": self.client_instance.user.identity})
                if isinstance(user_data, dict):
                    first_name = user_data.get("firstName", "")
                    last_name = user_data.get("lastName", "")

                    inst_code = ""
                    institutions = user_data.get("institutions", [])
                    if isinstance(institutions, list):
                        for inst in institutions:
                            if isinstance(inst, dict) and inst.get("default") is True:
                                inst_code = inst.get("code", "")
                                break
                        if not inst_code and institutions and isinstance(institutions[0], dict):
                            inst_code = institutions[0].get("code", "")

                    user_str_parts = [p for p in [first_name, last_name, inst_code] if p]
                    if user_str_parts:
                        user_display = " ".join(user_str_parts)
                        self.title(f"{self.base_title} | user: {user_display}")
                        self.lbl_logged_user.config(text=f"user: {user_display}")
            except Exception as ex:
                print("Chyba pri získavaní informácií o používateľovi:", ex)

            self.auth_frame.pack_forget()

            self.loaded_functions.clear()
            for name, obj in inspect.getmembers(fn_module, inspect.isfunction):
                if obj.__module__ == fn_module.__name__:
                    self.loaded_functions[name] = obj

            func_names = list(self.loaded_functions.keys())
            self.fn_combo['values'] = func_names
            if func_names:
                self.fn_combo.current(0)
                self.display_function_description()

            messagebox.showinfo(tr("ok_title"), tr("msg_auth_ok"))

        except Exception as e:
            messagebox.showerror(tr("err_title"), tr("auth_fail", e=e))

    # Zobrazí popis (docstring) vybranej funkcie.
    def display_function_description(self, event=None):
        fn_name = self.selected_fn_var.get()
        if not fn_name or fn_name not in self.loaded_functions:
            return

        fn_obj = self.loaded_functions[fn_name]
        doc = inspect.getdoc(fn_obj) or tr("no_doc_fn")

        self.fn_desc_text.config(state="normal")
        self.fn_desc_text.delete("1.0", tk.END)
        self.fn_desc_text.insert(tk.END, tr("fn_desc_fmt", fn=fn_name, doc=doc))
        self.fn_desc_text.config(state="disabled")

    # Spustí vybranú funkciu s argumentmi zo vstupného poľa v samostatnom vlákne.
    def execute_selected_function(self):
        fn_name = self.selected_fn_var.get()
        if not fn_name or fn_name not in self.loaded_functions:
            messagebox.showwarning(tr("warn_title"), tr("msg_pick_fn"))
            return

        if fn_module is not None:
            setattr(fn_module, "client", self.client_instance)
            setattr(fn_module, "bad_connection", self.bad_connection)
            setattr(fn_module, "w_data", self.w_data)

        self.btn_exec.config(state="disabled")
        self.fn_status_label.config(text=tr("fn_running"), bootstyle="warning")
        self.fn_progress.start(10)

        fn_obj = self.loaded_functions[fn_name]
        raw_args = self.fn_args_var.get().strip()

        eval_context = {
            "client": self.client_instance,
            "data": self.current_json_data,
            "bad_connection": self.bad_connection,
            "w_data": self.w_data,
            "verbose": True,
            "args": argparse.Namespace(verbose=True),
        }

        args_list = []
        if raw_args:
            parts = [p.strip() for p in raw_args.split(",")]
            for part in parts:
                if not part:
                    continue
                try:
                    val = eval(part, {"__builtins__": {}}, eval_context)
                    args_list.append(val)
                except Exception:
                    args_list.append(part)

        # Zavolá funkciu na pozadí a výsledok odovzdá GUI vláknu.
        def run_in_thread():
            try:
                result = fn_obj(*args_list)
                self.after(0, lambda r=result: self.on_function_success(fn_name, r))
            except Exception as e:
                self.after(0, lambda err=e: self.on_function_error(fn_name, err))

        threading.Thread(target=run_in_thread, daemon=True).start()

    # Po úspešnom behu funkcie zastaví indikátor a zobrazí výsledok.
    def on_function_success(self, fn_name, result):
        self.fn_progress.stop()
        self.btn_exec.config(state="normal")
        self.fn_status_label.config(text=tr("fn_done"), bootstyle="success")
        messagebox.showinfo(tr("result_title"), tr("fn_success_msg", fn=fn_name, r=result))

    # Po chybe funkcie zastaví indikátor a zobrazí chybové hlásenie.
    def on_function_error(self, fn_name, error):
        self.fn_progress.stop()
        self.btn_exec.config(state="normal")
        self.fn_status_label.config(text=tr("fn_error"), bootstyle="danger")
        messagebox.showerror(tr("err_title"), tr("err_fn_exec", fn=fn_name, e=error))

    # Vytvorí záložku Class Inspector.
    def setup_class_tab(self):
        main_frame = ttk.LabelFrame(self.tab_class, text=tr("class_frame"), padding=10)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(top_frame, text=tr("sel_class"), anchor="w").pack(side="left", padx=(0, 5))

        self.selected_class_var = tk.StringVar()
        self.class_combo = ttk.Combobox(top_frame, textvariable=self.selected_class_var, state="readonly", width=30)
        self.class_combo.pack(side="left", padx=5)
        self.class_combo.bind("<<ComboboxSelected>>", self.display_class_info)

        reload_btn = ttk.Button(top_frame, text=tr("reload"), command=self.load_classes)
        reload_btn.pack(side="left", padx=5)

        ttk.Label(main_frame, text=tr("class_detail"), anchor="w").pack(fill="x", pady=(5, 2))

        text_container = ttk.Frame(main_frame)
        text_container.pack(fill="both", expand=True)

        self.class_info_text = tk.Text(text_container, wrap="word")
        self.class_info_text.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(text_container, orient="vertical", command=self.class_info_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.class_info_text.config(yscrollcommand=scrollbar.set)

        self.classes_dict = {}
        self.load_classes()

    # Načíta zoznam tried z externého modulu do výberového zoznamu.
    def load_classes(self):
        self.classes_dict.clear()

        if mg is None:
            self.class_info_text.delete("1.0", tk.END)
            self.class_info_text.insert(
                tk.END,
                tr("cls_module_missing")
            )
            return

        for name, obj in inspect.getmembers(mg, inspect.isclass):
            if obj.__module__ in (mg.__name__, 'modulegazda'):
                self.classes_dict[name] = obj

        class_names = list(self.classes_dict.keys())
        self.class_combo['values'] = class_names

        if class_names:
            self.class_combo.current(0)
            self.display_class_info()
        else:
            self.class_info_text.delete("1.0", tk.END)
            self.class_info_text.insert(tk.END, tr("cls_none"))

    # Zobrazí informácie o vybranej triede (dedičnosť, dokumentácia, metódy, atribúty).
    def display_class_info(self, event=None):
        class_name = self.selected_class_var.get()
        if not class_name or class_name not in self.classes_dict:
            return

        cls_obj = self.classes_dict[class_name]

        docstring = inspect.getdoc(cls_obj) or tr("cls_no_doc")
        bases = [b.__name__ for b in cls_obj.__bases__]
        methods = [name for name, _ in inspect.getmembers(cls_obj, predicate=inspect.isroutine)]
        attributes = [name for name in cls_obj.__dict__.keys() if not name.startswith('__')]

        output = [
            tr("cls_header", n=class_name),
            tr("cls_inherits", v=', '.join(bases)),
            tr("cls_doc_hdr"),
            f"{docstring}",
            tr("cls_methods_hdr", n=len(methods)),
            ", ".join(methods) if methods else tr("cls_no_methods"),
            tr("cls_attrs_hdr", n=len(attributes)),
            ", ".join(attributes) if attributes else tr("cls_no_attrs")
        ]

        self.class_info_text.delete("1.0", tk.END)
        self.class_info_text.insert(tk.END, "\n".join(output))

    # Vytvorí záložku About.
    def setup_about_tab(self):
        main_frame = ttk.LabelFrame(self.tab_about, text=tr("about_frame"), padding=10)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        text_container = ttk.Frame(main_frame)
        text_container.pack(fill="both", expand=True)

        self.about_text = tk.Text(text_container, wrap="word", font=(UI_FONT_FAMILY, 10))
        self.about_text.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(text_container, orient="vertical", command=self.about_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.about_text.config(yscrollcommand=scrollbar.set)

        self.about_text.tag_bind("git_link", "<Button-1>", self._on_about_link_click)
        self.about_text.tag_bind("git_link", "<Enter>", lambda e: self.about_text.config(cursor="hand2"))
        self.about_text.tag_bind("git_link", "<Leave>", lambda e: self.about_text.config(cursor=""))

        self.fill_about_text()

    # Otvorí v prehliadači odkaz, na ktorý sa kliklo v texte About.
    def _on_about_link_click(self, event):
        idx = self.about_text.index(f"@{event.x},{event.y}")
        ranges = self.about_text.tag_ranges("git_link")
        for i in range(0, len(ranges), 2):
            start, end = ranges[i], ranges[i + 1]
            if self.about_text.compare(start, "<=", idx) and self.about_text.compare(idx, "<", end):
                url = self.about_text.get(start, end).strip()
                if url:
                    webbrowser.open(url)
                break

    # Naplní záložku About textom v aktuálnom jazyku.
    def fill_about_text(self):
        self.about_text.config(state="normal")
        self.about_text.delete("1.0", tk.END)
        content = tr("about_text")
        self.about_text.insert(tk.END, content)

        for prefix in ("https://", "http://"):
            start_pos = "1.0"
            while True:
                pos = self.about_text.search(prefix, start_pos, stopindex=tk.END)
                if not pos:
                    break
                line_end = self.about_text.index(f"{pos} lineend")
                line_text = self.about_text.get(pos, line_end)
                url = line_text.split()[0].rstrip(".,;:)")
                end_pos = f"{pos}+{len(url)}c"
                self.about_text.tag_add("git_link", pos, end_pos)
                start_pos = end_pos

        self.apply_theme_colors()
        self.about_text.config(state="disabled")

    # ------------------------------------------------------------------ Nastavenia & jazyk

    # Vytvorí záložku Nastavenia (jazyk, priečinky, režim, voľby popisov grafu a parametre stat).
    def setup_settings_tab(self):
        # 1. Jazyk & Farebný režim (Dark / Light)
        lang_frame = ttk.LabelFrame(self.tab_settings, text=tr("set_lang_frame"), padding=15)
        lang_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(lang_frame, text=tr("set_lang_label")).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.lang_var = tk.StringVar(value=LANG_NAMES[LANG])
        self.lang_combo = ttk.Combobox(
            lang_frame,
            textvariable=self.lang_var,
            values=[LANG_NAMES[c] for c in LANG_CODES],
            state="readonly",
            width=20
        )
        self.lang_combo.grid(row=0, column=1, sticky="w", padx=5, pady=5)
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_language_selected)

        ttk.Label(lang_frame, text=tr("set_theme_label")).grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.btn_theme = ttk.Button(
            lang_frame,
            text=tr("theme_dark") if self.is_dark_mode else tr("theme_light"),
            command=self.toggle_theme,
            bootstyle="outline-light" if self.is_dark_mode else "outline-dark"
        )
        self.btn_theme.grid(row=1, column=1, sticky="w", padx=5, pady=5)

        # 2. Nastavenie priečinka (Dáta)
        data_folder_frame = ttk.LabelFrame(self.tab_settings, text=tr("folder_frame"), padding=15)
        data_folder_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(data_folder_frame, text=tr("folder_label")).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        folder_entry = ttk.Entry(data_folder_frame, textvariable=self.folder_path_var)
        folder_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        folder_entry.bind("<Return>", lambda e: self.on_data_folder_changed())

        ttk.Button(
            data_folder_frame,
            text=tr("browse"),
            command=self.browse_folder
        ).grid(row=0, column=2, padx=4, pady=5)

        ttk.Button(
            data_folder_frame,
            text=tr("scan_btn"),
            command=self.on_data_folder_changed,
            bootstyle="primary"
        ).grid(row=0, column=3, padx=4, pady=5)

        ttk.Button(
            data_folder_frame,
            text=tr("open_os"),
            command=lambda: self.open_directory_in_os(self.folder_path_var.get()),
            bootstyle="outline-info"
        ).grid(row=0, column=4, padx=4, pady=5)

        self.settings_data_count_label = ttk.Label(
            data_folder_frame,
            text=tr("loaded_files_none"),
            font=(UI_FONT_FAMILY, 9, "bold")
        )
        self.settings_data_count_label.grid(row=1, column=1, columnspan=4, sticky="w", padx=5, pady=(2, 0))

        data_folder_frame.columnconfigure(1, weight=1)

        # 3. Nastavenie priečinka pre grafy
        graphs_folder_frame = ttk.LabelFrame(self.tab_settings, text=tr("graphs_folder_frame"), padding=15)
        graphs_folder_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(graphs_folder_frame, text=tr("graphs_folder_label")).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        graphs_entry = ttk.Entry(graphs_folder_frame, textvariable=self.graphs_folder_var)
        graphs_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        graphs_entry.bind("<Return>", lambda e: self.on_graphs_folder_changed())

        ttk.Button(
            graphs_folder_frame,
            text=tr("browse"),
            command=self.browse_graphs_folder
        ).grid(row=0, column=2, padx=4, pady=5)

        ttk.Button(
            graphs_folder_frame,
            text=tr("open_os"),
            command=lambda: self.open_directory_in_os(self.get_graphs_folder()),
            bootstyle="outline-info"
        ).grid(row=0, column=3, padx=4, pady=5)

        graphs_folder_frame.columnconfigure(1, weight=1)

        # 4. Nastavenia hromadného grafu
        graph_frame = ttk.LabelFrame(self.tab_settings, text=tr("set_graph_frame"), padding=15)
        graph_frame.pack(fill="x", padx=10, pady=10)

        ttk.Checkbutton(
            graph_frame,
            text=tr("set_label_opts"),
            variable=self.show_label_options_var,
            command=self.on_label_options_toggled,
            bootstyle="square-toggle"
        ).pack(anchor="w", padx=5, pady=5)

        ttk.Label(
            graph_frame,
            text=tr("set_label_hint"),
            font=(UI_FONT_FAMILY, 8, "italic"),
            wraplength=900,
            justify="left"
        ).pack(anchor="w", padx=5, pady=(0, 5))

        # 5. Parametre odhadu (stat) registrované za prvými tromi argumentmi
        stat_frame = ttk.LabelFrame(self.tab_settings, text=tr("set_stat_frame"), padding=15)
        stat_frame.pack(fill="x", padx=10, pady=10)

        self.stat_param_vars = {}
        stat_values = SETTINGS.get("stat_params", {})

        for row_idx, (param_name, default_val) in enumerate(EXTRA_STAT_DEFAULTS.items()):
            current_val = stat_values.get(param_name, default_val)
            ttk.Label(stat_frame, text=f"{param_name}:").grid(row=row_idx, column=0, sticky="w", padx=5, pady=4)

            if isinstance(default_val, bool):
                var = tk.BooleanVar(value=bool(current_val))
                ttk.Checkbutton(stat_frame, variable=var, bootstyle="square-toggle").grid(
                    row=row_idx, column=1, sticky="w", padx=5, pady=4
                )
            else:
                var = tk.StringVar(value=str(current_val))
                entry = ttk.Entry(stat_frame, textvariable=var, width=20)
                entry.grid(row=row_idx, column=1, sticky="w", padx=5, pady=4)
                entry.bind("<Return>", lambda e: self.on_stat_params_saved())

            self.stat_param_vars[param_name] = (var, default_val)

        ttk.Button(
            stat_frame,
            text=tr("set_stat_save"),
            command=self.on_stat_params_saved,
            bootstyle="success"
        ).grid(row=len(EXTRA_STAT_DEFAULTS), column=1, sticky="w", padx=5, pady=(8, 2))

    # Uloží upravené parametre funkcie stat() do settings.json a prepočíta štatistiku.
    def on_stat_params_saved(self):
        updated = {}
        for name, (var, default_val) in getattr(self, "stat_param_vars", {}).items():
            updated[name] = _coerce_to_default_type(var.get(), default_val)
        SETTINGS["stat_params"] = updated
        save_settings(SETTINGS)
        if hasattr(self, "refresh_stats"):
            self.refresh_stats()

    # Uloží novú cestu k priečinku s dátami a znovu ho prehľadá.
    def on_data_folder_changed(self):
        new_path = self.folder_path_var.get().strip()
        if not new_path:
            new_path = DEFAULT_DATA_FOLDER
            self.folder_path_var.set(new_path)
        SETTINGS["data_folder"] = new_path
        save_settings(SETTINGS)
        self.scan_folder_json_files()

    # Uloží novú cestu k priečinku pre grafy (vytvorí ho, ak neexistuje).
    def on_graphs_folder_changed(self):
        new_path = self.graphs_folder_var.get().strip()
        if not new_path:
            new_path = os.path.join(
                os.path.dirname(os.path.abspath(self.folder_path_var.get().strip() or DEFAULT_DATA_FOLDER)),
                "graphs"
            )
            self.graphs_folder_var.set(new_path)
        os.makedirs(new_path, exist_ok=True)
        SETTINGS["graphs_folder"] = new_path
        save_settings(SETTINGS)

    # Otvorí dialóg na výber priečinka pre grafy.
    def browse_graphs_folder(self):
        initial = self.graphs_folder_var.get().strip() or self.get_graphs_folder()
        selected_dir = filedialog.askdirectory(
            title=tr("dlg_choose_graphs_folder"),
            initialdir=initial if os.path.exists(initial) else BASE_DIR
        )
        if selected_dir:
            self.graphs_folder_var.set(selected_dir)
            self.on_graphs_folder_changed()

    # Prepne jazyk podľa výberu v rozbaľovacom zozname.
    def on_language_selected(self, event=None):
        idx = self.lang_combo.current()
        self.set_language(LANG_CODES[idx] if 0 <= idx < len(LANG_CODES) else "sk")

    # Nastaví jazyk aplikácie, uloží ho a prekreslí všetky texty.
    def set_language(self, code):
        global LANG
        if code == LANG:
            return
        LANG = code
        SETTINGS["language"] = code
        save_settings(SETTINGS)
        self.retranslate_ui()

    # Uloží voľbu zobrazenia popisových prepínačov grafu a aktualizuje ich viditeľnosť.
    def on_label_options_toggled(self):
        SETTINGS["show_label_options"] = bool(self.show_label_options_var.get())
        save_settings(SETTINGS)
        self.apply_label_options_visibility()

    # Zobrazí alebo skryje prepínače popisov grafu (SN / Dátum / Stav / VBD).
    def apply_label_options_visibility(self):
        if self.show_label_options_var.get():
            self.label_opts_frame.pack(side="left", fill="y", before=self.graph_sep_main)
        else:
            self.label_opts_frame.pack_forget()

    # Vráti interný kód vybraného filtra stavu (all / passed / failed).
    def get_status_code(self):
        i = self.status_combo.current()
        return STATUS_CODES[i] if 0 <= i < len(STATUS_CODES) else "all"

    # Vráti interný kód vybraného stĺpca zoradenia.
    def get_sort_code(self):
        i = self.sort_combo.current()
        return SORT_CODES[i] if 0 <= i < len(SORT_CODES) else "date"

    # Vráti interný kód smeru zoradenia (asc / desc).
    def get_order_code(self):
        i = self.order_combo.current()
        return ORDER_CODES[i] if 0 <= i < len(ORDER_CODES) else "desc"

    # Nastaví zoradenie podľa stĺpca (opakované kliknutie prepne smer).
    def set_sort_column(self, col_code):
        if self.get_sort_code() == col_code:
            self.order_combo.current(1 if self.get_order_code() == "asc" else 0)
        else:
            self.sort_combo.current(SORT_CODES.index(col_code))
            self.order_combo.current(0)
        self.refresh_tree_display()

    # Znovu zostaví zoznam sekcií JSON-u (po zmene jazyka alebo načítaní).
    def rebuild_section_options(self):
        if self.current_json_data is None:
            return
        idx = max(self.json_section_combo.current(), 0)
        options = [tr("sec_summary"), tr("sec_full"), "Overall"]
        if isinstance(self.current_json_data, dict):
            options.extend(k for k in self.current_json_data.keys() if k not in OVERALL_KEYS)
        self.json_section_combo['values'] = options
        self.json_section_combo.current(min(idx, len(options) - 1))

    # Rekurzívne prepíše texty widgetov na aktuálny jazyk.
    def _retranslate_widget_tree(self, parent):
        for w in parent.winfo_children():
            try:
                key = REV.get(str(w.cget("text")))
            except Exception:
                key = None
            if key:
                try:
                    w.configure(text=tr(key))
                except Exception:
                    pass
            self._retranslate_widget_tree(w)

    # Prepne všetky texty v aplikácii na aktuálny jazyk.
    def retranslate_ui(self):
        """Prepne všetky texty v aplikácii na aktuálny jazyk (LANG)."""
        self._retranslate_widget_tree(self)

        # záložky
        for tab_id in self.notebook.tabs():
            key = REV.get(self.notebook.tab(tab_id, "text"))
            if key:
                self.notebook.tab(tab_id, text=tr(key))

        # kontextové menu
        for i, key in enumerate(("ctx_sn", "ctx_name", "ctx_path")):
            self.context_menu.entryconfigure(i, label=tr(key))

        # rozbaľovacie zoznamy s internými kódmi (výber sa zachová)
        for combo, keys in ((self.status_combo, STATUS_KEYS),
                            (self.sort_combo, SORT_KEYS),
                            (self.order_combo, ORDER_KEYS)):
            idx = max(combo.current(), 0)
            combo.configure(values=[tr(k) for k in keys])
            combo.current(idx)

        # hlavičky tabuľky
        headings = {"#0": "col_module", "chk": "col_select", "filename": "col_file",
                    "test_type": "col_type", "date": "col_date", "passed": "col_passed"}
        for col, key in headings.items():
            self.tree_folder.heading(col, text=tr(key))

        # záložka Štatistika
        self.retranslate_stats()

        # dynamický obsah
        self.fill_about_text()
        self.update_test_status()
        self.rebuild_section_options()
        self.display_json_section()

        idx = self.class_combo.current()
        self.load_classes()
        if 0 < idx < len(self.class_combo['values']):
            self.class_combo.current(idx)
            self.display_class_info()

        self.display_function_description()
        self.scan_folder_json_files()

    # Otvorí dialóg na výber priečinka s JSON súbormi.
    def browse_folder(self):
        initial = self.folder_path_var.get().strip()
        selected_dir = filedialog.askdirectory(
            title=tr("dlg_choose_folder"),
            initialdir=initial if os.path.exists(initial) else BASE_DIR
        )
        if selected_dir:
            self.folder_path_var.set(selected_dir)
            self.on_data_folder_changed()

    # Rozbalí všetky moduly v tabuľke.
    def expand_all_nodes(self):
        for parent in self.tree_folder.get_children():
            self.tree_folder.item(parent, open=True)

    # Zbalí všetky moduly v tabuľke.
    def collapse_all_nodes(self):
        for parent in self.tree_folder.get_children():
            self.tree_folder.item(parent, open=False)

    # Aktualizuje v Nastaveniach text s počtom načítaných súborov a modulov.
    def _update_settings_data_count(self, file_count=0, module_count=0, status_msg=None):
        if not hasattr(self, "settings_data_count_label"):
            return
        if status_msg is not None:
            self.settings_data_count_label.config(text=status_msg)
        elif file_count > 0:
            self.settings_data_count_label.config(
                text=tr("loaded_files_count", n=file_count, m=module_count)
            )
        else:
            self.settings_data_count_label.config(text=tr("loaded_files_none"))

    # Prehľadá priečinok s dátami, načíta JSON súbory a obnoví tabuľku.
    def scan_folder_json_files(self):
        folder_path = self.folder_path_var.get().strip()
        self.raw_folder_data.clear()

        if not os.path.exists(folder_path):
            self.refresh_tree_display()
            self.refresh_stats()
            msg = tr("err_folder_missing", p=folder_path)
            self.stats_label.config(text=msg, bootstyle="danger")
            self._update_settings_data_count(status_msg=msg)
            return

        json_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.json')]

        if not json_files:
            self.refresh_tree_display()
            self.refresh_stats()
            msg = tr("err_no_json", p=folder_path)
            self.stats_label.config(text=msg, bootstyle="warning")
            self._update_settings_data_count(0, 0)
            return

        for filename in json_files:
            full_path = os.path.join(folder_path, filename)
            test_type_str = "N/A"
            tt_code = ""
            tt_name = ""
            date_display = "N/A"
            date_dt = datetime.min
            passed_status = None
            serial_number = None
            is_hv_stab = False
            method_val = None
            is_recovery = False

            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if isinstance(data, dict):
                    serial_number = extract_serial_number(data, filename)
                    if not serial_number or serial_number == "N/A":
                        serial_number = tr("unknown_module")

                    is_hv_stab = is_hv_stability_record(data, filename)

                    tt = data.get("testType")
                    if isinstance(tt, dict):
                        tt_code = str(tt.get("code", ""))
                        tt_name = str(tt.get("name", ""))
                        test_type_str = f"{tt_code} - {tt_name}" if tt_code and tt_name else (tt_code or tt_name or "N/A")
                    elif isinstance(tt, str):
                        test_type_str = tt
                        tt_name = tt
                    else:
                        for known in ["HVSTABILITY", "MODULE_IV_AMAC", "ATLAS18_RECOVERY", "MODULE_IV_PS_V1", "MODULE_IV_PS_BONDED"]:
                            if known in filename:
                                test_type_str = known
                                tt_code = known
                                break

                    raw_date = data.get("date") or data.get("cts") or "N/A"
                    date_display, date_dt = parse_date(raw_date)
                    passed_status = data.get("passed")

                    # METHOD z results (zoznam {"code": "METHOD", "value": ...} alebo slovník)
                    res = data.get("results")
                    if isinstance(res, list):
                        for item in res:
                            if isinstance(item, dict) and str(item.get("code", "")).upper() == "METHOD":
                                method_val = item.get("value")
                    elif isinstance(res, dict):
                        for k, v in res.items():
                            if str(k).upper() == "METHOD":
                                method_val = v
                    if method_val is not None:
                        method_val = str(method_val).strip() or None
                    is_recovery = (not is_hv_stab) and (
                        method_val is not None
                        or "recovery" in tt_code.lower()
                        or "recovery" in tt_name.lower()
                        or "recovery" in filename.lower()
                    )

            except Exception:
                serial_number = filename.split("_")[0] if "_" in filename else tr("load_error_module")
                test_type_str = tr("file_error")

            if not serial_number:
                serial_number = tr("unknown_module")

            file_record = {
                "filename": filename,
                "full_path": full_path,
                "test_type": test_type_str,
                "tt_code": tt_code,
                "tt_name": tt_name,
                "date": date_display,
                "date_dt": date_dt,
                "passed": passed_status,
                "sn": serial_number,
                "is_hv_stability": is_hv_stab,
                "method": method_val,
                "is_recovery": is_recovery
            }

            if serial_number not in self.raw_folder_data:
                self.raw_folder_data[serial_number] = []
            self.raw_folder_data[serial_number].append(file_record)

        self._update_settings_data_count(len(json_files), len(self.raw_folder_data))
        self.refresh_tree_display()
        self.refresh_stats()

    # Prekreslí tabuľku testov podľa vyhľadávania, filtrov a zoradenia (zoskupené podľa modulu).
    def refresh_tree_display(self):
        # zapamätá si rozbalené moduly (podľa SN), aby sa po prekreslení nezbalili
        open_sns = {
            self.tree_folder.item(i, "tags")[1]
            for i in self.tree_folder.get_children()
            if self.tree_folder.item(i, "open") and len(self.tree_folder.item(i, "tags")) >= 2
        }
        for item in self.tree_folder.get_children():
            self.tree_folder.delete(item)

        if not self.raw_folder_data:
            return

        search_query = self.search_var.get().strip().lower()
        filter_status = self.get_status_code()
        filter_recovery = self.filter_recovery_var.get()
        filter_hvstability = self.filter_hvstability_var.get()
        sort_by = self.get_sort_code()
        reverse_order = self.get_order_code() == "desc"

        total_files = 0
        total_passed = 0
        total_failed = 0
        total_unknown = 0
        displayed_modules_count = 0

        filtered_modules = {}

        for sn, records in self.raw_folder_data.items():
            if filter_recovery:
                has_recovery = any(
                    "recovery" in r["tt_code"].lower() or
                    "recovery" in r["tt_name"].lower() or
                    "recovery" in r["test_type"].lower()
                    for r in records
                )
                if not has_recovery:
                    continue

            if filter_hvstability:
                has_hv_stab = any(
                    r.get("is_hv_stability") or
                    "hvstability" in r["tt_code"].lower() or
                    "hvstability" in r["tt_name"].lower() or
                    "stability" in r["test_type"].lower()
                    for r in records
                )
                if not has_hv_stab:
                    continue

            matching_records = []
            if search_query:
                sn_matches = search_query in sn.lower()
                for rec in records:
                    if (sn_matches or
                        search_query in rec["filename"].lower() or
                        search_query in rec["test_type"].lower() or
                        search_query in rec["tt_code"].lower() or
                        search_query in rec["tt_name"].lower()):
                        matching_records.append(rec)
            else:
                matching_records = list(records)

            if not matching_records:
                continue

            mod_passed = sum(1 for r in matching_records if r["passed"] is True or str(r["passed"]).lower() == "true")
            mod_failed = sum(1 for r in matching_records if r["passed"] is False or str(r["passed"]).lower() == "false")
            mod_total = len(matching_records)

            if filter_status == "passed" and (mod_failed > 0 or mod_passed < mod_total):
                continue
            if filter_status == "failed" and mod_failed == 0:
                continue

            filtered_modules[sn] = matching_records

        # Vráti kľúč na zoradenie modulov podľa zvoleného kritéria.
        def get_module_sort_key(sn_key):
            records = filtered_modules[sn_key]
            if sort_by == "date":
                return max((r["date_dt"] for r in records), default=datetime.min)
            elif sort_by == "type":
                return records[0]["test_type"] if records else ""
            elif sort_by == "filename":
                return records[0]["filename"] if records else ""
            else:
                return sn_key

        sorted_sn_list = sorted(filtered_modules.keys(), key=get_module_sort_key, reverse=reverse_order)

        for sn in sorted_sn_list:
            records = filtered_modules[sn]

            if sort_by == "date":
                records = sorted(records, key=lambda x: x["date_dt"], reverse=reverse_order)
            elif sort_by == "type":
                records = sorted(records, key=lambda x: x["test_type"], reverse=reverse_order)
            elif sort_by == "filename":
                records = sorted(records, key=lambda x: x["filename"], reverse=reverse_order)

            mod_passed = sum(1 for r in records if r["passed"] is True or str(r["passed"]).lower() == "true")
            mod_failed = sum(1 for r in records if r["passed"] is False or str(r["passed"]).lower() == "false")
            mod_total = len(records)

            total_files += mod_total
            total_passed += mod_passed
            total_failed += mod_failed
            total_unknown += (mod_total - mod_passed - mod_failed)
            displayed_modules_count += 1

            if mod_failed > 0:
                mod_status = tr("mod_failed", p=mod_passed, t=mod_total)
            elif mod_passed == mod_total and mod_total > 0:
                mod_status = f"✓ ALL PASSED ({mod_passed}/{mod_total})"
            else:
                mod_status = f"? INCOMPLETE ({mod_passed}/{mod_total})"

            all_checked = all(r["full_path"] in self.checked_paths for r in records)
            some_checked = any(r["full_path"] in self.checked_paths for r in records)
            parent_chk = "☑" if all_checked else ("☒" if some_checked else "☐")

            parent_node = self.tree_folder.insert(
                "",
                "end",
                text=tr("module_node", sn=sn),
                values=(parent_chk, tr("n_tests", n=mod_total), "", "", mod_status),
                open=sn in open_sns,
                tags=("module_parent", sn)
            )

            for rec in records:
                p_stat = rec["passed"]
                if p_stat is True or str(p_stat).lower() == "true":
                    status_text = tr("row_pass")
                    tag = "passed"
                elif p_stat is False or str(p_stat).lower() == "false":
                    status_text = tr("row_fail")
                    tag = "failed"
                else:
                    status_text = "? UNKNOWN"
                    tag = "unknown"

                child_chk = "☑" if rec["full_path"] in self.checked_paths else "☐"

                self.tree_folder.insert(
                    parent_node,
                    "end",
                    text="",
                    values=(child_chk, rec["filename"], rec["test_type"], rec["date"], status_text),
                    tags=(tag, rec["full_path"], sn)
                )

        self.apply_theme_colors()

        self.stats_label.config(
            text=tr("stats", m=displayed_modules_count, f=total_files, p=total_passed, fa=total_failed, u=total_unknown),
            bootstyle="info"
        )

    # Prepíše zaškrtávacie políčka (☑ / ☒ / ☐) priamo v existujúcich riadkoch podľa checked_paths.
    # Strom sa neprestavuje, takže rozbalené moduly zostanú rozbalené.
    def _sync_checkboxes(self):
        for parent_id in self.tree_folder.get_children():
            states = []
            for cid in self.tree_folder.get_children(parent_id):
                ctags = self.tree_folder.item(cid, "tags")
                checked = len(ctags) >= 2 and ctags[1] in self.checked_paths
                states.append(checked)
                self.tree_folder.set(cid, "chk", "☑" if checked else "☐")
            if states and all(states):
                self.tree_folder.set(parent_id, "chk", "☑")
            elif any(states):
                self.tree_folder.set(parent_id, "chk", "☒")
            else:
                self.tree_folder.set(parent_id, "chk", "☐")

    # Po kliknutí na stĺpec výberu zaškrtne/odškrtne súbor alebo celý modul.
    def on_tree_click(self, event):
        col = self.tree_folder.identify_column(event.x)
        item_id = self.tree_folder.identify_row(event.y)

        if col == "#1" and item_id:
            tags = self.tree_folder.item(item_id, "tags")

            if "module_parent" in tags:
                children = self.tree_folder.get_children(item_id)
                child_paths = []
                for cid in children:
                    ctags = self.tree_folder.item(cid, "tags")
                    if len(ctags) >= 2:
                        child_paths.append(ctags[1])

                if all(cp in self.checked_paths for cp in child_paths):
                    for cp in child_paths:
                        self.checked_paths.discard(cp)
                else:
                    for cp in child_paths:
                        self.checked_paths.add(cp)

            elif len(tags) >= 2:
                file_path = tags[1]
                if file_path in self.checked_paths:
                    self.checked_paths.remove(file_path)
                else:
                    self.checked_paths.add(file_path)

            self._sync_checkboxes()

    # Označí všetky aktuálne zobrazené testy.
    def select_all_visible_items(self):
        for parent_id in self.tree_folder.get_children():
            children = self.tree_folder.get_children(parent_id)
            for cid in children:
                ctags = self.tree_folder.item(cid, "tags")
                if len(ctags) >= 2:
                    self.checked_paths.add(ctags[1])
        self._sync_checkboxes()

    # Zruší označenie všetkých testov.
    def deselect_all_items(self):
        self.checked_paths.clear()
        self._sync_checkboxes()

    # Označí všetky zobrazené testy, alebo ak už sú všetky označené, označenie zruší.
    def toggle_all_checkboxes(self):
        all_visible = []
        for parent_id in self.tree_folder.get_children():
            children = self.tree_folder.get_children(parent_id)
            for cid in children:
                ctags = self.tree_folder.item(cid, "tags")
                if len(ctags) >= 2:
                    all_visible.append(ctags[1])

        if all(p in self.checked_paths for p in all_visible if all_visible):
            self.deselect_all_items()
        else:
            self.select_all_visible_items()

    # Zobrazí kontextové menu pri pravom kliknutí na riadok.
    def show_context_menu(self, event):
        item_id = self.tree_folder.identify_row(event.y)
        if item_id:
            self.tree_folder.selection_set(item_id)
            self.context_menu.post(event.x_root, event.y_root)

    # Vráti SN, názov súboru a cestu k súboru z vybraného riadku tabuľky.
    def get_selected_sn_and_file_info(self):
        selected_items = self.tree_folder.selection()
        if not selected_items:
            return None, None, None

        item_id = selected_items[0]
        tags = self.tree_folder.item(item_id, "tags")
        values = self.tree_folder.item(item_id, "values")

        sn = None
        filename = None
        filepath = None

        if "module_parent" in tags:
            if len(tags) >= 2:
                sn = tags[1]
        else:
            if len(tags) >= 3:
                sn = tags[2]
            if len(values) >= 2:
                filename = values[1]
            if len(tags) >= 2:
                filepath = tags[1]

        return sn, filename, filepath

    # Skopíruje SN vybraného riadku do schránky.
    def copy_selected_sn(self):
        sn, _, _ = self.get_selected_sn_and_file_info()
        if sn:
            self.clipboard_clear()
            self.clipboard_append(sn)
            messagebox.showinfo(tr("copy_title"), tr("copied_sn", v=sn))

    # Skopíruje názov súboru vybraného riadku do schránky.
    def copy_selected_filename(self):
        _, filename, _ = self.get_selected_sn_and_file_info()
        if filename:
            self.clipboard_clear()
            self.clipboard_append(filename)
            messagebox.showinfo(tr("copy_title"), tr("copied_name", v=filename))

    # Skopíruje celú cestu k súboru vybraného riadku do schránky.
    def copy_selected_filepath(self):
        _, _, filepath = self.get_selected_sn_and_file_info()
        if filepath:
            self.clipboard_clear()
            self.clipboard_append(filepath)
            messagebox.showinfo(tr("copy_title"), tr("copied_path", v=filepath))

    # Vráti cesty k označeným súborom (alebo k súborom vybraných riadkov/modulov).
    def get_selected_folder_file_paths(self):
        if self.checked_paths:
            return list(self.checked_paths)

        selected_items = self.tree_folder.selection()
        file_paths = []

        for item_id in selected_items:
            tags = self.tree_folder.item(item_id, "tags")
            if "module_parent" in tags:
                children = self.tree_folder.get_children(item_id)
                for child_id in children:
                    child_tags = self.tree_folder.item(child_id, "tags")
                    if len(child_tags) >= 2 and os.path.exists(child_tags[1]):
                        if child_tags[1] not in file_paths:
                            file_paths.append(child_tags[1])
            elif len(tags) >= 2 and os.path.exists(tags[1]):
                if tags[1] not in file_paths:
                    file_paths.append(tags[1])

        return file_paths

    # Načíta označené JSON súbory a roztriedi ich na I-V krivky, recovery záznamy a HV stability záznamy.
    def _collect_plot_records(self, file_paths):
        iv_curves, recovery_notes, hv_records = [], [], []

        for path in file_paths:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                filename = os.path.basename(path)
                date_str, date_dt = parse_date(data.get("date") or data.get("cts") or "N/A")
                base = {
                    "sn": extract_serial_number(data, filename),
                    "date": date_str,
                    "date_dt": date_dt,
                    "passed": data.get("passed"),
                    "filename": filename,
                }

                # HV stability záznam
                if is_hv_stability_record(data, filename):
                    hv = extract_hv_stability_data(data)
                    if hv:
                        hv_records.append({**base, "hv": hv})
                        continue

                # I-V krivka (napätie + prúd)
                results = data.get("results", [])
                voltage_vals, current_vals, vbd_val, _, _ = extract_iv_data_from_results(results)
                if voltage_vals is not None and current_vals is not None:
                    iv_curves.append({**base, "voltage": voltage_vals, "current": current_vals, "vbd": vbd_val})
                    continue

                # Recovery záznam (bez I-V dát, obsahuje METHOD / DURATION)
                method_val = duration_val = None
                if isinstance(results, list):
                    for item in results:
                        if isinstance(item, dict):
                            code_val = str(item.get("code", "")).upper()
                            if code_val == "METHOD":
                                method_val = item.get("value")
                            elif code_val == "DURATION":
                                duration_val = item.get("value")

                if (method_val is not None or "recovery" in filename.lower()
                        or "recovery" in str(data.get("testType", "")).lower()):
                    recovery_notes.append({
                        **base,
                        "method": method_val or "N/A",
                        "duration": duration_val,
                    })
            except Exception:
                continue

        return iv_curves, recovery_notes, hv_records

    # Spojí recovery a HV stability záznamy do jedného zoznamu "udalostí" s rovnakou logikou:
    # každá udalosť má popis v legende I-V grafu a (ak je medzi dvoma I-V krivkami) šípku posunu VBD.
    def _build_events(self, recovery_notes, hv_records):
        events = []

        for rn in recovery_notes:
            dur = rn["duration"]
            dur_str = tr("plot_duration", v=dur) if dur is not None else ""
            events.append({
                "tag": "Recovery",
                "date": rn["date"],
                "date_dt": rn["date_dt"],
                "label": tr("plot_method_line", m=rn["method"], dur=dur_str, d=rn["date"]),
                "label_zero": tr("plot_method_line2", m=rn["method"], dur=dur, d=rn["date"]),
            })

        for rec in hv_records:
            vset = rec["hv"].get("set_voltage")
            dur = rec["hv"].get("test_time")
            vset = "N/A" if vset is None else vset
            dur = "N/A" if dur is None else dur
            events.append({
                "tag": "HV stability",
                "date": rec["date"],
                "date_dt": rec["date_dt"],
                "label": tr("plot_hv_line", v=vset, dur=dur, d=rec["date"]),
                "label_zero": tr("plot_hv_line2", v=vset, dur=dur, d=rec["date"]),
            })

        return events

    # Ku každej udalosti nájde najbližšiu I-V krivku pred ňou a po nej a spočíta posun VBD.
    # Vráti zoznam dvojíc pre šípky; pri nulovom posune nekreslí šípku, ale zmení popis udalosti na "Posun: 0V".
    def _match_event_shifts(self, events, iv_curves):
        vbd_points = [c for c in iv_curves if c["vbd"] is not None]
        pairs = {}

        for ev in sorted(events, key=lambda e: e["date_dt"]):
            before = [c for c in vbd_points if c["date_dt"] < ev["date_dt"]]
            after = [c for c in vbd_points if c["date_dt"] > ev["date_dt"]]
            if not before or not after:
                continue

            start = max(before, key=lambda c: c["date_dt"])
            end = min(after, key=lambda c: c["date_dt"])
            diff = end["vbd"] - start["vbd"]

            if diff == 0:
                ev["label"] = ev["label_zero"]
                continue

            key = (start["filename"], end["filename"])
            entry = pairs.setdefault(key, {"start": start, "end": end, "diff": diff, "tags": []})
            entry["tags"].append(f"{ev['tag']}: {ev['date']}")

        return list(pairs.values())

    # Zloží popis záznamu do legendy podľa zapnutých možností (SN / Dátum / Stav / VBD).
    def _build_label(self, rec, show_sn, with_vbd=False):
        parts = []
        if show_sn and rec["sn"] != "N/A":
            parts.append(f"SN: {rec['sn']}")
        if self.plot_show_date_var.get() and rec["date"] != "N/A":
            parts.append(tr("plot_date", v=rec["date"]))
        if self.plot_show_status_var.get() and rec["passed"] is not None:
            ok = rec["passed"] is True or str(rec["passed"]).lower() == "true"
            parts.append(tr("plot_status", v="PASSED" if ok else "FAILED"))
        if with_vbd and self.plot_show_vbd_var.get() and rec["vbd"] is not None:
            parts.append(f"VBD: {rec['vbd']} V")
        return " | ".join(parts)

    # Vykreslí I-V krivky (so zvislou čiarou VBD), udalosti (Recovery / HV stability) v legende
    # a šípky posunu VBD medzi meraniami pred a po udalosti.
    def _draw_iv_panel(self, ax, iv_curves, events, show_sn, title, grid_alpha):
        from matplotlib.lines import Line2D

        dark = self.is_dark_mode
        connect_pts = self.plot_connect_iv_var.get()
        markers = ['o', 's', 'D', '^', 'v', '<', '>', 'p', '*', 'h', 'H', '+', 'x', '|', '_']
        event_color = "darkorange" if dark else "#d95f02"
        arrow_color = "orange" if dark else "#d95f02"

        iv_curves.sort(key=lambda c: c["date_dt"], reverse=True)

        # krivky: (čas, handle, popis, farba textu v legende)
        legend_items = []
        for idx, curve in enumerate(iv_curves):
            line, = ax.plot(
                curve["voltage"], curve["current"],
                marker=markers[idx % len(markers)], markersize=6,
                linestyle='-' if connect_pts else 'None', linewidth=1.5
            )
            if curve["vbd"] is not None:
                ax.axvline(x=curve["vbd"], color=line.get_color(), linestyle='--', alpha=0.6, linewidth=1.2)

            ok = curve["passed"] is True or str(curve["passed"]).lower() == "true"
            if ok:
                color = "#2ee59d" if dark else "#137333"
            else:
                color = "#ff4d4d" if dark else "#c5221f"
            label = self._build_label(curve, show_sn, with_vbd=True) or curve["filename"]
            legend_items.append((curve["date_dt"], line, label, color))

        # udalosti sa musia spracovať pred legendou (pri nulovom posune menia svoj popis)
        shifts = self._match_event_shifts(events, iv_curves)
        for ev in events:
            handle = Line2D([0], [0], color=event_color, marker='o', markersize=3)
            legend_items.append((ev["date_dt"], handle, ev["label"], event_color))

        legend_items.sort(key=lambda x: x[0], reverse=True)

        ax.set_title(title, fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel("Voltage [V]", fontsize=10)
        ax.set_ylabel("Current [nA]", fontsize=10)
        ax.grid(True, linestyle='--', alpha=grid_alpha)

        if legend_items:
            leg = ax.legend([i[1] for i in legend_items], [i[2] for i in legend_items],
                            loc='upper left', bbox_to_anchor=(0.03, 0.97), fontsize=8)
            for text, item in zip(leg.get_texts(), legend_items):
                text.set_color(item[3])

        # šípky posunu VBD
        y_min, y_max = ax.get_ylim()
        for i, shift in enumerate(shifts):
            vbd_start, vbd_end = shift["start"]["vbd"], shift["end"]["vbd"]

            if len(shifts) == 1:
                y_arrow = y_min + (y_max - y_min) * 0.75
            else:
                y_arrow = y_min + (y_max - y_min) * (0.68 + 0.22 * i / (len(shifts) - 1))

            ax.annotate(
                '', xy=(vbd_end, y_arrow), xytext=(vbd_start, y_arrow),
                arrowprops=dict(arrowstyle="->" if vbd_end > vbd_start else "<-",
                                color=arrow_color, lw=2, mutation_scale=15)
            )
            ax.text(
                (vbd_start + vbd_end) / 2,
                y_arrow + (y_max - y_min) * 0.025,
                tr("plot_vbd_shift", s=f" ({', '.join(shift['tags'])})", d=f"{shift['diff']:+.1f} V"),
                horizontalalignment='center', fontsize=8.5, fontweight='bold', color=arrow_color
            )

    # Vykreslí označené testy z priečinka: I-V krivky, udalosti (Recovery aj HV stability) a HV stability graf.
    # Prepínač 'Jedno okno' určuje, či sa I-V a HV stability graf zobrazia v jednom okne
    # (plt.subplot_mosaic) alebo ako dva samostatné grafy.
    def plot_selected_folder_results(self):
        file_paths = self.get_selected_folder_file_paths()
        if not file_paths:
            messagebox.showwarning(tr("warn_title"), tr("msg_select_files"))
            return

        try:
            import matplotlib.pyplot as plt
        except ImportError:
            messagebox.showerror(tr("err_library"), tr("msg_matplotlib"))
            return

        iv_curves, recovery_notes, hv_records = self._collect_plot_records(file_paths)
        if not (iv_curves or recovery_notes or hv_records):
            messagebox.showerror(tr("err_data"), tr("msg_no_valid_folder"))
            return

        has_iv = bool(iv_curves or recovery_notes)

        if hv_records and not (self.plot_hv_current_var.get() or self.plot_hv_rms_var.get()):
            messagebox.showwarning(tr("warn_title"), tr("msg_hv_pick_curve"))
            if not has_iv:
                return

        # HV stability záznamy, ktoré obsahujú zvolenú veličinu (CURRENT / CURRENT_RMS)
        hv_plot_records = [r for r in hv_records if self._hv_has_data(r["hv"])]
        show_hv = bool(hv_plot_records)

        if not has_iv and not show_hv:
            messagebox.showwarning(tr("err_data"), tr("msg_no_quantity_folder"))
            return

        plt.close("all")
        grid_alpha = self._apply_plot_style()

        sns = {r["sn"] for r in iv_curves + recovery_notes + hv_records if r["sn"] and r["sn"] != "N/A"}
        single_sn = len(sns) == 1
        show_sn = self.plot_show_module_var.get() and not single_sn
        title = tr("plot_title_sn", sn=next(iter(sns))) if single_sn else tr("plot_title_cmp")
        base_name = "_".join(sorted(sns)) if sns else "graph"

        # rozloženie: jedno okno (mosaic) alebo samostatné okná
        figs = []
        ax_iv = ax_hv = None
        if has_iv and show_hv and self.plot_same_window_var.get():
            fig, axes = plt.subplot_mosaic([["iv", "hv"]], figsize=(17, 6.5))
            figs.append(fig)
            ax_iv, ax_hv = axes["iv"], axes["hv"]
        else:
            if has_iv:
                fig, ax_iv = plt.subplots(figsize=(10, 6.5))
                figs.append(fig)
            if show_hv:
                fig, ax_hv = plt.subplots(figsize=(10, 6.5))
                figs.append(fig)

        if ax_iv is not None:
            events = self._build_events(recovery_notes, hv_records)
            self._draw_iv_panel(ax_iv, iv_curves, events, show_sn, title, grid_alpha)

        if ax_hv is not None:
            hv_plot_records.sort(key=lambda r: r["date_dt"], reverse=True)
            items = [(self._build_label(r, show_sn) or r["filename"], r["hv"]) for r in hv_plot_records]
            self._draw_hv_stability(ax_hv, items, grid_alpha)

        for fig in figs:
            fig.tight_layout()
            self.configure_figure_save_action(fig, base_name=base_name)
        plt.show()

    # Po dvojkliku na súbor ho načíta do záložky Json inspector.
    def on_tree_row_double_click(self, event):
        selected_item = self.tree_folder.selection()
        if not selected_item:
            return

        item_tags = self.tree_folder.item(selected_item[0], "tags")
        if len(item_tags) >= 2:
            full_path = item_tags[1]
            if os.path.exists(full_path):
                self.file_path_var.set(full_path)
                self.load_json_file()
                self.notebook.select(self.tab_file)


if __name__ == "__main__":
    app = GazdaAppGUI()
    app.mainloop()