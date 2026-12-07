"""Záložka „Hromadná kontrola“ (priečinok): rozhranie, výber riadkov, kopírovanie."""

import os
import tkinter as tk
import ttkbootstrap as ttk
from tkinter import filedialog
from tkinter import messagebox

from . import fonts
from .paths import BASE_DIR
from .i18n import ORDER_KEYS, SORT_KEYS, STATUS_KEYS, tr


# Záložka „Hromadná kontrola“ (priečinok): rozhranie, výber riadkov, kopírovanie.
class FolderTabMixin:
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
            font=(fonts.UI_FONT_FAMILY, 10, "bold"),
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
