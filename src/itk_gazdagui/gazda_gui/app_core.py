"""Spoločné veci hlavného okna: téma, kontextové menu, prepínanie jazyka."""

import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from . import fonts
from .fonts import _clean_env, apply_unicode_font
from .paths import BASE_DIR, DEFAULT_GRAPHS_FOLDER
from .settings import SETTINGS, save_settings
from .i18n import ORDER_KEYS, REV, SORT_KEYS, STATUS_KEYS, tr
from .data_utils import get_unique_filename
from .find_dialog import FindDialog


# Spoločné veci hlavného okna: téma, kontextové menu, prepínanie jazyka.
class CoreMixin:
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
            font=(fonts.UI_FONT_FAMILY, 9, "bold"),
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
            getattr(self, 'fn_output_text', None),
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
            self.tree_folder.tag_configure("module_parent", foreground=parent_fg, font=(fonts.UI_FONT_FAMILY, 10, "bold"))
            self.tree_folder.tag_configure("passed", background=pass_bg, foreground=pass_fg, font=(fonts.UI_FONT_FAMILY, 9, "bold"))
            self.tree_folder.tag_configure("failed", background=fail_bg, foreground=fail_fg, font=(fonts.UI_FONT_FAMILY, 9, "bold"))
            self.tree_folder.tag_configure("unknown", foreground=unknown_fg)

        if hasattr(self, "tree_stats"):
            good, mid, bad = (("#2ee59d", "#f0ad4e", "#ff4d4d") if self.is_dark_mode
                              else ("#137333", "#b06000", "#c5221f"))
            self.tree_stats.tag_configure("good", foreground=good)
            self.tree_stats.tag_configure("mid", foreground=mid)
            self.tree_stats.tag_configure("bad", foreground=bad)
            self.tree_stats.tag_configure("total", foreground=parent_fg, font=(fonts.UI_FONT_FAMILY, 10, "bold"))

        if hasattr(self, "about_text"):
            link_fg = "#66b2ff" if self.is_dark_mode else "#0a58ca"
            self.about_text.tag_configure("git_link", foreground=link_fg, underline=True)

    # Vytvorí kontextové menu tabuľky (kopírovanie SN, názvu a cesty súboru).
    def setup_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label=tr("ctx_sn"), command=self.copy_selected_sn)
        self.context_menu.add_command(label=tr("ctx_name"), command=self.copy_selected_filename)
        self.context_menu.add_command(label=tr("ctx_path"), command=self.copy_selected_filepath)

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
