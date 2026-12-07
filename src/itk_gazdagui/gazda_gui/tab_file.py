"""Záložka „Json inspector“ (jeden súbor)."""

import json
import os
import tkinter as tk
import ttkbootstrap as ttk
from tkinter import filedialog
from tkinter import messagebox

from . import fonts
from .paths import BASE_DIR
from .i18n import tr
from .data_utils import OVERALL_KEYS, clean_date_str, extract_serial_number
from .extractors import extract_hv_stability_data, extract_iv_data_from_results, is_hv_stability_record


# Záložka „Json inspector“ (jeden súbor).
class FileTabMixin:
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
            font=(fonts.UI_FONT_FAMILY, 10, "bold"),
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
