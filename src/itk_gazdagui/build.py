"""
Zostavenie Gazda GUI do jedného spustiteľného súboru (Windows: .exe, Linux: binárka).

Použitie (spustite na cieľovom systéme, PyInstaller nevie krížovo kompilovať):
    pip install -r requirements.txt pyinstaller
    python build.py            # bez konzoly
    python build.py --debug    # s konzolou (výpisy chýb)

Spúšťajte ho Pythonom z virtuálneho prostredia projektu (napr. .venv/bin/python build.py),
inak sa použije systémový Python bez PyInstalleru.

Výsledok je v priečinku dist/:
    GazdaGUI(.exe)   spustiteľný program
    funkcie.py       načítava sa za chodu vedľa programu, dá sa upravovať
    modulegazda.py   načítava sa za chodu vedľa programu, dá sa upravovať
    data/            predvolený priečinok pre JSON súbory
"""
import ast
import importlib.util
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
# Windows konzola (cp1252) nevie vypísať niektoré slovenské znaky (napr. ť).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
APP_NAME = "GazdaGUI"
MAIN_SCRIPT = "GUI.py"
EXTERNAL_MODULES = ["funkcie.py", "modulegazda.py"]   # načítavajú sa za chodu zo súboru
ICON = "ikona.ico"                                    # použije sa len na Windows
ALWAYS_COLLECT = ["ttkbootstrap", "itkdb"]            # balíky s dátovými súbormi (témy, certifikáty...)
ALWAYS_HIDDEN = [
    "PIL._tkinter_finder",                    # Pillow <-> Tkinter (ttkbootstrap kreslí ikony), PyInstaller ho sám nenájde
    "PIL.ImageTk",
    "matplotlib.backends.backend_tkagg",      # grafy sa vždy kreslia cez Tk (nie Qt/GTK)
]


# Vráti názvy knižníc, ktoré importuje externý skript (PyInstaller ich inak nevidí,
# lebo sa skript načítava až za chodu).
def imports_of(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module)
    return names


# Z importov nechá len nainštalované knižnice tretích strán (nie štandardnú knižnicu a nie vlastné moduly).
def third_party_hidden_imports():
    stdlib = getattr(sys, "stdlib_module_names", set())
    local = {os.path.splitext(m)[0] for m in EXTERNAL_MODULES} | {"GUI"}
    result = set()
    for module_file in EXTERNAL_MODULES:
        path = os.path.join(ROOT, module_file)
        if not os.path.exists(path):
            continue
        for name in imports_of(path):
            top = name.split(".")[0]
            if top in stdlib or top in local:
                continue
            try:
                if importlib.util.find_spec(top) is not None:
                    result.add(name)
            except (ImportError, ValueError):
                pass
    return sorted(result)


# Zostaví program cez PyInstaller a skopíruje vedľa neho externé moduly.
def main():
    try:
        import PyInstaller
    except ImportError:
        sys.exit(
            "Chýba PyInstaller pre tento Python:\n"
            f"  {sys.executable}\n"
            "Spustite build.py Pythonom z .venv (.venv/bin/python build.py) "
            "alebo nainštalujte: uv pip install -r requirements.txt"
        )

    # Informácia o prostredí, v ktorom sa zostavuje (Tk 9.0 vs 8.6 mení vzhľad aplikácie).
    try:
        import tkinter
        tk_version = tkinter.TkVersion
    except ImportError:
        tk_version = "nedostupný (chýba tkinter)"
    print(f"Python {sys.version.split()[0]}, Tk {tk_version}, "
          f"PyInstaller {PyInstaller.__version__}")

    debug = "--debug" in sys.argv
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile",
        "--name", APP_NAME,
        "--console" if debug else "--noconsole",
        # .spec a pracovné súbory idú do build/, aby neznečisťovali zdrojový priečinok
        "--specpath", os.path.join(ROOT, "build", "spec"),
        "--workpath", os.path.join(ROOT, "build", "work"),
        "--distpath", os.path.join(ROOT, "dist"),
    ]

    if sys.platform.startswith("win") and os.path.exists(os.path.join(ROOT, ICON)):
        cmd += ["--icon", os.path.join(ROOT, ICON)]

    for pkg in ALWAYS_COLLECT:
        if importlib.util.find_spec(pkg) is not None:
            cmd += ["--collect-all", pkg]
        else:
            print(f"Upozornenie: balík {pkg} nie je nainštalovaný, nebude pribalený.")

    for name in ALWAYS_HIDDEN + third_party_hidden_imports():
        cmd += ["--hidden-import", name]

    cmd.append(os.path.join(ROOT, MAIN_SCRIPT))

    print("Spúšťam:", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=ROOT)

    dist = os.path.join(ROOT, "dist")
    for module_file in EXTERNAL_MODULES:
        src = os.path.join(ROOT, module_file)
        if os.path.exists(src):
            shutil.copy2(src, dist)
        else:
            print(f"Upozornenie: {module_file} sa nenašiel, nebude pribalený.")
    os.makedirs(os.path.join(dist, "data"), exist_ok=True)

    # Zo starších zostavení môže v dist/ ostať settings.json s cudzími cestami a témou.
    # Vznikne znova pri prvom spustení programu.
    stale = os.path.join(dist, "settings.json")
    if os.path.exists(stale):
        os.remove(stale)
        print("Odstránený starý dist/settings.json (vznikne znova pri prvom spustení).")

    print(f"\nHotovo. Program je v: {dist}")


if __name__ == "__main__":
    main()
