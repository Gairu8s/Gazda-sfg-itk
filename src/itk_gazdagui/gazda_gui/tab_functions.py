"""Záložka „Funkcie“: prihlásenie do ITk a spúšťanie funkcií z funkcie.py."""

import argparse
import ast
import contextlib
import inspect
import threading
import traceback
import tkinter as tk
import ttkbootstrap as ttk
from tkinter import messagebox

from . import external, fonts
from .external import login
from .i18n import tr
from .settings import SETTINGS


# Mená parametrov, ktoré GUI doplní funkcii samo (podľa mena parametra v jej signatúre).
FN_INJECTABLE = ("client", "verbose", "args", "bad_connection", "w_data", "data", "out_dir", "data_folder", "log")


# Náhrada za sys.stdout: všetko, čo funkcia vypíše (print), ide do výstupného poľa v záložke.
class _OutputWriter:
    def __init__(self, sink):
        self.sink = sink

    def write(self, s):
        if s:
            self.sink(s)
        return len(s)

    def flush(self):
        pass


# Záložka „Funkcie“: prihlásenie do ITk a spúšťanie funkcií z funkcie.py.
class FunctionsTabMixin:
    # Vytvorí záložku Funkcie (prihlásenie a spúšťanie funkcií z modulu 'funkcie').
    def setup_functions_tab(self):
        self.user_info_frame = ttk.LabelFrame(self.tab_functions, text=tr("user_frame"), padding=12)
        self.user_info_frame.pack(fill="x", padx=10, pady=10)

        user_info_inner = ttk.Frame(self.user_info_frame)
        user_info_inner.pack(fill="x", expand=True)

        self.lbl_logged_user = ttk.Label(user_info_inner, text="user: ", font=(fonts.UI_FONT_FAMILY, 11, "bold"))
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
        self.fn_args_var = tk.StringVar(value="")
        fn_args_entry = ttk.Entry(exec_frame, textvariable=self.fn_args_var, width=40)
        fn_args_entry.grid(row=1, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        ttk.Label(exec_frame, text=tr("fn_args_hint"), font=(fonts.UI_FONT_FAMILY, 8, "italic")).grid(row=2, column=1, columnspan=2, sticky="w", padx=5, pady=0)

        ttk.Label(exec_frame, text=tr("fn_desc_label")).grid(row=3, column=0, sticky="nw", padx=5, pady=5)

        desc_container = ttk.Frame(exec_frame)
        desc_container.grid(row=3, column=1, columnspan=2, sticky="nsew", padx=5, pady=5)

        self.fn_desc_text = tk.Text(desc_container, wrap="word", height=7)
        self.fn_desc_text.pack(side="left", fill="both", expand=True)

        fn_scroll = ttk.Scrollbar(desc_container, orient="vertical", command=self.fn_desc_text.yview)
        fn_scroll.pack(side="right", fill="y")
        self.fn_desc_text.config(yscrollcommand=fn_scroll.set)
        self.fn_desc_text.config(state="disabled")

        status_box = ttk.Frame(exec_frame)
        status_box.grid(row=4, column=1, columnspan=2, sticky="ew", padx=5, pady=5)

        self.fn_status_label = ttk.Label(status_box, text=tr("fn_ready"), font=(fonts.UI_FONT_FAMILY, 9, "bold"))
        self.fn_status_label.pack(side="left", padx=(0, 15))

        self.fn_progress = ttk.Progressbar(status_box, mode='indeterminate', length=220, bootstyle="success-striped")
        self.fn_progress.pack(side="left", padx=5)

        btn_box = ttk.Frame(exec_frame)
        btn_box.grid(row=5, column=1, columnspan=2, sticky="w", padx=5, pady=10)

        self.btn_exec = ttk.Button(btn_box, text=tr("fn_exec"), command=self.execute_selected_function, bootstyle="success")
        self.btn_exec.pack(side="left", padx=(0, 10))

        ttk.Button(btn_box, text=tr("fn_clear"), command=self.clear_function_output, bootstyle="secondary-outline").pack(side="left")

        ttk.Label(exec_frame, text=tr("fn_output_label")).grid(row=6, column=0, sticky="nw", padx=5, pady=5)

        out_container = ttk.Frame(exec_frame)
        out_container.grid(row=6, column=1, columnspan=2, sticky="nsew", padx=5, pady=5)

        self.fn_output_text = tk.Text(out_container, wrap="word", height=8)
        self.fn_output_text.pack(side="left", fill="both", expand=True)

        out_scroll = ttk.Scrollbar(out_container, orient="vertical", command=self.fn_output_text.yview)
        out_scroll.pack(side="right", fill="y")
        self.fn_output_text.config(yscrollcommand=out_scroll.set)
        self.fn_output_text.config(state="disabled")

        exec_frame.columnconfigure(1, weight=1)
        exec_frame.rowconfigure(3, weight=1)
        exec_frame.rowconfigure(6, weight=1)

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
            fn_module = external.reload_fn_module()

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
                if obj.__module__ == fn_module.__name__ and not name.startswith("_"):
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
        self.fn_desc_text.insert(tk.END, "\n\n" + self._describe_function_params(fn_obj))
        self.fn_desc_text.config(state="disabled")

    # Rozdelí parametre funkcie na tie, ktoré doplní GUI (podľa mena), a tie, ktoré zadá používateľ.
    def _split_function_params(self, fn_obj):
        auto, manual = [], []
        for p in inspect.signature(fn_obj).parameters.values():
            if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
                continue
            (auto if p.name in FN_INJECTABLE else manual).append(p)
        return auto, manual

    # Textový prehľad parametrov funkcie (zobrazí sa v popise).
    def _describe_function_params(self, fn_obj):
        try:
            auto, manual = self._split_function_params(fn_obj)
        except (TypeError, ValueError):
            return ""
        lines = [tr("fn_params_title")]
        if auto:
            lines.append(tr("fn_params_auto", names=", ".join(p.name for p in auto)))
        if manual:
            names = ", ".join(p.name if p.default is p.empty else f"{p.name}={p.default!r}" for p in manual)
            lines.append(tr("fn_params_manual", names=names))
        if not auto and not manual:
            lines.append(tr("fn_params_none"))
        return "\n".join(lines)

    # Hodnoty, ktoré GUI dopĺňa do parametrov funkcie podľa ich mena.
    def _injectable_values(self, log):
        return {
            "client": self.client_instance,
            "verbose": True,
            "args": argparse.Namespace(verbose=True),
            "bad_connection": self.bad_connection,
            "w_data": self.w_data,
            "data": self.current_json_data,
            "out_dir": SETTINGS["data_folder"],
            "data_folder": SETTINGS["data_folder"],
            "log": log,
        }

    # Spracuje text z poľa s argumentmi (zoznam čiarkou; zoznamy a slovníky sú povolené).
    def _parse_function_args(self, raw, eval_context):
        raw = raw.strip()
        if not raw:
            return []
        try:
            return list(ast.literal_eval("(" + raw + ",)"))
        except Exception:
            pass
        values = []
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            try:
                values.append(eval(part, {"__builtins__": {}}, eval_context))
            except Exception:
                values.append(part)
        return values

    # Pripíše text do výstupného poľa (bezpečné volať aj z vlákna funkcie).
    def _fn_output_append(self, text):
        self.after(0, lambda t=text: self._fn_output_write(t))

    # Zapíše text na koniec výstupného poľa (len z hlavného vlákna).
    def _fn_output_write(self, text):
        self.fn_output_text.config(state="normal")
        self.fn_output_text.insert(tk.END, text)
        self.fn_output_text.see(tk.END)
        self.fn_output_text.config(state="disabled")

    # Vymaže výstupné pole.
    def clear_function_output(self):
        self.fn_output_text.config(state="normal")
        self.fn_output_text.delete("1.0", tk.END)
        self.fn_output_text.config(state="disabled")

    # Spustí vybranú funkciu v samostatnom vlákne; client, w_data, out_dir... doplní podľa mien parametrov.
    def execute_selected_function(self):
        fn_name = self.selected_fn_var.get()
        if not fn_name or fn_name not in self.loaded_functions:
            messagebox.showwarning(tr("warn_title"), tr("msg_pick_fn"))
            return

        fn_module = external.fn_module
        if fn_module is not None:
            setattr(fn_module, "client", self.client_instance)
            setattr(fn_module, "bad_connection", self.bad_connection)
            setattr(fn_module, "w_data", self.w_data)

        fn_obj = self.loaded_functions[fn_name]
        log = lambda msg="": self._fn_output_append(str(msg) + "\n")
        injectable = self._injectable_values(log)
        auto, manual = self._split_function_params(fn_obj)

        values = self._parse_function_args(self.fn_args_var.get(), dict(injectable))
        if len(values) > len(manual):
            messagebox.showwarning(tr("warn_title"), tr("fn_too_many_args", n=len(manual)))
            return
        kwargs = {p.name: injectable[p.name] for p in auto}
        kwargs.update({p.name: v for p, v in zip(manual, values)})
        missing = [p.name for p in manual[len(values):] if p.default is p.empty]
        if missing:
            messagebox.showwarning(tr("warn_title"), tr("fn_missing_args", names=", ".join(missing)))
            return

        self.btn_exec.config(state="disabled")
        self.fn_status_label.config(text=tr("fn_running"), bootstyle="warning")
        self.fn_progress.start(10)
        self._fn_output_write(f"\u25b6 {fn_name}\n")

        # Zavolá funkciu na pozadí (print aj log idú do výstupného poľa) a výsledok odovzdá GUI vláknu.
        def run_in_thread():
            writer = _OutputWriter(self._fn_output_append)
            try:
                with contextlib.redirect_stdout(writer), contextlib.redirect_stderr(writer):
                    result = fn_obj(**kwargs)
                self.after(0, lambda r=result: self.on_function_success(fn_name, r))
            except Exception as e:
                tb = traceback.format_exc()
                self.after(0, lambda err=e, t=tb: self.on_function_error(fn_name, err, t))

        threading.Thread(target=run_in_thread, daemon=True).start()

    # Po úspešnom behu funkcie zastaví indikátor a zobrazí výsledok.
    def on_function_success(self, fn_name, result):
        self.fn_progress.stop()
        self.btn_exec.config(state="normal")
        self.fn_status_label.config(text=tr("fn_done"), bootstyle="success")
        self._fn_output_write(tr("fn_success_msg", fn=fn_name, r=result) + "\n\n")

    # Po chybe funkcie zastaví indikátor a zobrazí chybové hlásenie.
    def on_function_error(self, fn_name, error, tb=None):
        self.fn_progress.stop()
        self.btn_exec.config(state="normal")
        self.fn_status_label.config(text=tr("fn_error"), bootstyle="danger")
        if tb:
            self._fn_output_write(tb + "\n")
        messagebox.showerror(tr("err_title"), tr("err_fn_exec", fn=fn_name, e=error))
