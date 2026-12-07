"""Záložka „Nastavenia“."""

import os
import tkinter as tk
import ttkbootstrap as ttk
from tkinter import filedialog

from . import fonts, i18n
from .paths import BASE_DIR, DEFAULT_DATA_FOLDER
from .external import EXTRA_STAT_DEFAULTS, _coerce_to_default_type
from .settings import SETTINGS, save_settings
from .i18n import LANG_CODES, LANG_NAMES, tr


# Záložka „Nastavenia“.
class SettingsTabMixin:
    # Vytvorí záložku Nastavenia (jazyk, priečinky, režim, voľby popisov grafu a parametre stat).
    def setup_settings_tab(self):
        # 1. Jazyk & Farebný režim (Dark / Light)
        lang_frame = ttk.LabelFrame(self.tab_settings, text=tr("set_lang_frame"), padding=15)
        lang_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(lang_frame, text=tr("set_lang_label")).grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.lang_var = tk.StringVar(value=LANG_NAMES[i18n.LANG])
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
            font=(fonts.UI_FONT_FAMILY, 9, "bold")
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
            font=(fonts.UI_FONT_FAMILY, 8, "italic"),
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
        if code == i18n.LANG:
            return
        i18n.set_lang(code)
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
