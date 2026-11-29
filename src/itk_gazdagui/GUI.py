import inspect
import json
import os
import sys
import importlib.util
import argparse
import threading
import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
import itkdb
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

import tkinter.font as tkfont

UI_FONT_FAMILY = "TkDefaultFont"


def _fonts_supporting_slovak():
    """Vráti množinu rodín fontov, ktoré podľa fontconfigu podporujú slovenčinu."""
    import subprocess
    try:
        out = subprocess.run(["fc-list", ":lang=sk", "family"], capture_output=True,
                             text=True, timeout=5).stdout
    except Exception:
        return set()
    fams = set()
    for line in out.splitlines():
        for part in line.split(","):
            part = part.strip()
            if part:
                fams.add(part)
    return fams


def apply_unicode_font(root, size=10):
    """Nastaví font s plnou podporou diakritiky (č, ť, ž, ľ, š...) pre všetky widgety."""
    global UI_FONT_FAMILY
    available = set(tkfont.families(root))
    sk_fonts = _fonts_supporting_slovak() & available

    preferred = ("DejaVu Sans", "Noto Sans", "Liberation Sans", "Ubuntu", "Cantarell",
                 "Open Sans", "Roboto", "Segoe UI", "Arial", "Helvetica")
    family = next((f for f in preferred if f in sk_fonts), None)
    if family is None:  # ľubovoľný bezpätkový font so slovenčinou, nie monospace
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

    #print(f"[font] Tk {root.tk.call('info', 'patchlevel')}, vybraty font: {family!r}, "
    #      f"fontov: {len(available)}, so slovencinou: {len(sk_fonts)}")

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
os.makedirs(DEFAULT_DATA_FOLDER, exist_ok=True)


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


def clean_date_str(date_str):
    """Vráti naformátovaný dátumový reťazec dd/mm/yyyy."""
    display_str, _ = parse_date(date_str)
    return display_str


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


def extract_hv_stability_data(data):
    """
    Spracuje dáta pre HV stability test a vráti slovník:
    {
        "time_vals": list[float],
        "current_vals": list[float] | None,
        "current_rms_vals": list[float] | None,
        "current_mean_vals": list[float] | None,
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
    current_mean_vals = None
    ylabel = "Current"

    def _to_float_list(raw):
        if not isinstance(raw, list):
            return None
        out = []
        for x in raw:
            if x is not None:
                try:
                    out.append(float(x))
                except (TypeError, ValueError):
                    pass
        return out if out else None

    if isinstance(results, dict):
        for k, v in results.items():
            ku = str(k).upper()
            if ku in ("CURRENT_RMS", "I_RMS", "RMS_CURRENT"):
                current_rms_vals = _to_float_list(v)
            elif ku in ("CURRENT_MEAN", "I_MEAN", "MEAN_CURRENT"):
                current_mean_vals = _to_float_list(v)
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
            elif code in ("CURRENT_MEAN", "I_MEAN", "MEAN_CURRENT"):
                current_mean_vals = _to_float_list(val)
            elif code in ("CURRENT", "I", "PS_CURRENT", "HV_CURRENT"):
                current_vals = _to_float_list(val)
                if name:
                    ylabel = name

    if current_vals is None and current_rms_vals is None:
        return None

    n_pts = max(
        len(current_vals) if current_vals else 0,
        len(current_rms_vals) if current_rms_vals else 0,
        len(current_mean_vals) if current_mean_vals else 0,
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
        "current_mean_vals": current_mean_vals,
        "xlabel": "Time [s]",
        "ylabel": ylabel,
        "set_voltage": props_map.get("SET_VOLTAGE"),
        "test_time": props_map.get("TEST_TIME"),
        "interval": interval_val,
        "ps_ilimit": ilimit_val,
    }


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

        # 1. Získanie napätia (vždy absolútna hodnota)
        if code in ("VOLTAGE", "V") and isinstance(val, list):
            voltage_vals = []
            for x in val:
                try:
                    voltage_vals.append(abs(float(x)))
                except (TypeError, ValueError):
                    pass
            if name:
                xlabel = name

        # 2. Získanie prúdu
        elif code in ("CURRENT", "I") and isinstance(val, list):
            current_vals = val
            if name:
                ylabel = name
        elif code in ("PS_CURRENT", "PS_I") and isinstance(val, list) and current_vals is None:
            if "[UA]" in name.upper() or "uA" in name:
                current_vals = [x * 1000.0 for x in val]
                ylabel = "Current [nA] (z PS_CURRENT)"
            else:
                current_vals = val
                ylabel = name or "PS Current"

        # 3. VBD Breakdown voltage
        elif code == "VBD":
            if isinstance(val, (int, float)) and abs(val) < 1e6:
                vbd_val = val
            else:
                vbd_val = None

    return voltage_vals, current_vals, vbd_val, xlabel, ylabel


class FindDialog(tk.Toplevel):
    """Okno pre vyhľadávanie v JSON texte (Ctrl+F)."""
    def __init__(self, parent, text_widget):
        super().__init__(parent)
        self.parent = parent
        self.text_widget = text_widget
        self.title("Vyhľadávanie v JSON (Ctrl+F)")
        self.geometry("420x150")
        self.resizable(False, False)
        self.transient(parent)

        self.matches = []
        self.current_index = -1

        frame = ttk.Frame(self, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Hľadať text:").grid(row=0, column=0, sticky="w", pady=5)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.on_search_change)

        self.entry = ttk.Entry(frame, textvariable=self.search_var, width=28)
        self.entry.grid(row=0, column=1, columnspan=2, sticky="ew", pady=5, padx=5)
        self.entry.focus_set()

        self.lbl_status = ttk.Label(frame, text="", font=(UI_FONT_FAMILY, 9, "italic"))
        self.lbl_status.grid(row=1, column=0, columnspan=3, sticky="w", pady=2)

        btn_prev = ttk.Button(frame, text="◀ Predchádzajúci", command=self.find_prev, bootstyle="outline-secondary")
        btn_prev.grid(row=2, column=0, pady=10, padx=2)

        btn_next = ttk.Button(frame, text="Ďalší ▶", command=self.find_next, bootstyle="primary")
        btn_next.grid(row=2, column=1, pady=10, padx=2)

        btn_close = ttk.Button(frame, text="Zatvoriť", command=self.close, bootstyle="outline-danger")
        btn_close.grid(row=2, column=2, pady=10, padx=2)

        self.entry.bind("<Return>", lambda e: self.find_next())
        self.entry.bind("<Shift-Return>", lambda e: self.find_prev())
        self.bind("<Escape>", lambda e: self.close())

        self.text_widget.tag_configure("find_match", background="#ffe082", foreground="#000000")
        self.text_widget.tag_configure("find_current", background="#ff9800", foreground="#ffffff")

        self.protocol("WM_DELETE_WINDOW", self.close)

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
            self.lbl_status.config(text="Nenájdené žiadne zhody.")

    def highlight_current(self):
        self.text_widget.tag_remove("find_current", "1.0", tk.END)
        if 0 <= self.current_index < len(self.matches):
            pos, end_pos = self.matches[self.current_index]
            self.text_widget.tag_add("find_current", pos, end_pos)
            self.text_widget.see(pos)
            self.lbl_status.config(text=f"Nájdené: {self.current_index + 1} / {len(self.matches)}")

    def find_next(self):
        if not self.matches:
            return
        self.current_index = (self.current_index + 1) % len(self.matches)
        self.highlight_current()

    def find_prev(self):
        if not self.matches:
            return
        self.current_index = (self.current_index - 1) % len(self.matches)
        self.highlight_current()

    def clear_highlights(self):
        self.text_widget.tag_remove("find_match", "1.0", tk.END)
        self.text_widget.tag_remove("find_current", "1.0", tk.END)

    def close(self):
        self.clear_highlights()
        self.destroy()


class GazdaAppGUI(ttk.Window):
    def __init__(self):
        super().__init__(themename="darkly")
        apply_unicode_font(self)

        self.base_title = "Gazda GUI - File Viewer & Tools"
        self.title(self.base_title)
        self.geometry("1150x780")
        self.minsize(950, 600)

        self.is_dark_mode = True
        self.current_json_data = None
        self.client_instance = None
        self.bad_connection = False
        self.w_data = []
        self.raw_folder_data = {}
        self.checked_paths = set()

        self.filter_recovery_var = tk.BooleanVar(value=False)
        self.filter_hvstability_var = tk.BooleanVar(value=False)

        self.plot_show_module_var = tk.BooleanVar(value=True)
        self.plot_show_date_var = tk.BooleanVar(value=True)
        self.plot_show_status_var = tk.BooleanVar(value=True)
        self.plot_show_vbd_var = tk.BooleanVar(value=True)

        # Prepínače pre graf HV stability (CURRENT / CURRENT_RMS) a spojenie bodov
        self.plot_hv_current_var = tk.BooleanVar(value=True)
        self.plot_hv_rms_var = tk.BooleanVar(value=True)
        self.plot_connect_points_var = tk.BooleanVar(value=True)

        self.loaded_functions = {}

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_file = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_file, text=" Json inspector ")
        self.setup_file_tab()

        self.tab_folder = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_folder, text=" Hromadná kontrola ")
        self.setup_folder_tab()

        self.tab_functions = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_functions, text=" Funkcie ")
        self.setup_functions_tab()

        self.tab_class = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_class, text=" Class Inspector ")
        self.setup_class_tab()

        self.tab_about = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_about, text=" About ")
        self.setup_about_tab()

        self.apply_theme_colors()
        self.setup_context_menu()

        self.bind_all("<Control-f>", self.open_find_dialog)
        self.bind_all("<Control-F>", self.open_find_dialog)

        self.file_path_var.set(DEFAULT_JSON_FILE)
        if os.path.exists(DEFAULT_JSON_FILE):
            self.load_json_file()

        if os.path.exists(self.folder_path_var.get()):
            self.scan_folder_json_files()

    def open_find_dialog(self, event=None):
        if hasattr(self, 'find_dialog') and self.find_dialog and self.find_dialog.winfo_exists():
            self.find_dialog.lift()
            self.find_dialog.entry.focus_set()
        else:
            self.find_dialog = FindDialog(self, self.file_text)

    def toggle_theme(self):
        self.is_dark_mode = not self.is_dark_mode

        if self.is_dark_mode:
            self.style.theme_use("darkly")
            self.btn_theme.config(text="Tmavý režim", bootstyle="outline-light")
        else:
            self.style.theme_use("flatly")
            self.btn_theme.config(text="Svetlý režim", bootstyle="outline-dark")

        self.apply_theme_colors()

    def apply_theme_colors(self):
        apply_unicode_font(self)
        self.style.configure("Treeview", rowheight=28)

        if self.is_dark_mode:
            parent_fg = "#61afef"
            pass_bg = "#113a26"
            pass_fg = "#2ee59d"
            fail_bg = "#3d1414"
            fail_fg = "#ff4d4d"
            unknown_fg = "#aaa"
        else:
            parent_fg = "#0d6efd"
            pass_bg = "#d1e7dd"
            pass_fg = "#0f5132"
            fail_bg = "#f8d7da"
            fail_fg = "#842029"
            unknown_fg = "#6c757d"

        text_widgets = [
            getattr(self, 'file_text', None),
            getattr(self, 'class_info_text', None),
            getattr(self, 'about_text', None),
            getattr(self, 'fn_desc_text', None)
        ]
        for widget in text_widgets:
            if widget is not None:
                widget.config(
                    bg="#1e1e1e" if self.is_dark_mode else "#ffffff",
                    fg="#ffffff" if self.is_dark_mode else "#000000",
                    insertbackground="#ffffff" if self.is_dark_mode else "#000000",
                    selectbackground="#005fb8" if self.is_dark_mode else "#0078d7",
                    relief="flat",
                    highlightthickness=1,
                    highlightbackground="#333333" if self.is_dark_mode else "#cccccc"
                )

        if hasattr(self, 'tree_folder'):
            self.tree_folder.tag_configure("module_parent", foreground=parent_fg, font=(UI_FONT_FAMILY, 10, "bold"))
            self.tree_folder.tag_configure("passed", background=pass_bg, foreground=pass_fg, font=(UI_FONT_FAMILY, 9, "bold"))
            self.tree_folder.tag_configure("failed", background=fail_bg, foreground=fail_fg, font=(UI_FONT_FAMILY, 9, "bold"))
            self.tree_folder.tag_configure("unknown", foreground=unknown_fg)

    def setup_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Kopírovať sériové číslo (SN)", command=self.copy_selected_sn)
        self.context_menu.add_command(label="Kopírovať názov súboru", command=self.copy_selected_filename)
        self.context_menu.add_command(label="Kopírovať celú cestu k súboru", command=self.copy_selected_filepath)

    def setup_file_tab(self):
        input_frame = ttk.LabelFrame(self.tab_file, text=" Načítanie súboru ", padding=10)
        input_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(input_frame, text="Súbor / Cesta:").grid(row=0, column=0, sticky="w", padx=5, pady=5)

        self.file_path_var = tk.StringVar()
        self.file_entry = ttk.Entry(input_frame, textvariable=self.file_path_var, width=30)
        self.file_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)

        browse_btn = ttk.Button(input_frame, text="Prehliadať...", command=self.browse_file)
        browse_btn.grid(row=0, column=2, padx=5, pady=5)

        load_btn = ttk.Button(input_frame, text="Načítať", command=self.load_json_file)
        load_btn.grid(row=0, column=3, padx=5, pady=5)

        self.btn_theme = ttk.Button(
            input_frame,
            text="Tmavý režim",
            command=self.toggle_theme,
            bootstyle="outline-light"
        )
        self.btn_theme.grid(row=0, column=4, padx=5, pady=5)

        input_frame.columnconfigure(1, weight=1)

        self.select_frame = ttk.LabelFrame(self.tab_file, text=" Výber sekcie / triedy z JSON súboru ", padding=10)
        self.select_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(self.select_frame, text="Vyber triedu (Class):", anchor="w").pack(side="left", padx=(0, 5))

        self.selected_section_var = tk.StringVar()
        self.json_section_combo = ttk.Combobox(
            self.select_frame,
            textvariable=self.selected_section_var,
            state="readonly",
            width=25
        )
        self.json_section_combo.pack(side="left", padx=5)
        self.json_section_combo.bind("<<ComboboxSelected>>", self.display_json_section)

        reload_json_btn = ttk.Button(self.select_frame, text="Obnoviť", command=self.display_json_section)
        reload_json_btn.pack(side="left", padx=5)

        btn_find = ttk.Button(self.select_frame, text="Hľadať (Ctrl+F)", command=self.open_find_dialog, bootstyle="outline-info")
        btn_find.pack(side="left", padx=5)

        self.btn_plot_results = ttk.Button(self.select_frame, text="Vytvoriť graf", command=self.create_graph_from_results)
        self.btn_plot_results.pack(side="left", padx=5)

        ttk.Checkbutton(
            self.select_frame,
            text="CURRENT",
            variable=self.plot_hv_current_var,
            bootstyle="square-toggle"
        ).pack(side="left", padx=(8, 4))

        ttk.Checkbutton(
            self.select_frame,
            text="CURRENT_RMS",
            variable=self.plot_hv_rms_var,
            bootstyle="square-toggle"
        ).pack(side="left", padx=4)

        ttk.Checkbutton(
            self.select_frame,
            text="Spojiť body",
            variable=self.plot_connect_points_var,
            bootstyle="square-toggle"
        ).pack(side="left", padx=4)

        self.status_label = ttk.Label(
            self.select_frame,
            text="",
            font=(UI_FONT_FAMILY, 10, "bold"),
            padding=(12, 6)
        )
        self.status_label.pack(side="right", padx=10)

        display_frame = ttk.LabelFrame(self.tab_file, text=" Detail súboru (Stlačte Ctrl+F pre vyhľadávanie v texte) ", padding=10)
        display_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.file_text = tk.Text(display_frame, wrap="word")
        self.file_text.pack(side="left", fill="both", expand=True)

        v_scroll = ttk.Scrollbar(display_frame, orient="vertical", command=self.file_text.yview)
        v_scroll.pack(side="right", fill="y")

        self.file_text.config(yscrollcommand=v_scroll.set)

    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="Vyberte JSON súbor",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            self.file_path_var.set(filename)
            self.load_json_file()

    def update_test_status(self):
        if not self.current_json_data or not isinstance(self.current_json_data, dict):
            self.status_label.config(text="", bootstyle="secondary")
            return

        passed = self.current_json_data.get("passed")

        if passed is True or str(passed).lower() == "true":
            self.status_label.config(
                text="✓ TEST PREŠIEL (PASSED)",
                bootstyle="success-inverse"
            )
        elif passed is False or str(passed).lower() == "false":
            self.status_label.config(
                text="✗ TEST NEPREŠIEL (FAILED)",
                bootstyle="danger-inverse"
            )
        else:
            self.status_label.config(
                text="? STAV NEZNÁMY / NETESTOVANÉ",
                bootstyle="secondary-inverse"
            )

    def load_json_file(self):
        filepath = self.file_path_var.get().strip()

        if not filepath:
            messagebox.showwarning("Upozornenie", "Zadajte názov alebo cestu k súboru.")
            return

        if not os.path.exists(filepath):
            messagebox.showerror("Chyba", f"Súbor '{filepath}' neexistuje!")
            return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                self.current_json_data = json.load(f)

            options = ["-- Súhrn --", "-- Celý JSON --", "Overall"]

            if isinstance(self.current_json_data, dict):
                other_keys = [k for k in self.current_json_data.keys() if k not in OVERALL_KEYS]
                options.extend(other_keys)

            self.json_section_combo['values'] = options
            self.json_section_combo.current(0)

            self.update_test_status()
            self.display_json_section()

        except Exception as e:
            messagebox.showerror("Chyba spracovania", f"Nepodarilo sa načítať JSON súbor:\n{e}")

    def display_json_section(self, event=None):
        if self.current_json_data is None:
            return

        selected = self.selected_section_var.get()
        self.file_text.delete("1.0", tk.END)

        if selected == "-- Súhrn --" or not selected:
            data = self.current_json_data
            fname = os.path.basename(self.file_path_var.get())
            summary = []
            summary.append("=== ŠTRUKTÚROVANÝ PREHĽAD SÚBORU ===")
            summary.append(f"ID Testu: {data.get('id', 'N/A')}")

            raw_date = data.get('date') or data.get('cts') or 'N/A'
            summary.append(f"Dátum / Čas: {clean_date_str(raw_date)}")

            passed_val = data.get('passed')
            if passed_val is True or str(passed_val).lower() == "true":
                p_str = "PASSED (Prešiel)"
            elif passed_val is False or str(passed_val).lower() == "false":
                p_str = "FAILED (Neprešiel)"
            else:
                p_str = "N/A (Neuvedené)"
            summary.append(f"Výsledok testu: {p_str}")

            test_type = data.get('testType', {})
            if isinstance(test_type, dict):
                summary.append(f"Typ Testu: {test_type.get('code', 'N/A')} - {test_type.get('name', 'N/A')}")
            elif isinstance(test_type, str) and test_type:
                summary.append(f"Typ Testu: {test_type}")
            else:
                found_tt = "N/A"
                for known in ["HVSTABILITY", "MODULE_IV_AMAC", "ATLAS18_RECOVERY", "MODULE_IV_PS_V1", "MODULE_IV_PS_BONDED"]:
                    if known in fname:
                        found_tt = known
                        break
                summary.append(f"Typ Testu: {found_tt}")

            sn = extract_serial_number(data, fname)
            summary.append(f"Sériové číslo (SN): {sn}")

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
                    summary.append(f"Recovery Metóda: {method_val}")
                if duration_val is not None:
                    summary.append(f"Trvanie testu (Duration): {duration_val}")

            summary.append("\n--- Dostupné sekcie / triedy v súbore ---")
            for option in self.json_section_combo['values']:
                if not option.startswith("--"):
                    summary.append(f"• {option}")

            self.file_text.insert(tk.END, "\n".join(summary))

        elif selected == "Overall":
            overall_data = {
                k: self.current_json_data[k]
                for k in OVERALL_KEYS
                if k in self.current_json_data
            }
            self.file_text.insert(tk.END, "=== VŠEOBECNÉ INFORMÁCIE (Overall) ===\n\n")
            formatted_overall = json.dumps(overall_data, indent=4, ensure_ascii=False)
            self.file_text.insert(tk.END, formatted_overall)

        elif selected == "-- Celý JSON --":
            formatted_json = json.dumps(self.current_json_data, indent=4, ensure_ascii=False)
            self.file_text.insert(tk.END, formatted_json)

        else:
            section_data = self.current_json_data.get(selected)
            self.file_text.insert(tk.END, f"=== TRIEDA / SEKCIA: {selected} ===\n\n")
            formatted_section = json.dumps(section_data, indent=4, ensure_ascii=False)
            self.file_text.insert(tk.END, formatted_section)

    def create_graph_from_results(self):
        if not self.current_json_data:
            messagebox.showwarning("Upozornenie", "Najprv načítajte JSON súbor.")
            return

        results = self.current_json_data.get("results")
        if not results:
            messagebox.showwarning("Upozornenie", "V načítanom súbore sa nenachádza sekcia 'results'.")
            return

        try:
            import matplotlib.pyplot as plt
        except ImportError:
            messagebox.showerror(
                "Chyba knižnice",
                "Na vykreslenie grafu je potrebná knižnica 'matplotlib'.\n"
                "Nainštalujte ju v termináli pomocou: pip install matplotlib"
            )
            return

        fname = os.path.basename(self.file_path_var.get())
        sn = extract_serial_number(self.current_json_data, fname)
        connect_pts = self.plot_connect_points_var.get()

        # Vetva pre HV stability (zobrazuje zvolené krivky CURRENT / CURRENT_RMS)
        if is_hv_stability_record(self.current_json_data, fname):
            show_curr = self.plot_hv_current_var.get()
            show_rms = self.plot_hv_rms_var.get()

            if not show_curr and not show_rms:
                messagebox.showwarning(
                    "Upozornenie",
                    "Zvoľte aspoň jednu krivku na vykreslenie (CURRENT alebo CURRENT_RMS)."
                )
                return

            hv_data = extract_hv_stability_data(self.current_json_data)
            if hv_data and (hv_data["current_vals"] is not None or hv_data["current_rms_vals"] is not None):
                plt.close("all")

                if self.is_dark_mode:
                    plt.style.use("dark_background")
                    curr_color = "#3399ff"
                    rms_color = "#ffb84d"
                    limit_color = "#ff4d4d"
                    grid_alpha = 0.3
                else:
                    plt.style.use("default")
                    curr_color = "#0066cc"
                    rms_color = "#e67e00"
                    limit_color = "crimson"
                    grid_alpha = 0.6

                fig, ax = plt.subplots(figsize=(9, 6))
                t_vals = hv_data["time_vals"]
                plotted_any = False

                if show_curr and hv_data["current_vals"] is not None:
                    c_vals = hv_data["current_vals"]
                    ax.plot(
                        t_vals[:len(c_vals)],
                        c_vals,
                        marker='o',
                        markersize=3,
                        linestyle='-' if connect_pts else 'None',
                        color=curr_color,
                        label='CURRENT'
                    )
                    plotted_any = True

                if show_rms and hv_data["current_rms_vals"] is not None:
                    r_vals = hv_data["current_rms_vals"]
                    ax.plot(
                        t_vals[:len(r_vals)],
                        r_vals,
                        marker='s',
                        markersize=3,
                        linestyle='--' if connect_pts else 'None',
                        color=rms_color,
                        label='CURRENT_RMS'
                    )
                    plotted_any = True

                if not plotted_any:
                    plt.close(fig)
                    messagebox.showwarning(
                        "Chyba dát",
                        "Zvolená veličina (CURRENT / CURRENT_RMS) sa v tomto súbore nenachádza."
                    )
                    return

                #if hv_data.get("ps_ilimit") is not None:
                #    ax.axhline(
                #       y=hv_data["ps_ilimit"],
                #       color=limit_color,
                #       linestyle=':',
                #       linewidth=1.5,
                #       label=f"PS_ILIMIT ({hv_data['ps_ilimit']})"
                #   )

                title_parts = ["HV Stability"]
                if sn and sn != "N/A":
                    title_parts.append(f"SN: {sn}")
                if hv_data.get("set_voltage") is not None:
                    title_parts.append(f"Vset: {hv_data['set_voltage']} V")

                ax.set_title(" | ".join(title_parts), fontsize=13, fontweight='bold', pad=12)
                ax.set_xlabel(hv_data["xlabel"], fontsize=10)
                ax.set_ylabel(hv_data["ylabel"], fontsize=10)
                ax.grid(True, linestyle='--', alpha=grid_alpha)
                ax.legend(loc='best')

                plt.tight_layout()
                plt.show()
                return

        voltage_vals, current_vals, vbd_val, xlabel, ylabel = extract_iv_data_from_results(results)

        if voltage_vals is not None and current_vals is not None:
            plt.close("all")

            if self.is_dark_mode:
                plt.style.use("dark_background")
                line_color = "#3399ff"
                vbd_color = "#ff4d4d"
                box_bg = "#222222"
                box_border = "#555555"
                text_color = "white"
                grid_alpha = 0.3
            else:
                plt.style.use("default")
                line_color = "#0066cc"
                vbd_color = "crimson"
                box_bg = "white"
                box_border = "gray"
                text_color = "black"
                grid_alpha = 0.6

            fig, ax = plt.subplots(figsize=(9, 6))

            ax.plot(
                voltage_vals,
                current_vals,
                marker='o',
                markersize=3,
                linestyle='-' if connect_pts else 'None',
                color=line_color,
                label='I-V Charakteristika'
            )

            if vbd_val is not None and isinstance(vbd_val, (int, float)) and abs(vbd_val) < 1e6:
                ax.axvline(x=vbd_val, color=vbd_color, linestyle='--', linewidth=1.8, label=f'VBD ({vbd_val} V)')
                y_max = max(current_vals) if current_vals else 0
                ax.text(vbd_val, y_max * 0.5, f'  VBD = {vbd_val} V', color=vbd_color, fontweight='bold', verticalalignment='center')

            info_lines = []
            if vbd_val is not None:
                info_lines.append(f"VBD: {vbd_val} V")

            if info_lines:
                info_text = "\n".join(info_lines)
                props = dict(boxstyle='round,pad=0.5', facecolor=box_bg, edgecolor=box_border, alpha=0.85)
                ax.text(0.04, 0.92, info_text, transform=ax.transAxes, fontsize=10, fontweight='bold', color=text_color,
                        verticalalignment='top', bbox=props)

            ax.set_title("Volt-Ampérová charakteristika (I-V)", fontsize=13, fontweight='bold', pad=12)
            ax.set_xlabel(xlabel, fontsize=10)
            ax.set_ylabel(ylabel, fontsize=10)
            ax.grid(True, linestyle='--', alpha=grid_alpha)
            ax.legend(loc='lower right')

            plt.tight_layout()
            plt.show()
        else:
            messagebox.showerror(
                "Chyba dát",
                "V sekcii 'results' sa nenájdu platné dáta pre graf (I-V ani HV stability)."
            )

    def setup_folder_tab(self):
        top_frame = ttk.LabelFrame(self.tab_folder, text=" Nastavenie priečinka ", padding=8)
        top_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(top_frame, text="Priečinok:").grid(row=0, column=0, sticky="w", padx=5, pady=2)

        self.folder_path_var = tk.StringVar(value=DEFAULT_DATA_FOLDER)
        folder_entry = ttk.Entry(top_frame, textvariable=self.folder_path_var)
        folder_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=2)

        browse_folder_btn = ttk.Button(top_frame, text="Prehliadať...", command=self.browse_folder)
        browse_folder_btn.grid(row=0, column=2, padx=5, pady=2)

        scan_btn = ttk.Button(top_frame, text="Načítať znova", command=self.scan_folder_json_files, bootstyle="primary")
        scan_btn.grid(row=0, column=3, padx=5, pady=2)

        expand_btn = ttk.Button(top_frame, text="+ Rozbaliť všetko", command=self.expand_all_nodes, bootstyle="outline-secondary")
        expand_btn.grid(row=0, column=4, padx=3, pady=2)

        collapse_btn = ttk.Button(top_frame, text="− Zbaliť všetko", command=self.collapse_all_nodes, bootstyle="outline-secondary")
        collapse_btn.grid(row=0, column=5, padx=3, pady=2)

        top_frame.columnconfigure(1, weight=1)

        filter_frame = ttk.LabelFrame(self.tab_folder, text=" Vyhľadávanie, Filtrovanie & Zoraďovanie ", padding=8)
        filter_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(filter_frame, text="Vyhľadať:").grid(row=0, column=0, sticky="w", padx=(5, 2), pady=2)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.refresh_tree_display())
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=16)
        search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=2)

        ttk.Label(filter_frame, text="Stav:").grid(row=0, column=2, sticky="w", padx=(0, 2), pady=2)
        self.status_filter_var = tk.StringVar(value="Všetky moduly")
        status_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.status_filter_var,
            values=["Všetky moduly", "Iba prešlé (ALL PASSED)", "Iba zlyhané (FAILED)"],
            state="readonly",
            width=18
        )
        status_combo.grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=2)
        status_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree_display())

        ttk.Checkbutton(
            filter_frame,
            text="Len 'Module Recovery'",
            variable=self.filter_recovery_var,
            command=self.refresh_tree_display,
            bootstyle="square-toggle"
        ).grid(row=0, column=4, sticky="w", padx=(0, 10), pady=2)

        ttk.Checkbutton(
            filter_frame,
            text="Len 'HvStability'",
            variable=self.filter_hvstability_var,
            command=self.refresh_tree_display,
            bootstyle="square-toggle"
        ).grid(row=0, column=5, sticky="w", padx=(0, 15), pady=2)

        ttk.Label(filter_frame, text="Zoradiť:").grid(row=0, column=6, sticky="w", padx=(0, 2), pady=2)
        self.sort_by_var = tk.StringVar(value="Dátumu / Času")
        sort_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.sort_by_var,
            values=["Sériového čísla (SN)", "Dátumu / Času", "Typu testu", "Názvu súboru"],
            state="readonly",
            width=16
        )
        sort_combo.grid(row=0, column=7, sticky="ew", padx=(0, 5), pady=2)
        sort_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree_display())

        self.sort_order_var = tk.StringVar(value="Zostupne (Z-A)")
        order_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.sort_order_var,
            values=["Vzostupne (A-Z)", "Zostupne (Z-A)"],
            state="readonly",
            width=14
        )
        order_combo.grid(row=0, column=8, sticky="ew", padx=(0, 5), pady=2)
        order_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree_display())

        filter_frame.columnconfigure(1, weight=1)
        filter_frame.columnconfigure(3, weight=1)

        graph_options_frame = ttk.LabelFrame(self.tab_folder, text=" Hromadný graf: Výber & Legendy ", padding=8)
        graph_options_frame.pack(fill="x", padx=10, pady=5)

        ttk.Button(graph_options_frame, text="Označiť všetko", command=self.select_all_visible_items, bootstyle="outline-info").pack(side="left", padx=4)
        ttk.Button(graph_options_frame, text="Odoznačiť všetko", command=self.deselect_all_items, bootstyle="outline-secondary").pack(side="left", padx=4)

        #ttk.Separator(graph_options_frame, orient="vertical").pack(side="left", fill="y", padx=8)

        #ttk.Checkbutton(graph_options_frame, text="SN", variable=self.plot_show_module_var, bootstyle="square-toggle").pack(side="left", padx=4)
        #ttk.Checkbutton(graph_options_frame, text="Dátum", variable=self.plot_show_date_var, bootstyle="square-toggle").pack(side="left", padx=4)
        #ttk.Checkbutton(graph_options_frame, text="Stav", variable=self.plot_show_status_var, bootstyle="square-toggle").pack(side="left", padx=4)
        #ttk.Checkbutton(graph_options_frame, text="VBD", variable=self.plot_show_vbd_var, bootstyle="square-toggle").pack(side="left", padx=4)

        ttk.Separator(graph_options_frame, orient="vertical").pack(side="left", fill="y", padx=8)

        ttk.Checkbutton(graph_options_frame, text="CURRENT", variable=self.plot_hv_current_var, bootstyle="square-toggle").pack(side="left", padx=4)
        ttk.Checkbutton(graph_options_frame, text="CURRENT_RMS", variable=self.plot_hv_rms_var, bootstyle="square-toggle").pack(side="left", padx=4)
        
        ttk.Separator(graph_options_frame, orient="vertical").pack(side="left", fill="y", padx=8)

        ttk.Checkbutton(graph_options_frame, text="Spojiť body", variable=self.plot_connect_points_var, bootstyle="square-toggle").pack(side="left", padx=4)

        btn_plot_multiple = ttk.Button(
            graph_options_frame,
            text="Vykresliť označené testy v grafe",
            command=self.plot_selected_folder_results,
            bootstyle="success"
        )
        btn_plot_multiple.pack(side="left", padx=12)

        self.stats_label = ttk.Label(
            self.tab_folder,
            text="Načítavam...",
            font=(UI_FONT_FAMILY, 10, "bold"),
            padding=(5, 2)
        )
        self.stats_label.pack(fill="x", padx=10, pady=(2, 5))

        table_frame = ttk.LabelFrame(self.tab_folder, text=" Zoznam testov ", padding=8)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("chk", "filename", "test_type", "date", "passed")
        self.tree_folder = ttk.Treeview(table_frame, columns=columns, show="tree headings", selectmode="extended")

        self.tree_folder.heading("#0", text=" Modul / SN", command=lambda: self.set_sort_column("Sériového čísla (SN)"))
        self.tree_folder.heading("chk", text="Výber [x]", command=self.toggle_all_checkboxes)
        self.tree_folder.heading("filename", text="Názov Súboru", command=lambda: self.set_sort_column("Názvu súboru"))
        self.tree_folder.heading("test_type", text="Typ Testu", command=lambda: self.set_sort_column("Typu testu"))
        self.tree_folder.heading("date", text="Dátum / Čas", command=lambda: self.set_sort_column("Dátumu / Času"))
        self.tree_folder.heading("passed", text="Výsledok (Passed)")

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

    def setup_functions_tab(self):
        self.user_info_frame = ttk.LabelFrame(self.tab_functions, text=" Aktuálny používateľ ", padding=12)
        self.user_info_frame.pack(fill="x", padx=10, pady=10)

        user_info_inner = ttk.Frame(self.user_info_frame)
        user_info_inner.pack(fill="x", expand=True)

        self.lbl_logged_user = ttk.Label(user_info_inner, text="user: ", font=(UI_FONT_FAMILY, 11, "bold"))
        self.lbl_logged_user.pack(side="left", padx=5)

        self.auth_frame = ttk.LabelFrame(self.tab_functions, text=" Autentifikácia & Načítanie funkcií ", padding=15)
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
            text="Zobraziť access kódy",
            variable=self.show_codes_var,
            command=self.toggle_show_codes,
            bootstyle="square-toggle"
        )
        show_checkbox.grid(row=2, column=1, sticky="w", padx=5, pady=5)

        btn_login = ttk.Button(self.auth_frame, text="Overiť & Načítať funkcie.py", command=self.on_login_and_load_functions, bootstyle="primary")
        btn_login.grid(row=3, column=1, sticky="w", padx=5, pady=12)

        self.auth_frame.columnconfigure(1, weight=1)

        exec_frame = ttk.LabelFrame(self.tab_functions, text=" Dostupné funkcie z funkcie.py ", padding=15)
        exec_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        ttk.Label(exec_frame, text="Vyber funkciu:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.selected_fn_var = tk.StringVar()
        self.fn_combo = ttk.Combobox(exec_frame, textvariable=self.selected_fn_var, state="readonly", width=40)
        self.fn_combo.grid(row=0, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        self.fn_combo.bind("<<ComboboxSelected>>", self.display_function_description)

        ttk.Label(exec_frame, text="Argumenty (oddelené čiarkou):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.fn_args_var = tk.StringVar(value="args")
        fn_args_entry = ttk.Entry(exec_frame, textvariable=self.fn_args_var, width=40)
        fn_args_entry.grid(row=1, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        ttk.Label(exec_frame, text="Napr.: args (k dispozícii sú: client, args, verbose, bad_connection, w_data)", font=(UI_FONT_FAMILY, 8, "italic")).grid(row=2, column=1, columnspan=2, sticky="w", padx=5, pady=0)

        ttk.Label(exec_frame, text="Popis funkcie:").grid(row=3, column=0, sticky="nw", padx=5, pady=5)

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

        self.fn_status_label = ttk.Label(status_box, text="Stav: Pripravené", font=(UI_FONT_FAMILY, 9, "bold"))
        self.fn_status_label.pack(side="left", padx=(0, 15))

        self.fn_progress = ttk.Progressbar(status_box, mode='indeterminate', length=220, bootstyle="success-striped")
        self.fn_progress.pack(side="left", padx=5)

        btn_box = ttk.Frame(exec_frame)
        btn_box.grid(row=5, column=1, columnspan=2, sticky="w", padx=5, pady=10)

        self.btn_exec = ttk.Button(btn_box, text="Spustiť zvolenú funkciu", command=self.execute_selected_function, bootstyle="success")
        self.btn_exec.pack(side="left", padx=(0, 10))

        exec_frame.columnconfigure(1, weight=1)
        exec_frame.rowconfigure(3, weight=1)

    def toggle_show_codes(self):
        show_char = "" if self.show_codes_var.get() else "*"
        self.entry_code1.config(show=show_char)
        self.entry_code2.config(show=show_char)

    def on_login_and_load_functions(self):
        code1 = self.access_code1_var.get().strip()
        code2 = self.access_code2_var.get().strip()

        if not code1 or not code2:
            messagebox.showwarning("Upozornenie", "Zadajte oba Access kódy.")
            return

        try:
            self.client_instance = login(code1, code2)
            global fn_module
            fn_module = load_external_module("funkcie")

            if fn_module is None:
                messagebox.showerror("Chyba", "Súbor 'funkcie.py' nebol nájdený v priečinku aplikácie!")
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

            messagebox.showinfo("Úspech", "Autentifikácia prebehla úspešne a funkcie boli načítané!")

        except Exception as e:
            messagebox.showerror("Chyba", f"Autentifikácia alebo načítanie zlyhalo:\n{e}")

    def display_function_description(self, event=None):
        fn_name = self.selected_fn_var.get()
        if not fn_name or fn_name not in self.loaded_functions:
            return

        fn_obj = self.loaded_functions[fn_name]
        doc = inspect.getdoc(fn_obj) or "Bez popisu (docstring)."

        self.fn_desc_text.config(state="normal")
        self.fn_desc_text.delete("1.0", tk.END)
        self.fn_desc_text.insert(tk.END, f"Funkcia: {fn_name}\n\nPopis:\n{doc}")
        self.fn_desc_text.config(state="disabled")

    def execute_selected_function(self):
        fn_name = self.selected_fn_var.get()
        if not fn_name or fn_name not in self.loaded_functions:
            messagebox.showwarning("Upozornenie", "Zvoľte platnú funkciu zo zoznamu.")
            return

        if fn_module is not None:
            setattr(fn_module, "client", self.client_instance)
            setattr(fn_module, "bad_connection", self.bad_connection)
            setattr(fn_module, "w_data", self.w_data)

        self.btn_exec.config(state="disabled")
        self.fn_status_label.config(text="Stav: Funkcia prebieha...", bootstyle="warning")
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

        def run_in_thread():
            try:
                result = fn_obj(*args_list)
                self.after(0, lambda: self.on_function_success(fn_name, result))
            except Exception as e:
                self.after(0, lambda: self.on_function_error(fn_name, e))

        threading.Thread(target=run_in_thread, daemon=True).start()

    def on_function_success(self, fn_name, result):
        self.fn_progress.stop()
        self.btn_exec.config(state="normal")
        self.fn_status_label.config(text="Stav: Hotovo", bootstyle="success")
        messagebox.showinfo("Výsledok", f"Funkcia '{fn_name}' úspešne prebehla.\nVýsledok: {result}")

    def on_function_error(self, fn_name, error):
        self.fn_progress.stop()
        self.btn_exec.config(state="normal")
        self.fn_status_label.config(text="Stav: Chyba", bootstyle="danger")
        messagebox.showerror("Chyba", f"Chyba pri vykonávaní funkcie '{fn_name}':\n{error}")

    def setup_class_tab(self):
        main_frame = ttk.LabelFrame(self.tab_class, text=" Inšpekcia tried v modulegazda ", padding=10)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(top_frame, text="Vyber triedu (Class):", anchor="w").pack(side="left", padx=(0, 5))

        self.selected_class_var = tk.StringVar()
        self.class_combo = ttk.Combobox(top_frame, textvariable=self.selected_class_var, state="readonly", width=30)
        self.class_combo.pack(side="left", padx=5)
        self.class_combo.bind("<<ComboboxSelected>>", self.display_class_info)

        reload_btn = ttk.Button(top_frame, text="Obnoviť", command=self.load_classes)
        reload_btn.pack(side="left", padx=5)

        ttk.Label(main_frame, text="Detail vybranej class:", anchor="w").pack(fill="x", pady=(5, 2))

        text_container = ttk.Frame(main_frame)
        text_container.pack(fill="both", expand=True)

        self.class_info_text = tk.Text(text_container, wrap="word")
        self.class_info_text.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(text_container, orient="vertical", command=self.class_info_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.class_info_text.config(yscrollcommand=scrollbar.set)

        self.classes_dict = {}
        self.load_classes()

    def load_classes(self):
        self.classes_dict.clear()

        if mg is None:
            self.class_info_text.delete("1.0", tk.END)
            self.class_info_text.insert(
                tk.END,
                "ERROR: Modul 'modulegazda' nebol nájdený!\n"
                "Uistite sa, že súbor 'modulegazda.py' je v rovnakom priečinku ako tento skript."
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
            self.class_info_text.insert(tk.END, "V module 'modulegazda' sa nenachádzajú žiadne triedy.")

    def display_class_info(self, event=None):
        class_name = self.selected_class_var.get()
        if not class_name or class_name not in self.classes_dict:
            return

        cls_obj = self.classes_dict[class_name]

        docstring = inspect.getdoc(cls_obj) or "Bez dokumentácie (docstring)."
        bases = [b.__name__ for b in cls_obj.__bases__]
        methods = [name for name, func in inspect.getmembers(cls_obj, predicate=inspect.isroutine)]
        attributes = [name for name in cls_obj.__dict__.keys() if not name.startswith('__')]

        output = [
            f"=== TRIEDA: {class_name} ===",
            f"Dedičnosť od: {', '.join(bases)}",
            f"\n--- Dokumentácia ---",
            f"{docstring}",
            f"\n--- Metódy ({len(methods)}) ---",
            ", ".join(methods) if methods else "Žiadne metódy.",
            f"\n--- Atribúty / Polia ({len(attributes)}) ---",
            ", ".join(attributes) if attributes else "Žiadne špeciálne atribúty."
        ]

        self.class_info_text.delete("1.0", tk.END)
        self.class_info_text.insert(tk.END, "\n".join(output))

    def setup_about_tab(self):
        main_frame = ttk.LabelFrame(self.tab_about, text=" O aplikácii & Prehľad ovládania ", padding=10)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        text_container = ttk.Frame(main_frame)
        text_container.pack(fill="both", expand=True)

        self.about_text = tk.Text(text_container, wrap="word", font=(UI_FONT_FAMILY, 10))
        self.about_text.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(text_container, orient="vertical", command=self.about_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.about_text.config(yscrollcommand=scrollbar.set)

        about_content = """=== 1. JSON INSPECTOR ===
• Načítanie súboru: Možnosť zadať cestu ručne alebo vybrať JSON súbor cez tlačidlo „Prehliadať...“.
• Výber sekcie/triedy: Zobrazenie konkrétnych častí JSON súboru (Súhrn, Overall, Celý JSON alebo špecifické triedy).
• Vizuálny stav testu: Farebné označenie, či test prešiel (PASSED) alebo zlyhal (FAILED).
• Vyhľadávanie (Ctrl+F): Pokročilé vyhľadávanie reťazcov v texte JSON súboru s podsvietením zhôd.
• Vykreslenie grafu: Generovanie I-V charakteristiky alebo priebehu HV stability (CURRENT / CURRENT_RMS, spájanie bodov).

=== 2. HROMADNÁ KONTROLA ===
• Skenovanie priečinka: Automatické načítanie všetkých JSON súborov zo zadaného adresára zoskupených podľa sériového čísla (SN) modulu.
• Filtrovanie a vyhľadávanie:
  - Vyhľadávacie pole pre filtrovanie podľa SN, názvu súboru alebo typu testu.
  - Stavové filtre (Všetky moduly, Iba prešlé, Iba zlyhané).
  - Filtre „Len 'Module Recovery'“ a „Len 'HvStability'“.
• Zoraďovanie (s formátom dátumu dd/mm/yyyy a predvoleným zoradením zostupne) a zaškrtávanie pre hromadné vykresľovanie testov.

=== 3. FUNKCIE ===
• Autentifikácia pomocou Access Code 1 & Access Code 2.
• Dynamické načítanie funkcií zo súboru funkcie.py.

=== 4. CLASS INSPECTOR ===
• Inšpekcia tried v module modulegazda.

=== 5. ABOUT ===
• Informácie o aplikácii, prepínanie tmavého a svetlého režimu.
"""
        self.about_text.insert(tk.END, about_content)
        self.about_text.config(state="disabled")

    def set_sort_column(self, col_name):
        if self.sort_by_var.get() == col_name:
            current_order = self.sort_order_var.get()
            self.sort_order_var.set("Zostupne (Z-A)" if "Vzostupne" in current_order else "Vzostupne (A-Z)")
        else:
            self.sort_by_var.set(col_name)
            self.sort_order_var.set("Vzostupne (A-Z)")
        self.refresh_tree_display()

    def browse_folder(self):
        selected_dir = filedialog.askdirectory(title="Vyberte priečinok s JSON súbormi")
        if selected_dir:
            self.folder_path_var.set(selected_dir)
            self.scan_folder_json_files()

    def expand_all_nodes(self):
        for parent in self.tree_folder.get_children():
            self.tree_folder.item(parent, open=True)

    def collapse_all_nodes(self):
        for parent in self.tree_folder.get_children():
            self.tree_folder.item(parent, open=False)

    def scan_folder_json_files(self):
        folder_path = self.folder_path_var.get().strip()
        self.raw_folder_data.clear()

        if not os.path.exists(folder_path):
            self.refresh_tree_display()
            self.stats_label.config(text=f"Priečinok '{folder_path}' neexistuje!", bootstyle="danger")
            return

        json_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.json')]

        if not json_files:
            self.refresh_tree_display()
            self.stats_label.config(text=f"V priečinku '{folder_path}' sa nenachádzajú žiadne .json súbory.", bootstyle="warning")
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

            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if isinstance(data, dict):
                    serial_number = extract_serial_number(data, filename)
                    if not serial_number or serial_number == "N/A":
                        serial_number = "Neznámy Modul"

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

            except Exception:
                serial_number = filename.split("_")[0] if "_" in filename else "Chyba Načítania"
                test_type_str = "Chyba súboru"

            if not serial_number:
                serial_number = "Neznámy Modul"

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
                "is_hv_stability": is_hv_stab
            }

            if serial_number not in self.raw_folder_data:
                self.raw_folder_data[serial_number] = []
            self.raw_folder_data[serial_number].append(file_record)

        self.refresh_tree_display()

    def refresh_tree_display(self):
        for item in self.tree_folder.get_children():
            self.tree_folder.delete(item)

        if not self.raw_folder_data:
            return

        search_query = self.search_var.get().strip().lower()
        filter_status = self.status_filter_var.get()
        filter_recovery = self.filter_recovery_var.get()
        filter_hvstability = self.filter_hvstability_var.get()
        sort_by = self.sort_by_var.get()
        reverse_order = "Zostupne" in self.sort_order_var.get()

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

            if filter_status == "Iba prešlé (ALL PASSED)" and (mod_failed > 0 or mod_passed < mod_total):
                continue
            if filter_status == "Iba zlyhané (FAILED)" and mod_failed == 0:
                continue

            filtered_modules[sn] = matching_records

        def get_module_sort_key(sn_key):
            records = filtered_modules[sn_key]
            if sort_by == "Dátumu / Času":
                return max((r["date_dt"] for r in records), default=datetime.min)
            elif sort_by == "Typu testu":
                return records[0]["test_type"] if records else ""
            elif sort_by == "Názvu súboru":
                return records[0]["filename"] if records else ""
            else:
                return sn_key

        sorted_sn_list = sorted(filtered_modules.keys(), key=get_module_sort_key, reverse=reverse_order)

        for sn in sorted_sn_list:
            records = filtered_modules[sn]

            if sort_by == "Dátumu / Času":
                records = sorted(records, key=lambda x: x["date_dt"], reverse=reverse_order)
            elif sort_by == "Typu testu":
                records = sorted(records, key=lambda x: x["test_type"], reverse=reverse_order)
            elif sort_by == "Názvu súboru":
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
                mod_status = f"✗ FAILED ({mod_passed}/{mod_total} Prešlo)"
            elif mod_passed == mod_total and mod_total > 0:
                mod_status = f"✓ ALL PASSED ({mod_passed}/{mod_total})"
            else:
                mod_status = f"? INCOMPLETE ({mod_passed}/{mod_total})"

            all_checked = all(r["full_path"] in self.checked_paths for r in records)
            some_checked = any(r["full_path"] in self.checked_paths for r in records)
            parent_chk = "[x]" if all_checked else ("[-]" if some_checked else "[ ]")

            parent_node = self.tree_folder.insert(
                "",
                "end",
                text=f"Modul: {sn}",
                values=(parent_chk, f"({mod_total} testov)", "", "", mod_status),
                open=False,
                tags=("module_parent", sn)
            )

            for rec in records:
                p_stat = rec["passed"]
                if p_stat is True or str(p_stat).lower() == "true":
                    status_text = "✓ PASSED (Prešiel)"
                    tag = "passed"
                elif p_stat is False or str(p_stat).lower() == "false":
                    status_text = "✗ FAILED (Neprešiel)"
                    tag = "failed"
                else:
                    status_text = "? UNKNOWN"
                    tag = "unknown"

                child_chk = "[x]" if rec["full_path"] in self.checked_paths else "[ ]"

                self.tree_folder.insert(
                    parent_node,
                    "end",
                    text="",
                    values=(child_chk, rec["filename"], rec["test_type"], rec["date"], status_text),
                    tags=(tag, rec["full_path"], sn)
                )

        self.apply_theme_colors()

        self.stats_label.config(
            text=f"Zobrazené Moduly: {displayed_modules_count}   |   Súbory: {total_files}   |   ✓ PASSED: {total_passed}   |   ✗ FAILED: {total_failed}   |   ? Neznáme: {total_unknown}",
            bootstyle="info"
        )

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

            self.refresh_tree_display()

    def select_all_visible_items(self):
        for parent_id in self.tree_folder.get_children():
            children = self.tree_folder.get_children(parent_id)
            for cid in children:
                ctags = self.tree_folder.item(cid, "tags")
                if len(ctags) >= 2:
                    self.checked_paths.add(ctags[1])
        self.refresh_tree_display()

    def deselect_all_items(self):
        self.checked_paths.clear()
        self.refresh_tree_display()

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

    def show_context_menu(self, event):
        item_id = self.tree_folder.identify_row(event.y)
        if item_id:
            self.tree_folder.selection_set(item_id)
            self.context_menu.post(event.x_root, event.y_root)

    def get_selected_sn_and_file_info(self):
        selected_items = self.tree_folder.selection()
        if not selected_items:
            return None, None, None

        item_id = selected_items[0]
        tags = self.tree_folder.item(item_id, "tags")
        values = self.tree_folder.item(item_id, "values")
        text = self.tree_folder.item(item_id, "text")

        sn = None
        filename = None
        filepath = None

        if "module_parent" in tags:
            if text and "Modul:" in text:
                sn = text.replace("Modul:", "").strip()
            elif len(tags) >= 2:
                sn = tags[1]
        else:
            if len(tags) >= 3:
                sn = tags[2]
            if len(values) >= 2:
                filename = values[1]
            if len(tags) >= 2:
                filepath = tags[1]

        return sn, filename, filepath

    def copy_selected_sn(self):
        sn, _, _ = self.get_selected_sn_and_file_info()
        if sn:
            self.clipboard_clear()
            self.clipboard_append(sn)
            messagebox.showinfo("Kopírovanie", f"Sériové číslo ' {sn} ' bolo skopírované.")

    def copy_selected_filename(self):
        _, filename, _ = self.get_selected_sn_and_file_info()
        if filename:
            self.clipboard_clear()
            self.clipboard_append(filename)
            messagebox.showinfo("Kopírovanie", f"Názov súboru ' {filename} ' bol skopírovaný.")

    def copy_selected_filepath(self):
        _, _, filepath = self.get_selected_sn_and_file_info()
        if filepath:
            self.clipboard_clear()
            self.clipboard_append(filepath)
            messagebox.showinfo("Kopírovanie", f"Cesta k súboru bola skopírovaná:\n{filepath}")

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

    def plot_selected_folder_results(self):
        file_paths = self.get_selected_folder_file_paths()

        if not file_paths:
            messagebox.showwarning(
                "Upozornenie",
                "Označte najprv súbory pomocou políčok [x] v tabuľke alebo vyberte riadky v tabuľke!"
            )
            return

        try:
            import matplotlib.pyplot as plt
            from matplotlib.lines import Line2D
        except ImportError:
            messagebox.showerror(
                "Chyba knižnice",
                "Na vykreslenie grafu je potrebná knižnica 'matplotlib'.\n"
                "Nainštalujte ju v termináli pomocou: pip install matplotlib"
            )
            return

        valid_curves = []
        recovery_notes = []
        hv_stability_records = []
        VBD_time = []
        connect_pts = self.plot_connect_points_var.get()

        for path in file_paths:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                filename = os.path.basename(path)
                sn = extract_serial_number(data, filename)
                raw_date = data.get("date") or data.get("cts") or "N/A"
                date_str, date_dt = parse_date(raw_date)
                passed_status = data.get("passed")

                if is_hv_stability_record(data, filename):
                    hv_parsed = extract_hv_stability_data(data)
                    if hv_parsed and (hv_parsed["current_vals"] is not None or hv_parsed["current_rms_vals"] is not None):
                        hv_stability_records.append({
                            "hv": hv_parsed,
                            "passed": passed_status,
                            "sn": sn,
                            "date": date_str,
                            "date_dt": date_dt,
                            "filename": filename,
                        })
                        continue

                results = data.get("results", [])
                voltage_vals, current_vals, vbd_val, _, _ = extract_iv_data_from_results(results)

                if voltage_vals is not None and current_vals is not None:
                    valid_curves.append({
                        "voltage": voltage_vals,
                        "current": current_vals,
                        "vbd": vbd_val,
                        "passed": passed_status,
                        "sn": sn,
                        "date": date_str,
                        "date_dt": date_dt,
                        "filename": filename
                    })
                else:
                    method_val = None
                    duration_val = None
                    if isinstance(results, list):
                        for item in results:
                            if isinstance(item, dict):
                                code_val = str(item.get("code", "")).upper()
                                if code_val == "METHOD":
                                    method_val = item.get("value")
                                elif code_val == "DURATION":
                                    duration_val = item.get("value")

                    if method_val is not None or "recovery" in filename.lower() or "recovery" in str(data.get("testType", "")).lower():
                        dur_str = f" | Trvanie: {duration_val}" if duration_val is not None else ""
                        recovery_notes.append({
                            "sn": sn,
                            "date": date_str,
                            "date_dt": date_dt,
                            "method": method_val or "N/A",
                            "duration": duration_val,
                            "label_text": f"λ Metóda: {method_val or 'N/A'}{dur_str} | Dátum: {date_str} |",
                            "filename": filename
                        })

            except Exception:
                continue

        if not valid_curves and not recovery_notes and not hv_stability_records:
            messagebox.showerror(
                "Chyba dát",
                "V označených súboroch sa nenájdu žiadne platné dáta na zobrazenie."
            )
            return

        if hv_stability_records and not self.plot_hv_current_var.get() and not self.plot_hv_rms_var.get():
            messagebox.showwarning(
                "Upozornenie",
                "Pre HV stability graf zvoľte aspoň jednu krivku (CURRENT alebo CURRENT_RMS)."
            )
            if not valid_curves and not recovery_notes:
                return

        plt.close("all")
        if self.is_dark_mode:
            plt.style.use("dark_background")
            grid_alpha = 0.3
        else:
            plt.style.use("default")
            grid_alpha = 0.6

        # Ak sú označené HV stability súbory, vykreslíme ich graf podľa zvolených checkboxov
        if hv_stability_records and (self.plot_hv_current_var.get() or self.plot_hv_rms_var.get()):
            hv_stability_records.sort(key=lambda x: x["date_dt"], reverse=True)
            fig_hv, ax_hv = plt.subplots(figsize=(10, 6.5))

            show_curr = self.plot_hv_current_var.get()
            show_rms = self.plot_hv_rms_var.get()
            plotted_hv_any = False

            for rec in hv_stability_records:
                hv = rec["hv"]
                t_vals = hv["time_vals"]
                prefix_parts = []
                if self.plot_show_module_var.get() and rec["sn"] != "N/A":
                    prefix_parts.append(f"SN: {rec['sn']}")
                if self.plot_show_date_var.get() and rec["date"] != "N/A":
                    prefix_parts.append(f"Dátum: {rec['date']}")
                if self.plot_show_status_var.get() and rec["passed"] is not None:
                    p_bool = (rec["passed"] is True or str(rec["passed"]).lower() == "true")
                    prefix_parts.append(f"Stav: {'PASSED' if p_bool else 'FAILED'}")
                prefix = " | ".join(prefix_parts) if prefix_parts else rec["filename"]

                if show_curr and hv["current_vals"] is not None:
                    c_vals = hv["current_vals"]
                    ax_hv.plot(
                        t_vals[:len(c_vals)],
                        c_vals,
                        marker='o',
                        markersize=3,
                        linestyle='-' if connect_pts else 'None',
                        linewidth=1.5,
                        label=f"{prefix} — CURRENT"
                    )
                    plotted_hv_any = True
                if show_rms and hv["current_rms_vals"] is not None:
                    r_vals = hv["current_rms_vals"]
                    ax_hv.plot(
                        t_vals[:len(r_vals)],
                        r_vals,
                        marker='s',
                        markersize=3,
                        linestyle='--' if connect_pts else 'None',
                        linewidth=1.5,
                        label=f"{prefix} — CURRENT_RMS"
                    )
                    plotted_hv_any = True

            if plotted_hv_any:
                active_labels = []
                if show_curr:
                    active_labels.append("CURRENT")
                if show_rms:
                    active_labels.append("CURRENT_RMS")
                ax_hv.set_title(f"HV Stability — {' & '.join(active_labels)}", fontsize=13, fontweight='bold', pad=12)
                ax_hv.set_xlabel("Time [s]", fontsize=10)
                ax_hv.set_ylabel("Current", fontsize=10)
                ax_hv.grid(True, linestyle='--', alpha=grid_alpha)
                ax_hv.legend(loc='best', fontsize=8)
                fig_hv.tight_layout()
            else:
                plt.close(fig_hv)

            if not valid_curves and not recovery_notes:
                if plotted_hv_any:
                    plt.show()
                else:
                    messagebox.showwarning("Chyba dát", "Zvolená veličina sa v označených súboroch nenachádza.")
                return

        valid_curves.sort(key=lambda x: x["date_dt"], reverse=True)

        all_sns = set()
        for c in valid_curves:
            if c["sn"] and c["sn"] != "N/A":
                all_sns.add(c["sn"])
        for rn in recovery_notes:
            if rn["sn"] and rn["sn"] != "N/A":
                all_sns.add(rn["sn"])

        single_sn_mode = (len(all_sns) == 1)
        common_sn = list(all_sns)[0] if single_sn_mode else None

        fig, ax = plt.subplots(figsize=(10, 6.5))

        show_sn = self.plot_show_module_var.get() and not single_sn_mode
        show_date = self.plot_show_date_var.get()
        show_status = self.plot_show_status_var.get()
        show_vbd = self.plot_show_vbd_var.get()

        legend_handles = []
        legend_labels = []
        legend_colors = []
        markers_list = ['o', 's', 'D', '^', 'v', '<', '>', 'p', '*', 'h', 'H', '+', 'x', '|', '_']
        for idx, curve in enumerate(valid_curves):
            label_parts = []

            if show_sn and curve["sn"] != "N/A":
                label_parts.append(f"SN: {curve['sn']}")

            if show_date and curve["date"] != "N/A":
                label_parts.append(f"Dátum: {curve['date']}")

            if show_status and curve["passed"] is not None:
                p_bool = (curve["passed"] is True or str(curve["passed"]).lower() == "true")
                p_str = "PASSED" if p_bool else "FAILED"
                label_parts.append(f"Stav: {p_str}")

            if show_vbd and curve["vbd"] is not None:
                label_parts.append(f"VBD: {curve['vbd']} V")

            if not label_parts:
                label_parts.append(curve["filename"][:25] + "...")

            label_str = " | ".join(label_parts)
            current_marker = markers_list[idx % len(markers_list)]
            line, = ax.plot(
                curve["voltage"],
                curve["current"],
                marker=current_marker,
                markersize=6,
                linestyle='-' if connect_pts else 'None',
                linewidth=1.5
            )

            if curve["vbd"] is not None and isinstance(curve["vbd"], (int, float)) and abs(curve["vbd"]) < 1e6:
                ax.axvline(
                    x=curve["vbd"],
                    color=line.get_color(),
                    linestyle='--',
                    alpha=0.6,
                    linewidth=1.2
                )
                VBD_time.append((curve["vbd"], curve["date_dt"], curve["sn"]))

            p_bool = (curve["passed"] is True or str(curve["passed"]).lower() == "true")
            if p_bool:
                col_hex = "#2ee59d" if self.is_dark_mode else "#198754"
            else:
                col_hex = "#ff4d4d" if self.is_dark_mode else "#dc3545"

            legend_handles.append(line)
            legend_labels.append(label_str)
            legend_colors.append(col_hex)

        vbd_points = []
        for curve in valid_curves:
            vbd_val = curve.get("vbd")
            if vbd_val is not None and isinstance(vbd_val, (int, float)) and abs(vbd_val) < 1e6:
                vbd_points.append(curve)

        vbd_points.sort(key=lambda x: x["date_dt"])
        recovery_notes.sort(key=lambda x: x["date_dt"])

        arrow_pairs = []
        seen_pairs = set()

        if recovery_notes and vbd_points:
            for rn in recovery_notes:
                rec_dt = rn["date_dt"]

                before_candidates = [c for c in vbd_points if c["date_dt"] < rec_dt]
                target_before = max(before_candidates, key=lambda x: x["date_dt"]) if before_candidates else None

                after_candidates = [c for c in vbd_points if c["date_dt"] > rec_dt]
                target_after = min(after_candidates, key=lambda x: x["date_dt"]) if after_candidates else None

                if target_before and target_after:
                    vbd_start = target_before["vbd"]
                    vbd_end = target_after["vbd"]
                    vbd_diff = vbd_end - vbd_start

                    rn["vbd_diff"] = vbd_diff

                    if vbd_diff == 0:
                        dur_val = rn.get("duration")
                        rn["label_text"] = f"λ Metóda: {rn.get('method', 'N/A')} | Trvanie: {dur_val} | Dátum: {rn['date']} | Posun: 0V"
                        rn["is_failed"] = True
                    else:
                        rn["is_failed"] = False
                        pair_key = (target_before["filename"], target_after["filename"])
                        if pair_key not in seen_pairs:
                            seen_pairs.add(pair_key)
                            arrow_pairs.append((target_before, target_after, rn["date"], vbd_diff))
                else:
                    rn["is_failed"] = False

        combined_items = []
        for c, h, l, col in zip(valid_curves, legend_handles, legend_labels, legend_colors):
            combined_items.append({
                "dt": c["date_dt"],
                "type": "curve",
                "handle": h,
                "label": l,
                "color": col
            })

        for rn in recovery_notes:
            dummy_handle = Line2D([0], [0], color="darkorange", marker='o', markersize=3)
            fail_col = "darkorange" if self.is_dark_mode else "#fd7e14"
            col = fail_col if rn.get("is_failed") else ("darkorange" if self.is_dark_mode else "#fd7e14")
            combined_items.append({
                "dt": rn["date_dt"],
                "type": "recovery",
                "handle": dummy_handle,
                "label": rn["label_text"],
                "color": col
            })

        combined_items.sort(key=lambda x: x["dt"], reverse=True)

        final_handles = [item["handle"] for item in combined_items]
        final_labels = [item["label"] for item in combined_items]
        final_colors = [item["color"] for item in combined_items]

        if single_sn_mode:
            title_str = f"Modul SN: {common_sn} — I-V charakteristiky"
        else:
            title_str = "Porovnanie I-V charakteristík"

        ax.set_title(title_str, fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel("Voltage [V]", fontsize=10)
        ax.set_ylabel("Current [nA]", fontsize=10)
        ax.grid(True, linestyle='--', alpha=grid_alpha)

        if final_handles:
            leg = ax.legend(final_handles, final_labels, loc='upper left', bbox_to_anchor=(0.03, 0.97), fontsize=8)
            for text, col in zip(leg.get_texts(), final_colors):
                text.set_color(col)

        if arrow_pairs:
            y_min, y_max = ax.get_ylim()
            total_pairs = len(arrow_pairs)

            for i, (target_before, target_after, rec_date_str, vbd_diff) in enumerate(arrow_pairs):
                vbd_start = target_before["vbd"]
                vbd_end = target_after["vbd"]

                if total_pairs == 1:
                    y_arrow = y_min + (y_max - y_min) * 0.75
                else:
                    fraction = 0.68 + (0.22 * (i / (total_pairs - 1)))
                    y_arrow = y_min + (y_max - y_min) * fraction

                if vbd_start - vbd_end < 0:
                    arrow_style = "->"
                elif vbd_start - vbd_end > 0:
                    arrow_style = "<-"
                else:
                    arrow_style = "-|>"

                ax.annotate(
                    '',
                    xy=(vbd_end, y_arrow),
                    xytext=(vbd_start, y_arrow),
                    arrowprops=dict(
                        arrowstyle=arrow_style,
                        color="orange" if self.is_dark_mode else "darkorange",
                        lw=2,
                        mutation_scale=15
                    )
                )

                diff_str = f"{vbd_diff:+.1f} V"
                label_suffix = f" (Recovery: {rec_date_str})" if rec_date_str else ""

                ax.text(
                    (vbd_start + vbd_end) / 2,
                    y_arrow + (y_max - y_min) * 0.025,
                    f"Posun VBD{label_suffix}: {diff_str}",
                    horizontalalignment='center',
                    fontsize=8.5,
                    fontweight='bold',
                    color="orange" if self.is_dark_mode else "darkorange"
                )

        plt.tight_layout()
        plt.show()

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