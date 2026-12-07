# itk-gazdagui

**Gazda GUI – File Viewer & Tools**

Desktopová aplikácia na správu, inšpekciu a vizualizáciu testovacích dát modulov (I-V, Module Recovery, HV stability) s prepojením na ITk databázu (`itkdb`). Rozhranie je postavené na `ttkbootstrap`, grafy sa kreslia cez `matplotlib`. Funkcie pre prácu s databázou a dátami sú v externom súbore `funkcie.py`, ktorý sa dá upravovať bez nového zostavenia aplikácie.

> ⚠️ **Pred použitím výsledkov vo vedeckej práci si prečítajte [Upozornenia a známe obmedzenia](#upozornenia-a-známe-obmedzenia).** Niektoré zobrazenia a štatistiky nie sú „surové“ dáta a pár vecí je zatiaľ neopravených.

---

## Obsah

- [Hlavné funkcie](#hlavné-funkcie)
- [Upozornenia a známe obmedzenia](#upozornenia-a-známe-obmedzenia)
- [Zoznam použitých modulov](#zoznam-použitých-modulov)
- [Inštalácia](#inštalácia)
- [Spustenie](#spustenie)
- [Ako sa tvoria grafy](#ako-sa-tvoria-grafy)
- [Štruktúra projektu](#štruktúra-projektu)
- [Externé moduly](#externé-moduly)
- [Písanie vlastných funkcií](#písanie-vlastných-funkcií)
- [Nastavenia](#nastavenia)
- [Zostavenie do .exe](#zostavenie-do-exe)
- [Zmeny](#zmeny)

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

### 📊 Štatistika
- Prehľad metód (zásahov) a toho, ako sa zmenil výsledok testu pred a po nich (zlepšilo / zostalo / zhoršilo / stále zlyháva / neznáme).
- Zlučovanie názvov metód (aliasy), ignorované testy, graf metrík. Odhad úspešnosti používa dolnú hranicu Wilsonovho intervalu (`modulegazda.py`, parametre v Nastaveniach).
- Výsledky vždy čítajte spolu s upozorneniami nižšie.

### ⚙️ Funkcie & ITkDB
- Prihlásenie do ITk databázy pomocou Access Code 1 a Access Code 2.
- Dynamické načítanie funkcií zo súboru `funkcie.py` za chodu. GUI samo doplní parametre ako `client` alebo priečinok s dátami, zvyšné argumenty zadáte ručne.
- **Výstupné pole:** všetko, čo funkcia vypíše (`print` / `log`), jej výsledok aj chyby (s detailom) sa zobrazí priamo v záložke.
- Zabudované funkcie: sťahovanie testov z ITk (`get_components`), kompresia HV stability súborov (`compress_hvstability`) a mazanie skomprimovaných súborov (`del_comp`).

### 🔍 Class Inspector
- Prehľad tried z `modulegazda.py` (dokumentácia, dedičnosť, metódy, atribúty).

### 🔧 Nastavenia
- Jazyk rozhrania (slovenčina / angličtina), tmavý / svetlý režim.
- Priečinok s dátami a priečinok pre uložené grafy.
- Voľba zobrazenia popisov v legende grafu (SN, dátum, stav, VBD).
- Parametre odhadu úspešnosti (štatistika), aliasy metód, ignorované testy.

---

## Upozornenia a známe obmedzenia

Aplikácia **nikdy nemení vaše zdrojové JSON súbory** (zapisuje len `settings.json` a obrázky grafov). Napriek tomu sa zobrazené hodnoty a štatistiky môžu líšiť od surových dát a niektoré veci sú zatiaľ neopravené. Projekt zatiaľ nemá automatické testy, preto dôležité čísla overte ručne.

### 1. Veci, ktoré môžu skresliť výsledky (neopravené)

1. **Skomprimované súbory sa v štatistike počítajú dvakrát.** Hromadná kontrola načíta všetky `*.json`, vrátane `*-comp.json`, a štatistika ich nepreskakuje. Každý skomprimovaný HV test sa tak započíta ako ďalší zásah s rovnakým dátumom (ovplyvní počty HV testov aj úspešnosť metódy „HV stability“).
   **Čo robiť:** pred vyhodnotením štatistiky skomprimované súbory zmažte funkciou `del_comp` (alebo ich dajte do iného priečinka).
2. **Neplatné hodnoty môžu posunúť body.**
   - HV stability: neplatné hodnoty prúdu (`None`, text) sa zahodia, ale časová os sa tvorí z pôvodného počtu bodov, takže body za výpadkom sú na zlom čase.
   - I-V krivka: neplatné napätia sa zahodia, neplatné prúdy sa nahradia `NaN`, takže páry napätie–prúd sa rozídu.

   Týka sa to len súborov, v ktorých sa takéto hodnoty nachádzajú. Ak ich podozrievate, skontrolujte surový JSON.
3. **Štatistika úspešnosti ukazuje pozorovanú zhodu, nie dokázaný účinok metódy.**
   - „Úspešnosť“ počíta aj prípady, keď modul prešiel pred aj po zásahu (zásah nemusel nič zmeniť). Zmysluplnejší ukazovateľ je „pomohlo“ (zlepšilo / (zlepšilo + stále zlyháva)).
   - Farba riadku sa určuje zo surového percenta bez ohľadu na počet vyhodnotených zásahov (jeden zásah a 100 % je zelený).
   - Ak je medzi dvoma testami viac zásahov, každý dostane rovnaký výsledok.
   - Neexistuje kontrolná skupina. Moduly, ktoré zlyhali, sa často zlepšia aj bez zásahu (regresia k priemeru). Ako „pred“ a „po“ sa môžu porovnať aj rôzne typy testov.
   - Príznak PASSED/FAILED sa preberá z databázy, aplikácia ho neprepočítava.

### 2. Transformácie dát pri zobrazení

- **Absolútne hodnoty:** napätie, prúd (`CURRENT`, `PS_CURRENT`, prúdy HV stability) aj VBD sa v grafoch zobrazujú v absolútnej hodnote. Záporný prúd sa zobrazí v kladnej časti.
- **Prepočet jednotiek:** `PS_CURRENT` sa vynásobí 1000, ak jeho názov obsahuje `[uA]` (µA → nA). Prepočet sa riadi len textom názvu.
- **VBD** s absolútnou hodnotou nad 1e6 sa potichu zahodí.
- **Čas pri HV stability** sa počíta ako poradie bodu × `MEASUREMENT_INTERVAL`. Pole `timestamp` sa na kreslenie nepoužíva, preto sa pauzy v meraní v grafe neprejavia.
- **Posun VBD** pri udalostiach sa počíta z najbližšej I-V krivky pred a po udalosti, bez ohľadu na typ testu, z ktorého krivka pochádza.

### 3. Skomprimované súbory (`*-comp.json`) nie sú namerané dáta

Funkcia `compress_hvstability` robí priemer z každých `q` bodov (pre `AMAC_CURRENT_RANGE` najčastejšiu hodnotu). Pôvodný súbor sa nemení, výsledok sa uloží ako nový `*-comp.json`.

- Priemerovanie vyhladí špičky a výboje. Na posudzovanie stability používajte originály.
- Časy komprimovaných bodov sú rovnomerne vybrané z pôvodného rozsahu, nie stredy blokov. Preto presne nesedia s priemermi.
- `CURRENT_RMS` sa priemeruje obyčajným priemerom (nie kvadraticky), čo ho mierne podhodnotí.
- Komprimujú sa len série zo zoznamu `SERIES_KEYS` vo `funkcie.py`. Iné série v súbore ostanú plnej dĺžky.
- **Posun času o 1 s je len pomôcka na zobrazenie** (aby sa komprimovaná krivka nekryla s originálom v grafe). Zapisuje sa do `timestamp` a do property `COMP_TIME_OFFSET` a GUI ho pripočíta k osi X. Nepoužívajte ho na analýzu, vo výsledkoch ho uveďte alebo vypnite (`time_shift=0`).
- Ak majú súbory `properties` ako zoznam `{code, name, value}`, interval sa nenájde a neprenásobí. Dá sa to poznať podľa hlásenia „POZOR: kľúč pre measure interval sa nenašiel“.
- `compress_hvstability` najprv zmaže staré `*-comp.json` v spracúvanom priečinku (pri jednom súbore len jeho vlastný) a vytvorí ich nanovo.

### 4. Sťahovanie z ITk databázy

- Pri zakázanom prístupe (`Forbidden`) funkcia skončí s chybou a čiastočne stiahnuté dáta ostanú v priečinku. Pred opakovaním skontrolujte, či sa nestiahli neúplné sady.
- Komponent, pre ktorý sa nenašli testovacie behy, sa preskočí (je to v súhrne aj vo výstupe).
- Predvolená dávka `get_components` je pevne zadaná v `funkcie.py` (parameter `batch_id`). Overte, že sťahujete správnu dávku.
- Ukladajú sa len typy testov z `WANTED_TESTS`.

### 5. Súkromie a bezpečnosť

- Do repozitára nedávajte `settings.json`, priečinky `data/` a `graphs/` ani žiadne prístupové kódy. JSON z databázy môžu obsahovať mená používateľov, sériové čísla a interné ID. Pridajte ich do `.gitignore`.
- História verzií na GitHube sa nedá skryť. Ak ste do repozitára niekedy dali citlivý údaj, zmena histórie nestačí, treba ho považovať za uniknutý (zmeniť heslo / kód).

### 6. Čo uviesť pri publikovaní grafov a výsledkov

Odporúčaná poznámka k metodike: *„Prúd a napätie sú zobrazené v absolútnej hodnote. Časová os HV stability je odvodená z indexu a intervalu merania. Štatistika zásahov udáva pozorovanú zmenu stavu medzi susednými testami a nepredstavuje dôkaz kauzálneho účinku.“* Ak ste použili komprimované dáta, uveďte aj faktor `q` a posun času.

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
| `os`, `sys`, `pathlib` | Cesty k súborom, priečinky, detekcia platformy a `.exe` |
| `datetime` | Spracovanie a zoradenie dátumov testov |
| `inspect` | Zoznam funkcií a parametrov pre záložku Funkcie, tried pre Class Inspector |
| `importlib` | Dynamické načítanie `funkcie.py` a `modulegazda.py` |
| `threading`, `contextlib`, `traceback` | Spúšťanie funkcií na pozadí, presmerovanie výpisov do výstupného poľa, detail chýb |
| `ast` | Bezpečné spracovanie argumentov zadaných do poľa |
| `argparse` | Objekt argumentov predávaný spúšťaným funkciám |
| `subprocess` | Otvorenie priečinka v systéme, zisťovanie fontov (`fc-list`) |
| `webbrowser` | Otvorenie odkazov zo záložky About |
| `copy`, `re`, `collections` | Kompresia HV stability súborov (`funkcie.py`) |
| `math`, `dataclasses`, `typing` | Štatistika a dátové modely (`modulegazda.py`) |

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

- **Záporné hodnoty:** napätie, prúd (`CURRENT`, `PS_CURRENT`), VBD aj prúdy HV stability sa berú ako absolútne hodnoty, takže záporný prúd sa zobrazí v kladnej časti grafu (pozri [upozornenia](#2-transformácie-dát-pri-zobrazení)).
- **CURRENT / CURRENT_RMS:** tieto dva prepínače platia len pre HV stability graf.
- **Časová os HV stability:** `poradie bodu × MEASUREMENT_INTERVAL` (+ `COMP_TIME_OFFSET` pri skomprimovaných súboroch).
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
    ├── GUI.py                    # spúšťací súbor (vytvorí hlavné okno)
    ├── gazda_gui/                # kód aplikácie rozdelený do modulov (pozri nižšie)
    ├── funkcie.py                # Voľne upraviteľné funkcie a komunikácia s ITk
    ├── modulegazda.py            # Dátové triedy a odhad úspešnosti (stat)
    ├── build.py                  # Zostavenie do spustiteľného programu (PyInstaller)
    ├── ikona.ico                 # Ikona aplikácie
    ├── settings.json             # Nastavenia používateľa (vzniká automaticky)
    ├── data/                     # Dáta (JSON súbory), vzniká automaticky
    └── graphs/                   # Predvolený priečinok pre uložené grafy
```

### Balík `gazda_gui/`

Každá záložka je samostatný modul (mixin) a hlavné okno `GazdaAppGUI` v `app.py` ich skladá dokopy.

| Modul | Obsah |
|---|---|
| `app.py` | hlavná trieda `GazdaAppGUI` a jej `__init__` |
| `app_core.py` | téma, kontextové menu, prepínanie jazyka |
| `tab_file.py`, `tab_file_graph.py` | Json inspector a jeho graf (I-V, HV stability) |
| `tab_folder.py`, `tab_folder_scan.py`, `tab_folder_plots.py` | hromadná kontrola: rozhranie, načítanie a filtre, grafy |
| `tab_stats.py`, `tab_stats_compute.py`, `tab_stats_plot.py` | štatistika: rozhranie, výpočty, graf |
| `tab_functions.py` | záložka Funkcie (prihlásenie, spúšťanie, výstupné pole) |
| `tab_class.py`, `tab_about.py`, `tab_settings.py` | Class Inspector, About, Nastavenia |
| `paths.py`, `settings.py`, `i18n.py`, `fonts.py` | cesty, nastavenia, preklady (sk / en), písmo |
| `external.py` | načítanie `modulegazda.py` a `funkcie.py` za chodu, prihlásenie do ITk |
| `data_utils.py`, `extractors.py` | pomocné funkcie, vyťahovanie dát z JSON (HV stability, I-V) |
| `find_dialog.py` | okno hľadania (`Ctrl+F`) |

---

## Externé moduly

### `modulegazda.py` – dátové modely a odhad
Objektová reprezentácia JSON dát z ITk databázy cez `@dataclass`:
- `TestRecordDataClass` – kompletný záznam o teste,
- pomocné triedy `TestType`, `Institution`, `User`, `Property`, `Result`, `SysInfo`,
- `StatEstimator.stat(prop, tot, inc, z=1.96, exclude_incomplete=True)` – dolná hranica Wilsonovho intervalu v %. Parametre za prvými tromi (`z`, `exclude_incomplete`) sa automaticky objavia v Nastaveniach. Pri `exclude_incomplete=True` sa neúplné testy odpočítajú od veľkosti vzorky (`n = tot - inc`).

### `funkcie.py` – logika a komunikácia s ITk

Funkcie, ktorých meno nezačína na `_`, sa zobrazia v záložke Funkcie.

| Funkcia | Čo robí |
|---|---|
| `get_components(client, batch_id, out_dir, w_data, verbose, log)` | Prejde komponenty v dávke, nájde ich testovacie behy (`ATLAS18_RECOVERY`, `MODULE_IV_PS_V1`, `MODULE_IV_PS_BONDED`, `MODULE_IV_AMAC`) a uloží ich ako JSON do priečinka s dátami. |
| `compress_hvstability(out_dir, q=100, path=None, time_shift=1, log)` | Skomprimuje HVSTABILITY súbory (priemer po `q` bodoch) do `*-comp.json`. Pozri [upozornenia](#3-skomprimované-súbory--compjson-nie-sú-namerané-dáta). |
| `del_comp(out_dir, path=None, log)` | Zmaže `*-comp.json` súbory (v priečinku, resp. k jednému súboru). Originály nemaže. |

Pomocné funkcie (`_get_testdata`, `_get_cdata`, `_main`, …) sa v GUI nezobrazujú. `funkcie.py` sa dá spustiť aj z príkazového riadku: `python funkcie.py -v`.

> `funkcie.py` sa načíta **pri prihlásení**. Po úprave súboru aplikáciu zatvorte, spustite znova a prihláste sa, aby sa zmeny prejavili (prihlasovací panel po prihlásení zmizne).

---

## Písanie vlastných funkcií

Funkciu stačí pridať do `funkcie.py`. GUI s ňou vie pracovať, ak:

- jej meno nezačína na `_` a je definovaná priamo vo `funkcie.py`,
- parametre, ktoré má GUI doplniť, majú tieto mená: `client`, `verbose`, `args`, `bad_connection`, `w_data`, `data` (práve načítaný JSON), `out_dir` (alebo `data_folder`, priečinok z Nastavení) a `log` (`log("text")` vypíše riadok do výstupného poľa),
- ostatné parametre sú jednoduché (text, číslo, `True`/`False`, zoznam) a zadávajú sa do poľa **Argumenty** **podľa poradia**, oddelené čiarkou, texty v úvodzovkách, napr. `100, "/cesta/k/súboru.json"`. Zápis `meno=hodnota` nie je podporovaný. Parametre s predvolenou hodnotou sa dajú vynechať,
- vráti výsledok (`return`) alebo ho vypíše (`print`/`log`). Chyby (`raise`) sa zobrazia aj s detailom,
- nevolá `sys.exit()`, `input()` ani `parser.parse_args()` a nepracuje s oknami Tk (beží na pozadí).

Príklad:

```python
def count_components(client, batch_id, log=print):
    """Spočíta komponenty v dávke. Čo vložiť: batch_id (str)."""
    n = len(client.get("getBatch", json={"id": batch_id})["components"])
    log(f"Dávka {batch_id} má {n} komponentov")
    return n
```

V GUI stačí do argumentov napísať `"id_davky"`. Docstring sa zobrazí ako popis funkcie. Nová knižnica vo `funkcie.py` vyžaduje nové zostavenie programu.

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
| `method_aliases` | zlučovanie názvov metód v štatistike | (príklad v aplikácii) |
| `ignored_tests` | ignorované testy v štatistike | prázdne |
| `stat_params` | parametre odhadu úspešnosti (`z`, `exclude_incomplete`, …) | z `modulegazda.py` |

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
- Balík `gazda_gui/` sa do programu pribalí automaticky (PyInstaller ho nájde cez `GUI.py`), `build.py` netreba meniť.
- Súbory `funkcie.py` a `modulegazda.py` musia zostať vedľa programu. `settings.json` a priečinky `data/` a `graphs/` vznikajú tiež vedľa programu.
- Knižnice, ktoré importuje `funkcie.py` alebo `modulegazda.py`, skript `build.py` zistí sám a pribalí ich do programu. Ak do `funkcie.py` neskôr pridáte novú knižnicu, treba program zostaviť znova.
- Zostavujte vo čistom virtuálnom prostredí (len `requirements.txt` a `pyinstaller`), aby program nebol zbytočne veľký.
- Linux: pred zostavením nainštalujte Tkinter (`sudo apt install python3-tk`). Binárka pobeží na distribúciách s rovnakou alebo novšou verziou glibc, preto ju zostavujte na staršom systéme (CI používa Ubuntu 22.04). Prvýkrát treba dať právo na spustenie: `chmod +x GazdaGUI`.
- Windows: ikona `ikona.ico` sa použije automaticky, ak leží vedľa `build.py`.
- Zostavenie pre oba systémy naraz zabezpečuje workflow `.github/workflows/build.yml`: po pushi do `main` (alebo tagu `v*`) vzniknú v záložke Actions dva artefakty, `GazdaGUI-Windows` a `GazdaGUI-Linux`.

---

## Zmeny

Podrobnejší zoznam zmien odporúčame viesť v súbore `CHANGELOG.md`. Posledné väčšie úpravy:

- Kód GUI rozdelený z jedného súboru do balíka `gazda_gui/` (správanie sa nemení).
- Záložka Funkcie: parametre sa dopĺňajú podľa mena (`client`, `out_dir`, `log`, …), výstupné pole s výpisom, výsledkom a chybami, skrytie pomocných funkcií (`_…`).
- `funkcie.py` prepísaný: `get_components` s parametrami, nové `compress_hvstability` a `del_comp`, pri zakázanom prístupe sa funkcia ukončí s chybou.
- Skomprimované súbory: posun času (`time_shift`, `COMP_TIME_OFFSET`) a jeho zobrazenie v grafe.
- HV stability sa zobrazuje v I-V grafe ako udalosť (legenda + posun VBD), rovnako ako Module Recovery.
- Prepínač medzi jedným oknom (`subplot_mosaic`) a dvoma samostatnými grafmi.
- Samostatné spájanie bodov pre I-V a HV stability.
- Ukladanie grafov pod názvom `SN.png` s číslovaním duplicít.
- Záporné hodnoty z `results` sa zobrazujú v absolútnej hodnote.
- Checkboxy v hromadnej kontrole už nezbaľujú rozbalené moduly.
