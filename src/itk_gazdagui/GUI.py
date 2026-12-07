"""Gazda GUI – spúšťací súbor. Samotný kód je v balíku gazda_gui/ (každá záložka má vlastný modul)."""
from gazda_gui.app import GazdaAppGUI


if __name__ == "__main__":
    app = GazdaAppGUI()
    app.mainloop()
