"""Základné cesty aplikácie (priečinok programu, predvolené priečinky)."""

import os
import sys


if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # modul je v balíku gazda_gui/, programový priečinok je o úroveň vyššie (vedľa GUI.py)
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


DEFAULT_JSON_FILE = ""


DEFAULT_DATA_FOLDER = os.path.join(BASE_DIR, "data")


DEFAULT_GRAPHS_FOLDER = os.path.join(os.path.dirname(DEFAULT_DATA_FOLDER), "graphs")
