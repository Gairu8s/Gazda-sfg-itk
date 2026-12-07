"""Gazda GUI – rozdelené do menších modulov (pozri app.py)."""
import matplotlib

# Grafy sa vždy kreslia cez Tk. Musí sa nastaviť skôr, než sa niekde importuje matplotlib.pyplot.
matplotlib.use("TkAgg")
