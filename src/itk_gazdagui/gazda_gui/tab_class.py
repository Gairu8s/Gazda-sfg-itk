"""Záložka „Class inspector“ (triedy z modulegazda.py)."""

import inspect
import tkinter as tk
import ttkbootstrap as ttk

from .external import mg
from .i18n import tr


# Záložka „Class inspector“ (triedy z modulegazda.py).
class ClassTabMixin:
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
