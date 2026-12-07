"""Výber a nastavenie písma s podporou slovenskej diakritiky."""

import os
import subprocess
import tkinter as tk
import tkinter.font as tkfont
import ttkbootstrap as ttk


UI_FONT_FAMILY = "TkDefaultFont"


# Binárka z PyInstalleru prepisuje LD_LIBRARY_PATH, čo rozbíja systémové programy.
def _clean_env():
    env = dict(os.environ)
    if "LD_LIBRARY_PATH_ORIG" in env:
        env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
    else:
        env.pop("LD_LIBRARY_PATH", None)
    return env


# Zistí cez fontconfig (fc-list), ktoré fonty podporujú slovenčinu.
def _fonts_supporting_slovak():
    """Vráti množinu rodín fontov, ktoré podľa fontconfigu podporujú slovenčinu."""
    try:
        out = subprocess.run(["fc-list", ":lang=sk", "family"], capture_output=True,
                             text=True, timeout=5, env=_clean_env()).stdout
    except Exception:
        return set()
    fams = set()
    for line in out.splitlines():
        for part in line.split(","):
            part = part.strip()
            if part:
                fams.add(part)
    return fams


# Nastaví pre celé GUI font s podporou slovenskej diakritiky (vrátane fixného fontu).
def apply_unicode_font(root, size=10):
    """Nastaví font s plnou podporou diakritiky (č, ť, ž, ľ, š...) pre všetky widgety."""
    global UI_FONT_FAMILY
    available = set(tkfont.families(root))
    sk_fonts = _fonts_supporting_slovak() & available

    preferred = ("DejaVu Sans", "Noto Sans", "Liberation Sans", "Ubuntu", "Cantarell",
                 "Open Sans", "Roboto", "Segoe UI", "Arial", "Helvetica")
    family = next((f for f in preferred if f in sk_fonts), None)
    if family is None:
        cands = sorted(f for f in sk_fonts
                       if "mono" not in f.lower() and "code" not in f.lower()
                       and not f.startswith("@"))
        family = cands[0] if cands else None
    if family is None:
        family = next((f for f in preferred if f in available), None)
    if family is None:
        family = tkfont.nametofont("TkDefaultFont").actual("family")
    UI_FONT_FAMILY = family

    mono = next((f for f in ("DejaVu Sans Mono", "Noto Sans Mono", "Liberation Mono")
                 if f in available), family)

    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                 "TkCaptionFont", "TkTooltipFont", "TkIconFont", "TkSmallCaptionFont"):
        try:
            tkfont.nametofont(name).configure(family=family, size=size)
        except tk.TclError:
            pass
    try:
        tkfont.nametofont("TkFixedFont").configure(family=mono, size=size)
    except tk.TclError:
        pass
    try:
        root.option_add("*Font", (family, size))
        style = ttk.Style()
        style.configure(".", font=(family, size))
        for st in ("TLabel", "TButton", "TEntry", "TCombobox", "TCheckbutton",
                   "TRadiobutton", "TNotebook.Tab", "Treeview", "Treeview.Heading",
                   "TLabelframe.Label", "TMenubutton", "Toolbutton"):
            style.configure(st, font=(family, size))
    except Exception:
        pass
    return family
