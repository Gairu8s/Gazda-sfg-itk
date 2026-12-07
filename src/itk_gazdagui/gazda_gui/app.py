"""Hlavné okno aplikácie Gazda GUI – skladá sa z mixinov (jedna záložka = jeden modul)."""

import os
import tkinter as tk
import ttkbootstrap as ttk

from .fonts import apply_unicode_font
from .paths import DEFAULT_JSON_FILE
from .settings import SETTINGS
from .i18n import tr
from .app_core import CoreMixin
from .tab_file import FileTabMixin
from .tab_file_graph import FileGraphMixin
from .tab_folder import FolderTabMixin
from .tab_folder_scan import FolderScanMixin
from .tab_folder_plots import FolderPlotsMixin
from .tab_stats import StatsTabMixin
from .tab_stats_compute import StatsComputeMixin
from .tab_stats_plot import StatsPlotMixin
from .tab_functions import FunctionsTabMixin
from .tab_class import ClassTabMixin
from .tab_about import AboutTabMixin
from .tab_settings import SettingsTabMixin


# Hlavné okno aplikácie (Json inspector, hromadná kontrola, funkcie, class inspector, nastavenia).
class GazdaAppGUI(
        CoreMixin,
        FileTabMixin,
        FileGraphMixin,
        FolderTabMixin,
        FolderScanMixin,
        FolderPlotsMixin,
        StatsTabMixin,
        StatsComputeMixin,
        StatsPlotMixin,
        FunctionsTabMixin,
        ClassTabMixin,
        AboutTabMixin,
        SettingsTabMixin,
        ttk.Window):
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
