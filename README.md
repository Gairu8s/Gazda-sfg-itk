# itk-gazdagui

**Gazda GUI – File Viewer & Tools**

Desktopová aplikácia na správu, inšpekciu a vizualizáciu testovacích dát modulov (I-V, Module Recovery, HV stability) s prepojením na ITk databázu (`itkdb`). Rozhranie je postavené na `ttkbootstrap`, grafy sa kreslia cez `matplotlib` a business logika je oddelená v externých moduloch, ktoré sa dajú upravovať bez prekompilovania aplikácie.

---

## Obsah

- [Hlavné funkcie](#hlavné-funkcie)
- [Zoznam použitých modulov](#zoznam-použitých-modulov)
- [Inštalácia](#inštalácia)
- [Spustenie](#spustenie)
- [Ako sa tvoria grafy](#ako-sa-tvoria-grafy)
- [Štruktúra projektu](#štruktúra-projektu)
- [Externé moduly](#externé-moduly)
- [Nastavenia](#nastavenia)
- [Zostavenie do .exe](#zostavenie-do-exe)
- [Zmeny](#zmeny)
- [Licencia](#licencia)

---

## Hlavné funkcie

### 📄 Json inspector
- Načítanie a prehľadné zobrazenie JSON súboru s testom (ID testu, dátum, výsledok PASSED/FAILED, SN modulu, VBD, metóda a trvanie recovery, parametre HV stability).
- Výber sekcie (súhrn, celý JSON, Overall, ľubovoľná trieda) a vyhľadávanie v texte cez `Ctrl+F`.
- Graf z jedného súboru: I-V charakteristika s vyznačeným VBD alebo HV stability graf.

### 📁 Hromadná kontrola
- Prehľadanie priečinka s JSON súbormi a zoskupenie podľa SN modulu.
- Vyhľadávanie, filtrovanie (všetky / iba prešlé / iba zlyhané, len Module Recovery, len HvStability) a zoradenie.
- Výber súborov pomocou checkboxov (`☑` označené, `☒` označená časť modulu, `☐` neoznačené). Rozbalené moduly zostávajú rozbalené aj po zmene výberu.
- Porovnávací graf viacerých meraní naraz:
  - I-V krivky s vyznačeným VBD pre každé meranie,
  - **Module Recovery** a **HV stability** sa zobrazia v legende podľa dátumu a medzi susednými meraniami sa nakreslí šípka s posunom VBD,
  - HV stability graf (prúd v čase) sa zobrazí buď spolu s I-V grafom v jednom okne (`subplot_mosaic`), alebo v samostatnom okne,
  - samostatné spájanie bodov pre I-V a pre HV stability graf.

### ⚙️ Funkcie & ITkDB
- Prihlásenie do ITk databázy pomocou Access Code 1 a Access Code 2.
- Dynamické načítanie funkcií zo súboru `funkcie.py` za chodu, vlastné argumenty a indikátor priebehu.

### 🔍 Class Inspector
- Prehľad tried z `modulegazda.py` (dokumentácia, dedičnosť, metódy, atribúty).

### 🔧 Nastavenia
- Jazyk rozhrania (slovenčina / angličtina), tmavý / svetlý režim.
- Priečinok s dátami a priečinok pre uložené grafy.
- Voľba zobrazenia popisov v legende grafu (SN, dátum, stav, VBD).

---

## Zoznam použitých modulov

### Externé knižnice (treba nainštalovať)

| Knižnica | Na čo sa používa |
|---|---|
| [`ttkbootstrap`](https://github.com/israel-dryer/ttkbootstrap) | Moderné témy a widgety nad Tkinter (tmavý / svetlý režim) |
| [`matplotlib`](https://matplotlib.org/) | Kreslenie I-V a HV stability grafov, ukladanie obrázkov |
| [`itkdb`](https://gitlab.cern.ch/atlas-itk/sw/db/itkdb) | Komunikácia s ITk databázou (prihlásenie, sťahovanie testov) |

### Štandardná knižnica Pythonu (netreba inštalovať)

| Modul | Na čo sa používa |
|---|---|
| `tkinter` (`messagebox`, `filedialog`, `font`) | Základ grafického rozhrania, dialógy, fonty |
| `json` | Čítanie JSON testov a ukladanie nastavení |
| `os`, `sys` | Cesty k súborom, priečinky, detekcia platformy a `.exe` |
| `datetime` | Spracovanie a zoradenie dátumov testov |
| `inspect` | Zoznam funkcií a tried pre záložky Funkcie a Class Inspector |
| `importlib` | Dynamické načítanie `funkcie.py` a `modulegazda.py` |
| `threading` | Spúšťanie funkcií na pozadí, aby GUI nezamrzlo |
| `argparse` | Objekt argumentov predávaný spúšťaným funkciám |
| `subprocess` | Otvorenie priečinka v systéme, zisťovanie fontov (`fc-list`) |
| `webbrowser` | Otvorenie odkazov zo záložky About |

> **Linux:** Tkinter sa často inštaluje samostatne, napr. `sudo apt install python3-tk`.

---

## Inštalácia

Vyžaduje Python 3.13 alebo novší (podľa `pyproject.toml`).

```bash
git clone <URL-repozitára>
cd itk-gazdagui

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

## Spustenie

```bash
python src/itk_gazdagui/GUI.py
```

Pri prvom spustení sa vytvoria priečinky `data/` a `graphs/` a súbor `settings.json`. Funkcie, ktoré komunikujú s ITk databázou, vyžadujú platné prístupové kódy zadávané v záložke **Funkcie**.

---

## Ako sa tvoria grafy

- **Záporné hodnoty:** napätie, prúd (`CURRENT`, `PS_CURRENT`), VBD aj prúdy HV stability sa berú ako absolútne hodnoty, takže záporný prúd sa zobrazí v kladnej časti grafu.
- **CURRENT / CURRENT_RMS:** tieto dva prepínače platia len pre HV stability graf.
- **Ukladanie:** tlačidlo uloženia v lište grafu otvorí priečinok `graphs/` a predvyplní názov `SN.png`. Ak súbor existuje, použije sa `SN-01.png`, `SN-02.png` atď. Pri grafe viacerých modulov sa SN spoja podčiarkovníkom.
- **Udalosti v I-V grafe:** Module Recovery aj HV stability sa riadia rovnakým pravidlom – hľadá sa najbližšie VBD pred a po udalosti. Pri nulovom posune sa šípka nekreslí a v legende pribudne „Posun: 0V“.

---

## Štruktúra projektu

```text
itk-gazdagui/
├── .github/workflows/build.yml   # automatické zostavenie pre Windows a Linux
├── pyproject.toml                # metadáta projektu a závislosti (uv)
├── requirements.txt              # zoznam externých knižníc
├── uv.lock
└── src/itk_gazdagui/
    ├── GUI.py                    # Hlavné grafické rozhranie (Tkinter / ttkbootstrap)
    ├── funkcie.py                # Voľne upraviteľné funkcie a komunikácia s ITk
    ├── modulegazda.py            # Dátové triedy (dataclasses) pre záznamy testov
    ├── build.py                  # Zostavenie do spustiteľného programu (PyInstaller)
    ├── ikona.ico                 # Ikona aplikácie
    ├── settings.json             # Nastavenia používateľa (vzniká automaticky)
    ├── data/                     # Dáta (JSON súbory), vzniká automaticky
    │   └── module_jsons/         # Sem funkcie.py ukladá stiahnuté testy z ITk
    └── graphs/                   # Predvolený priečinok pre uložené grafy
```

## Externé moduly

### `modulegazda.py` – dátové modely
Objektová reprezentácia JSON dát z ITk databázy cez `@dataclass`:
- `TestRecordDataClass` – kompletný záznam o teste,
- pomocné triedy `TestType`, `Institution`, `User`, `Property`, `Result`, `SysInfo`,
- metódy ako `from_dict()` na prevod slovníkov na typované objekty.

### `funkcie.py` – logika a komunikácia s ITk
- `get_components(c, verbose)` – prejde komponenty v dávke, nájde ich testovacie behy (`ATLAS18_RECOVERY`, `MODULE_IV_PS_V1`, `MODULE_IV_PS_BONDED`, `MODULE_IV_AMAC`) a uloží ich ako JSON do `data/module_jsons/`,
- `get_testdata(c, testID)` – stiahne detail testu (`testRun`) vrátane ošetrenia chýb oprávnení a pripojenia,
- `get_cdata(line, fields)` – spracuje riadky oddelené čiarkami na slovníky.

> `funkcie.py` sa načítava za chodu. Po úprave stačí v záložke Funkcie znovu načítať funkcie, prekompilovanie nie je potrebné.

---

## Nastavenia

Ukladajú sa do `settings.json` vedľa `GUI.py`:

| Kľúč | Význam | Predvolene |
|---|---|---|
| `language` | `sk` alebo `en` | `sk` |
| `dark_mode` | tmavý režim | `true` |
| `data_folder` | priečinok s JSON súbormi | `data/` |
| `graphs_folder` | priečinok pre grafy | `graphs/` |
| `show_label_options` | zobraziť prepínače popisov grafu | `false` |

## Zostavenie do .exe

Program sa zostavuje pomocou PyInstalleru **na cieľovom systéme** (Windows `.exe` sa zostaví na Windowse, Linux binárka na Linuxe, krížová kompilácia nie je možná).

```bash
pip install -r requirements.txt pyinstaller
python src/itk_gazdagui/build.py            # bez konzoly
python src/itk_gazdagui/build.py --debug    # s konzolou, vhodné pri hľadaní chýb
```

Výsledok je v priečinku `dist/`:

```text
dist/
├── GazdaGUI(.exe)    # spustiteľný program
├── funkcie.py        # načítava sa za chodu, dá sa upravovať bez nového zostavenia
├── modulegazda.py    # to isté
└── data/             # predvolený priečinok pre JSON súbory
```

Poznámky:
- Súbory `funkcie.py` a `modulegazda.py` musia zostať vedľa programu. `settings.json` a priečinky `data/` a `graphs/` vznikajú tiež vedľa programu.
- Knižnice, ktoré importuje `funkcie.py` alebo `modulegazda.py`, skript `build.py` zistí sám a pribalí ich do programu. Ak do `funkcie.py` neskôr pridáte novú knižnicu, treba program zostaviť znova.
- Zostavujte vo čistom virtuálnom prostredí (len `requirements.txt` a `pyinstaller`), aby program nebol zbytočne veľký.
- Linux: pred zostavením nainštalujte Tkinter (`sudo apt install python3-tk`). Binárka pobeží na distribúciách s rovnakou alebo novšou verziou glibc, preto ju zostavujte na staršom systéme (CI používa Ubuntu 22.04). Prvýkrát treba dať právo na spustenie: `chmod +x GazdaGUI`.
- Windows: ikona `ikona.ico` sa použije automaticky, ak leží vedľa `build.py`.
- Zostavenie pre oba systémy naraz zabezpečuje workflow `.github/workflows/build.yml`: po pushi do `main` (alebo tagu `v*`) vzniknú v záložke Actions dva artefakty, `GazdaGUI-Windows` a `GazdaGUI-Linux`.

---

## Zmeny

Podrobnejší zoznam zmien odporúčame viesť v súbore `CHANGELOG.md`. Posledné väčšie úpravy:

- HV stability sa zobrazuje v I-V grafe ako udalosť (legenda + posun VBD), rovnako ako Module Recovery.
- Prepínač medzi jedným oknom (`subplot_mosaic`) a dvoma samostatnými grafmi.
- Samostatné spájanie bodov pre I-V a HV stability.
- Ukladanie grafov pod názvom `SN.png` s číslovaním duplicít.
- Záporné hodnoty z `results` sa zobrazujú v absolútnej hodnote.
- Checkboxy v hromadnej kontrole už nezbaľujú rozbalené moduly.

## Licencia

Licencia zatiaľ nie je určená. Pred zverejnením pridajte súbor `LICENSE` (napr. MIT, Apache-2.0 alebo licenciu podľa pravidiel vašej organizácie) a doplňte ju sem.
