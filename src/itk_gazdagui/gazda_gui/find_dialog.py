"""Okno hľadania (Ctrl+F) v zobrazenom JSON texte."""

import tkinter as tk
import ttkbootstrap as ttk

from . import fonts
from .i18n import tr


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

        self.lbl_status = ttk.Label(frame, text="", font=(fonts.UI_FONT_FAMILY, 9, "italic"))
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
