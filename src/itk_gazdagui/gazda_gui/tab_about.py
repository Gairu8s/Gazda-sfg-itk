"""Záložka „O programe“."""

import tkinter as tk
import ttkbootstrap as ttk
import webbrowser

from . import fonts
from .i18n import tr


# Záložka „O programe“.
class AboutTabMixin:
    # Vytvorí záložku About.
    def setup_about_tab(self):
        main_frame = ttk.LabelFrame(self.tab_about, text=tr("about_frame"), padding=10)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        text_container = ttk.Frame(main_frame)
        text_container.pack(fill="both", expand=True)

        self.about_text = tk.Text(text_container, wrap="word", font=(fonts.UI_FONT_FAMILY, 10))
        self.about_text.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(text_container, orient="vertical", command=self.about_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.about_text.config(yscrollcommand=scrollbar.set)

        self.about_text.tag_bind("git_link", "<Button-1>", self._on_about_link_click)
        self.about_text.tag_bind("git_link", "<Enter>", lambda e: self.about_text.config(cursor="hand2"))
        self.about_text.tag_bind("git_link", "<Leave>", lambda e: self.about_text.config(cursor=""))

        self.fill_about_text()

    # Otvorí v prehliadači odkaz, na ktorý sa kliklo v texte About.
    def _on_about_link_click(self, event):
        idx = self.about_text.index(f"@{event.x},{event.y}")
        ranges = self.about_text.tag_ranges("git_link")
        for i in range(0, len(ranges), 2):
            start, end = ranges[i], ranges[i + 1]
            if self.about_text.compare(start, "<=", idx) and self.about_text.compare(idx, "<", end):
                url = self.about_text.get(start, end).strip()
                if url:
                    webbrowser.open(url)
                break

    # Naplní záložku About textom v aktuálnom jazyku.
    def fill_about_text(self):
        self.about_text.config(state="normal")
        self.about_text.delete("1.0", tk.END)
        content = tr("about_text")
        self.about_text.insert(tk.END, content)

        for prefix in ("https://", "http://"):
            start_pos = "1.0"
            while True:
                pos = self.about_text.search(prefix, start_pos, stopindex=tk.END)
                if not pos:
                    break
                line_end = self.about_text.index(f"{pos} lineend")
                line_text = self.about_text.get(pos, line_end)
                url = line_text.split()[0].rstrip(".,;:)")
                end_pos = f"{pos}+{len(url)}c"
                self.about_text.tag_add("git_link", pos, end_pos)
                start_pos = end_pos

        self.apply_theme_colors()
        self.about_text.config(state="disabled")
