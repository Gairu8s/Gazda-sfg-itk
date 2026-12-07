"""Záložka „Štatistika“: rozhranie, tabuľky, kontextové menu."""

import os
import tkinter as tk
import ttkbootstrap as ttk
from tkinter import messagebox

from . import fonts
from .settings import SETTINGS, save_settings
from .i18n import tr


# Záložka „Štatistika“: rozhranie, tabuľky, kontextové menu.
class StatsTabMixin:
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

        self.stats_summary_label = ttk.Label(self.tab_stats, text="", font=(fonts.UI_FONT_FAMILY, 10, "bold"))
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

    # Uloží ekvivalentné názvy metód a ignorované testy do settings.json a prepočíta štatistiku.
    def save_aliases_and_refresh(self):
        SETTINGS["method_aliases"] = self.stats_alias_text.get("1.0", "end-1c").strip()
        if hasattr(self, "stats_ignore_text"):
            SETTINGS["ignored_tests"] = self.stats_ignore_text.get("1.0", "end-1c").strip()
        save_settings(SETTINGS)
        self.refresh_stats()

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
