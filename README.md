## itk-gazdagui

# Gazda GUI - File Viewer & Tools

Grafická desktopová aplikácia pre správu, inšpekciu a analýzu testovacích dát fyzikálnych modulov prepojená s ITk databázou (`itkdb`). Aplikácia je postavená na frameworku `ttkbootstrap`[cite: 1] a umožňuje modularitu vďaka oddeleniu hlavného rozhrania a externej business logiky.

---

## 🚀 Hlavné funkcie

1. **📄 JSON Inspector (Záložka 1)**
   - Načítanie a vizualizácia štruktúry JSON súborov s testami[cite: 1].
   - Prehľadný súhrn kľúčových parametrov (ID testu, dátum, výsledok PASSED/FAILED, sériové číslo, hodnoty VBD a RHD)[cite: 1].
   - Pokročilé vyhľadávanie v texte pomocou klávesovej skratky `Ctrl+F`[cite: 1].
   - Generovanie Volt-Ampérovej (I-V) charakteristiky vrátane vyznačenia napätia VBD pomocou knižnice `matplotlib`[cite: 1].

2. **📁 Hromadná kontrola (Záložka 2)**
   - Automatické skkenovanie priečinka s JSON súbormi a ich zoskupovanie podľa sériového čísla (SN) modulu[cite: 1].
   - Filtrovanie podľa stavu testov (všetky, iba prešlé, iba zlyhané) a filtrovanie „Module Recovery“[cite: 1].
   - Hromadné zaškrtávanie a porovnávacie vykresľovanie viacerých I-V charakteristík naraz[cite: 1].

3. **⚙️ Funkcie & ITkDB (Záložka 3)**
   - Bezpečná autentifikácia do ITk databázy pomocou Access Code 1 a Access Code 2[cite: 1].
   - **Dynamické načítanie funkcií** zo samostatného súboru `funkcie.py` za chodu (podpora okamžitých úprav kódu bez nutnosti opätovnej kompilácie aplikácie).
   - Možnosť vkladania vlastných argumentov a sledovanie priebehu pomocou indikátora (progressbar)[cite: 1].

4. **🔍 Class Inspector (Záložka 4)**
   - Inšpekcia dátových tried a štruktúr v module `modulegazda.py` (dokumentácia, dedičnosť, metódy a atribúty)[cite: 1, 2].

---

## 📂 Štruktúra projektu

Projekt je navrhnutý tak, aby core aplikácia bola oddelená od funkcií a dát, čo uľahčuje správu a úpravy:

```text
📁 GazdaGUI/
│
├── 📄 GUI.py                # Hlavný skript grafického rozhrania (Tkinter / ttkbootstrap)[cite: 1]
├── 📄 funkcie.py            # Voľne upraviteľný skript s funkciami a komunikáciou s ITk[cite: 3]
├── 📄 modulegazda.py        # Dátové triedy (Dataclasses) pre štruktúru záznamov[cite: 2]
├── 📁 data/                 # Automaticky spravovaný adresár pre dáta[cite: 3]
│   └── 📁 module_jsons/     # Sem sa automaticky ukladajú stiahnuté JSON súbory z ITk[cite: 3]
└── 🖼️ ikona.ico             # Ikona aplikácie

---
```

## 🧩 Podrobný popis externých modulov

Projekt je rozdelený tak, aby grafické rozhranie (`GUI.py`) bolo oddelené od dátových štruktúr a business logiky. Vďaka tomu môžete skripty kedykoľvek upravovať priamo v textovom editori bez nutnosti opätovného vytvárania `.exe` súboru.

### 🧠 `modulegazda.py` – Dátové modely a štruktúry
Tento modul slúži ako objektová reprezentácia surových JSON dát stiahnutých z ITk databázy. Využíva Python `@dataclasses` na čisté mapowanie a prácu s dátami:
- **`TestRecordDataClass`**: Hlavná trieda zastrešujúca kompletný záznam o teste[cite: 2].
- **Podrporné triedy**: `TestType`, `Institution`, `User`, `Property`, `Result` a `SysInfo`, ktoré definujú atribúty a typy jednotlivých polí v JSON súbore[cite: 2].
- Obsahuje metódy ako `from_dict()`, ktoré automaticky konvertujú slovníkové dáta na silno typované objekty pre jednoduchšiu prácu v kóde[cite: 2].

### ⚡ `funkcie.py` –    logika a komunikácia s ITk
Tento modul obsluhuje sieťovú komunikáciu, sťahovanie a lokálne ukladanie dát:
- **`get_components(c, verbose)`**: Hlavná funkcia, ktorá prechádza komponenty v definovanej dávke (batch), vyhľadáva ich testovacie behy (napr. `ATLAS18_RECOVERY`, `MODULE_IV_PS_V1`, `MODULE_IV_PS_BONDED`, `MODULE_IV_AMAC`) a automaticky ich ukladá vo forme JSON súborov do lokálneho priečinka `data/module_jsons/`[cite: 3].
- **`get_testdata(c, testID)`**: Zabezpečuje bezpečné stiahnutie detailov konkrétneho testu (`testRun`) z ITk servera vrátane ošetrenia oprávnení a chýb pripojenia (`Forbidden` exceptions)[cite: 3].
- **`get_cdata(line, fields)`**: Pomocná utilita na parsovanie textových riadkov oddelených čiarkami na štruktúrované slovníky[cite: 3].

> **💡 Výhoda tohto prístupu:** 
> Ak potrebnú logiku sťahovania dát alebo názvoslovie súborov v `funkcie.py` zmeníte, stačí súbor uložiť vo vedľajšom adresári a v GUI aplikácii kliknúť na opätovné načítanie funkcií. Zmeny sa aplikujú okamžite.