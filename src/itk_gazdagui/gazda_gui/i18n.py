"""Preklady (slovensky / anglicky) a aktuálny jazyk."""

from .settings import SETTINGS


LANG = SETTINGS["language"]


LANG_CODES = ["sk", "en"]


LANG_NAMES = {"sk": "Slovenčina", "en": "English"}


_LANG_IDX = {"sk": 0, "en": 1}


# Interné kódy pre rozbaľovacie zoznamy (nezávislé od jazyka)
STATUS_CODES = ["all", "passed", "failed"]


STATUS_KEYS = ["flt_all", "flt_passed", "flt_failed"]


SORT_CODES = ["sn", "date", "type", "filename"]


SORT_KEYS = ["sort_sn", "sort_date", "sort_type", "sort_file"]


ORDER_CODES = ["asc", "desc"]


ORDER_KEYS = ["ord_asc", "ord_desc"]


# kľúč: (slovensky, anglicky)
TR = {
    # --- záložky ---
    "tab_file": (" 📄 Json inspector ", " 📄 Json inspector "),
    "tab_folder": (" 📁 Hromadná kontrola ", " 📁 Bulk check "),
    "tab_stats": (" 📊 Štatistika ", " 📊 Statistics "),
    "tab_functions": (" \u2699\ufe0f Funkcie ", " \u2699\ufe0f Functions "),
    "tab_class": (" 🔍 Class Inspector ", " 🔍 Class Inspector "),
    "tab_about": (" \u2139\ufe0f About ", " \u2139\ufe0f About "),
    "tab_settings": (" 🔧 Nastavenia ", " 🔧 Settings "),

    # --- spoločné ---
    "warn_title": ("Upozornenie", "Warning"),
    "err_title": ("Chyba", "Error"),
    "browse": ("Prehliadať...", "Browse..."),
    "open_os": ("📂 Otvoriť v systéme", "📂 Open in OS"),
    "load": ("Načítať", "Load"),
    "reload": ("Obnoviť", "Refresh"),
    "sel_class": ("Vyber triedu (Class):", "Select class:"),
    "connect_iv": ("Spojiť body (I-V)", "Connect points (I-V)"),
    "connect_hv": ("Spojiť body (HV stability)", "Connect points (HV stability)"),
    "theme_dark": ("🌙 Tmavý režim", "🌙 Dark mode"),
    "theme_light": ("\u2600\ufe0f Svetlý režim", "\u2600\ufe0f Light mode"),

    # --- vyhľadávací dialóg ---
    "find_title": ("🔍 Vyhľadávanie v JSON (Ctrl+F)", "🔍 Search in JSON (Ctrl+F)"),
    "find_label": ("Hľadať text:", "Search text:"),
    "find_prev": ("◀ Predchádzajúci", "◀ Previous"),
    "find_next": ("Ďalší ▶", "Next ▶"),
    "find_close": ("Zatvoriť", "Close"),
    "find_none": ("Nenájdené žiadne zhody.", "No matches found."),
    "find_found": ("Nájdené: {i} / {n}", "Found: {i} / {n}"),

    # --- kontextové menu ---
    "ctx_sn": ("📋 Kopírovať sériové číslo (SN)", "📋 Copy serial number (SN)"),
    "ctx_name": ("📄 Kopírovať názov súboru", "📄 Copy file name"),
    "ctx_path": ("📂 Kopírovať celú cestu k súboru", "📂 Copy full file path"),

    # --- záložka Json inspector ---
    "file_frame": (" Načítanie súboru ", " Load file "),
    "file_label": ("Súbor / Cesta:", "File / Path:"),
    "sel_frame": (" Výber sekcie / triedy z JSON súboru ", " Select section / class from JSON file "),
    "btn_find": ("🔍 Hľadať (Ctrl+F)", "🔍 Search (Ctrl+F)"),
    "btn_plot": ("📈 Vytvoriť graf", "📈 Create graph"),
    "detail_frame": (" Detail súboru (Stlačte Ctrl+F pre vyhľadávanie v texte) ", " File detail (Press Ctrl+F to search in text) "),
    "dlg_choose_json": ("Vyberte JSON súbor", "Select JSON file"),
    "st_pass": ("✓ TEST PREŠIEL (PASSED)", "✓ TEST PASSED"),
    "st_fail": ("✗ TEST NEPREŠIEL (FAILED)", "✗ TEST FAILED"),
    "st_unknown": ("? STAV NEZNÁMY / NETESTOVANÉ", "? STATUS UNKNOWN / NOT TESTED"),
    "msg_enter_path": ("Zadajte názov alebo cestu k súboru.", "Enter a file name or path."),
    "msg_file_missing": ("Súbor '{p}' neexistuje!", "File '{p}' does not exist!"),
    "err_processing": ("Chyba spracovania", "Processing error"),
    "msg_load_fail": ("Nepodarilo sa načítať JSON súbor:\n{e}", "Failed to load JSON file:\n{e}"),
    "sec_summary": ("-- Súhrn --", "-- Summary --"),
    "sec_full": ("-- Celý JSON --", "-- Full JSON --"),
    "sum_title": ("=== ŠTRUKTÚROVANÝ PREHĽAD SÚBORU ===", "=== STRUCTURED FILE OVERVIEW ==="),
    "sum_id": ("ID Testu: {v}", "Test ID: {v}"),
    "sum_date": ("Dátum / Čas: {v}", "Date / Time: {v}"),
    "p_pass": ("PASSED (Prešiel)", "PASSED"),
    "p_fail": ("FAILED (Neprešiel)", "FAILED"),
    "p_na": ("N/A (Neuvedené)", "N/A (Not specified)"),
    "sum_result": ("Výsledok testu: {v}", "Test result: {v}"),
    "sum_type": ("Typ Testu: {v}", "Test type: {v}"),
    "sum_sn": ("Sériové číslo (SN): {v}", "Serial number (SN): {v}"),
    "sum_method": ("Recovery Metóda: {v}", "Recovery method: {v}"),
    "sum_duration": ("Trvanie testu (Duration): {v}", "Test duration: {v}"),
    "sum_sections": ("\n--- Dostupné sekcie / triedy v súbore ---", "\n--- Available sections / classes in file ---"),
    "hdr_overall": ("=== VŠEOBECNÉ INFORMÁCIE (Overall) ===\n\n", "=== GENERAL INFORMATION (Overall) ===\n\n"),
    "hdr_section": ("=== TRIEDA / SEKCIA: {v} ===\n\n", "=== CLASS / SECTION: {v} ===\n\n"),

    # --- grafy ---
    "msg_graph_load_first": ("Najprv načítajte JSON súbor.", "Load a JSON file first."),
    "msg_no_results": ("V načítanom súbore sa nenachádza sekcia 'results'.", "The loaded file has no 'results' section."),
    "err_library": ("Chyba knižnice", "Library error"),
    "msg_matplotlib": (
        "Na vykreslenie grafu je potrebná knižnica 'matplotlib'.\nNainštalujte ju v termináli pomocou: pip install matplotlib",
        "The 'matplotlib' library is required to draw the graph.\nInstall it in the terminal with: pip install matplotlib"),
    "msg_pick_curve": ("Zvoľte aspoň jednu krivku na vykreslenie (CURRENT alebo CURRENT_RMS).",
                       "Select at least one curve to plot (CURRENT or CURRENT_RMS)."),
    "err_data": ("Chyba dát", "Data error"),
    "msg_no_quantity": ("Zvolená veličina (CURRENT / CURRENT_RMS) sa v tomto súbore nenachádza.",
                        "The selected quantity (CURRENT / CURRENT_RMS) is not present in this file."),
    "msg_no_valid_plot": ("V sekcii 'results' sa nenájdu platné dáta pre graf (I-V ani HV stability).",
                          "No valid graph data found in 'results' (neither I-V nor HV stability)."),
    "plot_iv_curve": ("I-V Charakteristika", "I-V characteristic"),
    "plot_iv_title": ("Volt-Ampérová charakteristika (I-V)", "Current-voltage characteristic (I-V)"),
    "plot_ylabel_ps": ("Current [nA] (z PS_CURRENT)", "Current [nA] (from PS_CURRENT)"),
    "plot_date": ("Dátum: {v}", "Date: {v}"),
    "plot_status": ("Stav: {v}", "Status: {v}"),
    "plot_duration": (" | Trvanie: {v}", " | Duration: {v}"),
    "plot_method_line": ("λ Metóda: {m}{dur} | Dátum: {d} |", "λ Method: {m}{dur} | Date: {d} |"),
    "plot_method_line2": ("λ Metóda: {m} | Trvanie: {dur} | Dátum: {d} | Posun: 0V",
                          "λ Method: {m} | Duration: {dur} | Date: {d} | Shift: 0V"),
    "plot_hv_line": ("HV stability: Vset: {v} V | Trvanie: {dur} | Dátum: {d} |",
                     "HV stability: Vset: {v} V | Duration: {dur} | Date: {d} |"),
    "plot_hv_line2": ("HV stability: Vset: {v} V | Trvanie: {dur} | Dátum: {d} | Posun: 0V",
                      "HV stability: Vset: {v} V | Duration: {dur} | Date: {d} | Shift: 0V"),
    "hv_frame": (" HV stability graf (CURRENT / CURRENT_RMS platia iba pre HV stability) ",
                 " HV stability graph (CURRENT / CURRENT_RMS apply to HV stability only) "),
    "hv_current": ("HV stability graf: CURRENT", "HV stability graph: CURRENT"),
    "hv_rms": ("HV stability graf: CURRENT_RMS", "HV stability graph: CURRENT_RMS"),
    "same_window": ("Jedno okno (I-V + HV stability)", "Single window (I-V + HV stability)"),
    "plot_title_sn": ("Modul SN: {sn} — I-V charakteristiky", "Module SN: {sn} — I-V characteristics"),
    "plot_title_cmp": ("Porovnanie I-V charakteristík", "I-V characteristics comparison"),
    "plot_vbd_shift": ("Posun VBD{s}: {d}", "VBD shift{s}: {d}"),
    "msg_hv_pick_curve": ("Pre HV stability graf zvoľte aspoň jednu krivku (CURRENT alebo CURRENT_RMS).",
                          "For the HV stability graph select at least one curve (CURRENT or CURRENT_RMS)."),
    "msg_no_quantity_folder": ("Zvolená veličina sa v označených súboroch nenachádza.",
                               "The selected quantity is not present in the selected files."),
    "msg_no_valid_folder": ("V označených súboroch sa nenájdu žiadne platné dáta na zobrazenie.",
                            "No valid data to display in the selected files."),

    # --- záložka Hromadná kontrola ---
    "folder_frame": (" Nastavenie priečinka (Dáta) ", " Folder settings (Data) "),
    "folder_label": ("Priečinok dát:", "Data folder:"),
    "graphs_folder_frame": (" Nastavenie priečinka pre grafy ", " Graphs folder settings "),
    "graphs_folder_label": ("Priečinok grafov:", "Graphs folder:"),
    "dlg_choose_graphs_folder": ("Vyberte priečinok pre ukladanie grafov", "Select folder for saving graphs"),
    "loaded_files_count": ("Načítané súbory: {n} (.json)   |   Moduly: {m}",
                           "Loaded files: {n} (.json)   |   Modules: {m}"),
    "loaded_files_none": ("Načítané súbory: 0 (.json)", "Loaded files: 0 (.json)"),
    "err_open_dir": ("Nepodarilo sa otvoriť priečinok:\n{e}", "Failed to open folder:\n{e}"),
    "scan_btn": ("🔄 Načítať znova", "🔄 Reload"),
    "expand_all": ("➕ Rozbaliť všetko", "➕ Expand all"),
    "collapse_all": ("➖ Zbaliť všetko", "➖ Collapse all"),
    "filter_frame": (" Vyhľadávanie, Filtrovanie & Zoraďovanie ", " Search, Filter & Sort "),
    "flt_search": ("🔍 Vyhľadať:", "🔍 Search:"),
    "flt_status": ("🚦 Stav:", "🚦 Status:"),
    "flt_all": ("Všetky moduly", "All modules"),
    "flt_passed": ("Iba prešlé (ALL PASSED)", "Only passed (ALL PASSED)"),
    "flt_failed": ("Iba zlyhané (FAILED)", "Only failed (FAILED)"),
    "only_recovery": ("\U0001F6E0\ufe0f Len 'Module Recovery'", "\U0001F6E0\ufe0f Only 'Module Recovery'"),
    "only_hv": ("⚡ Len 'HvStability'", "⚡ Only 'HvStability'"),
    "sort_label": ("📊 Zoradiť:", "📊 Sort by:"),
    "sort_sn": ("Sériového čísla (SN)", "Serial number (SN)"),
    "sort_date": ("Dátumu / Času", "Date / Time"),
    "sort_type": ("Typu testu", "Test type"),
    "sort_file": ("Názvu súboru", "File name"),
    "ord_asc": ("Vzostupne (A-Z)", "Ascending (A-Z)"),
    "ord_desc": ("Zostupne (Z-A)", "Descending (Z-A)"),
    "graph_frame": (" 📈 Hromadný graf: Výber & Legendy ", " 📈 Bulk graph: Selection & Legends "),
    "sel_all": ("☑ Označiť všetko", "☑ Select all"),
    "desel_all": ("☐ Odoznačiť všetko", "☐ Deselect all"),
    "plot_multi": ("📈 Vykresliť označené testy v grafe", "📈 Plot selected tests"),
    "loading": ("Načítavam...", "Loading..."),
    "table_frame": (" Zoznam testov ", " Test list "),
    "col_module": (" Modul / SN", " Module / SN"),
    "col_select": ("Výber (☑)", "Select (☑)"),
    "col_file": ("Názov Súboru", "File name"),
    "col_type": ("Typ Testu", "Test type"),
    "col_date": ("Dátum / Čas", "Date / Time"),
    "col_passed": ("Výsledok (Passed)", "Result (Passed)"),
    "err_folder_missing": ("\u26a0\ufe0f Priečinok '{p}' neexistuje!", "\u26a0\ufe0f Folder '{p}' does not exist!"),
    "err_no_json": ("V priečinku '{p}' sa nenachádzajú žiadne .json súbory.", "No .json files found in folder '{p}'."),
    "dlg_choose_folder": ("Vyberte priečinok s JSON súbormi", "Select folder with JSON files"),
    "unknown_module": ("Neznámy Modul", "Unknown module"),
    "load_error_module": ("Chyba Načítania", "Load error"),
    "file_error": ("Chyba súboru", "File error"),
    "mod_failed": ("✗ FAILED ({p}/{t} Prešlo)", "✗ FAILED ({p}/{t} passed)"),
    "module_node": ("📦 Modul: {sn}", "📦 Module: {sn}"),
    "n_tests": ("({n} testov)", "({n} tests)"),
    "row_pass": ("✓ PASSED (Prešiel)", "✓ PASSED"),
    "row_fail": ("✗ FAILED (Neprešiel)", "✗ FAILED"),
    "stats": (
        "Zobrazené Moduly: {m}   |   Súbory: {f}   |   ✓ PASSED: {p}   |   ✗ FAILED: {fa}   |   ? Neznáme: {u}",
        "Modules shown: {m}   |   Files: {f}   |   ✓ PASSED: {p}   |   ✗ FAILED: {fa}   |   ? Unknown: {u}"),
    "copy_title": ("Kopírovanie", "Copy"),
    "copied_sn": ("Sériové číslo ' {v} ' bolo skopírované.", "Serial number ' {v} ' was copied."),
    "copied_name": ("Názov súboru ' {v} ' bol skopírovaný.", "File name ' {v} ' was copied."),
    "copied_path": ("Cesta k súboru bola skopírovaná:\n{v}", "File path was copied:\n{v}"),
    "msg_select_files": ("Označte najprv súbory pomocou políčok ☑ v tabuľke alebo vyberte riadky v tabuľke!",
                         "First check files using the ☑ boxes in the table, or select rows in the table!"),

    # --- záložka Funkcie ---
    "user_frame": (" Aktuálny používateľ ", " Current user "),
    "auth_frame": (" Autentifikácia & Načítanie funkcií ", " Authentication & Loading functions "),
    "show_codes": ("Zobraziť access kódy", "Show access codes"),
    "login_btn": ("Overiť & Načítať funkcie.py", "Verify & Load funkcie.py"),
    "avail_frame": (" Dostupné funkcie z funkcie.py ", " Available functions from funkcie.py "),
    "sel_fn": ("Vyber funkciu:", "Select function:"),
    "fn_args": ("Argumenty (oddelené čiarkou):", "Arguments (comma-separated):"),
    "fn_args_hint": ("Len argumenty, ktoré GUI nedoplní samo, napr.: \"id_davky\", 5 (texty v úvodzovkách). Prázdne = predvolené hodnoty.",
                     "Only arguments the GUI does not fill in itself, e.g.: \"batch_id\", 5 (texts in quotes). Empty = defaults."),
    "fn_output_label": ("Výstup:", "Output:"),
    "fn_clear": ("Vymazať výstup", "Clear output"),
    "fn_params_title": ("Parametre:", "Parameters:"),
    "fn_params_auto": ("  doplní GUI: {names}", "  filled by GUI: {names}"),
    "fn_params_manual": ("  zadáte ručne: {names}", "  enter manually: {names}"),
    "fn_params_none": ("  žiadne", "  none"),
    "fn_missing_args": ("Chýbajú povinné argumenty: {names}", "Missing required arguments: {names}"),
    "fn_too_many_args": ("Zadaných je priveľa argumentov (funkcia ich ručne očakáva {n}).",
                         "Too many arguments (the function expects {n} manual ones)."),
    "fn_desc_label": ("Popis funkcie:", "Function description:"),
    "fn_exec": ("Spustiť zvolenú funkciu", "Run selected function"),
    "fn_ready": ("Stav: Pripravené", "Status: Ready"),
    "fn_running": ("Stav: ⏳ Funkcia prebieha...", "Status: ⏳ Function is running..."),
    "fn_done": ("Stav: ✅ Hotovo", "Status: ✅ Done"),
    "fn_error": ("Stav: ❌ Chyba", "Status: ❌ Error"),
    "msg_codes": ("Zadajte oba Access kódy.", "Enter both Access codes."),
    "msg_fn_file_missing": ("Súbor 'funkcie.py' nebol nájdený v priečinku aplikácie!",
                            "File 'funkcie.py' was not found in the application folder!"),
    "ok_title": ("Úspech", "Success"),
    "msg_auth_ok": ("Autentifikácia prebehla úspešne a funkcie boli načítané!",
                    "Authentication succeeded and the functions were loaded!"),
    "auth_fail": ("Autentifikácia alebo načítanie zlyhalo:\n{e}", "Authentication or loading failed:\n{e}"),
    "no_doc_fn": ("Bez popisu (docstring).", "No description (docstring)."),
    "fn_desc_fmt": ("Funkcia: {fn}\n\nPopis:\n{doc}", "Function: {fn}\n\nDescription:\n{doc}"),
    "msg_pick_fn": ("Zvoľte platnú funkciu zo zoznamu.", "Select a valid function from the list."),
    "result_title": ("Výsledok", "Result"),
    "fn_success_msg": ("Funkcia '{fn}' úspešne prebehla.\nVýsledok: {r}", "Function '{fn}' finished successfully.\nResult: {r}"),
    "err_fn_exec": ("Chyba pri vykonávaní funkcie '{fn}':\n{e}", "Error while running function '{fn}':\n{e}"),

    # --- záložka Class Inspector ---
    "class_frame": (" Inšpekcia tried v modulegazda ", " Class inspection in modulegazda "),
    "class_detail": ("Detail vybranej class:", "Selected class detail:"),
    "cls_module_missing": (
        "ERROR: Modul 'modulegazda' nebol nájdený!\nUistite sa, že súbor 'modulegazda.py' je v rovnakom priečinku ako tento skript.",
        "ERROR: Module 'modulegazda' was not found!\nMake sure the file 'modulegazda.py' is in the same folder as this script."),
    "cls_none": ("V module 'modulegazda' sa nenachádzajú žiadne triedy.", "No classes found in module 'modulegazda'."),
    "cls_no_doc": ("Bez dokumentácie (docstring).", "No documentation (docstring)."),
    "cls_header": ("=== TRIEDA: {n} ===", "=== CLASS: {n} ==="),
    "cls_inherits": ("Dedičnosť od: {v}", "Inherits from: {v}"),
    "cls_doc_hdr": ("\n--- Dokumentácia ---", "\n--- Documentation ---"),
    "cls_methods_hdr": ("\n--- Metódy ({n}) ---", "\n--- Methods ({n}) ---"),
    "cls_no_methods": ("Žiadne metódy.", "No methods."),
    "cls_attrs_hdr": ("\n--- Atribúty / Polia ({n}) ---", "\n--- Attributes / Fields ({n}) ---"),
    "cls_no_attrs": ("Žiadne špeciálne atribúty.", "No special attributes."),

    # --- záložka About ---
    "about_frame": (" O aplikácii & Prehľad ovládania ", " About & Controls overview "),
    "about_text": (
        "=== 📄 1. JSON INSPECTOR ===\n"
        "• Načítanie súboru: Možnosť zadať cestu ručne alebo vybrať JSON súbor cez tlačidlo „Prehliadať...“.\n"
        "• Výber sekcie/triedy: Zobrazenie konkrétnych častí JSON súboru (Súhrn, Overall, Celý JSON alebo špecifické triedy).\n"
        "• Vizuálny stav testu: Farebné označenie, či test prešiel (PASSED) alebo zlyhal (FAILED).\n"
        "• Vyhľadávanie (Ctrl+F): Pokročilé vyhľadávanie reťazcov v texte JSON súboru s podsvietením zhôd.\n"
        "• Vykreslenie grafu: Generovanie I-V charakteristiky alebo priebehu HV stability (CURRENT / CURRENT_RMS, spájanie bodov).\n"
        "\n"
        "=== 📁 2. HROMADNÁ KONTROLA ===\n"
        "• Prehľad všetkých JSON súborov z priečinka dát zoskupených podľa sériového čísla (SN) modulu.\n"
        "• Rozbaľovanie / zbaľovanie modulov, vyhľadávanie, stavové filtre a filtre „Len 'Module Recovery'“ / „Len 'HvStability'“.\n"
        "• Zoraďovanie (s formátom dátumu dd/mm/yyyy a predvoleným zoradením zostupne) a zaškrtávanie pre hromadné vykresľovanie testov.\n"
        "\n"
        "=== \u2699\ufe0f 3. FUNKCIE ===\n"
        "• Autentifikácia pomocou Access Code 1 & Access Code 2.\n"
        "• Dynamické načítanie funkcií zo súboru funkcie.py.\n"
        "\n"
        "=== 🔍 4. CLASS INSPECTOR ===\n"
        "• Inšpekcia tried v module modulegazda.\n"
        "\n"
        "=== \u2139\ufe0f 5. ABOUT ===\n"
        "• Informácie o aplikácii a prehľad ovládania.\n"
        "\n"
        "=== 🔧 6. NASTAVENIA ===\n"
        "• Výber jazyka aplikácie (slovenčina / angličtina) a prepínanie tmavého / svetlého režimu.\n"
        "• Nastavenie priečinka dát (s počtom načítaných súborov) a priečinka pre ukladanie grafov s priamym otvorením v systéme.\n"
        "• Zapnutie / vypnutie prepínačov popisov grafu (SN, Dátum, Stav, VBD) v hromadnej kontrole.\n"
        "• Všetky nastavenia sa automaticky ukladajú do súboru settings.json.\n"
        "\n"
        "=== 🌐 7. GIT ===\n"
        "• Link pre GitLab MFFUK: https://gitlab.mff.cuni.cz/gazdag/itk-gazdagui\n"
        "• Link pre GitHub: https://github.com/Gairu8s/Gazda-sfg-itk",

        "=== 📄 1. JSON INSPECTOR ===\n"
        "• Loading a file: Enter the path manually or choose a JSON file with the \"Browse...\" button.\n"
        "• Section/class selection: Shows specific parts of the JSON file (Summary, Overall, Full JSON or specific classes).\n"
        "• Visual test status: Colour label showing whether the test passed (PASSED) or failed (FAILED).\n"
        "• Search (Ctrl+F): Advanced string search in the JSON text with highlighted matches.\n"
        "• Graph: Generates the I-V characteristic or the HV stability trend (CURRENT / CURRENT_RMS, connecting points).\n"
        "\n"
        "=== 📁 2. BULK CHECK ===\n"
        "• Overview of all JSON files from the data folder, grouped by module serial number (SN).\n"
        "• Expand / collapse modules, search, status filters and \"Only 'Module Recovery'\" / \"Only 'HvStability'\" filters.\n"
        "• Sorting (date format dd/mm/yyyy, descending by default) and check boxes for bulk plotting of tests.\n"
        "\n"
        "=== \u2699\ufe0f 3. FUNCTIONS ===\n"
        "• Authentication using Access Code 1 & Access Code 2.\n"
        "• Dynamic loading of functions from the funkcie.py file.\n"
        "\n"
        "=== 🔍 4. CLASS INSPECTOR ===\n"
        "• Inspection of classes in the modulegazda module.\n"
        "\n"
        "=== \u2139\ufe0f 5. ABOUT ===\n"
        "• Information about the application and controls overview.\n"
        "\n"
        "=== 🔧 6. SETTINGS ===\n"
        "• Application language selection (Slovak / English) and dark / light mode switch.\n"
        "• Data folder settings (showing loaded file count) and graphs folder settings with direct OS folder opening.\n"
        "• Show / hide the graph label toggles (SN, Date, Status, VBD) in the bulk check.\n"
        "• All settings are automatically stored in the settings.json file.\n"
        "\n"
        "=== 🌐 7. GIT ===\n"
        "• Link for GitLab MFFUK: https://gitlab.mff.cuni.cz/gazdag/itk-gazdagui\n"
        "• Link for GitHub: https://github.com/Gairu8s/Gazda-sfg-itk"),

    # --- záložka Nastavenia ---
    "set_lang_frame": (" Jazyk & Vzhľad ", " Language & Appearance "),
    "set_lang_label": ("Jazyk aplikácie:", "Application language:"),
    "set_theme_label": ("Farebný režim:", "Color theme:"),
    "set_graph_frame": (" Hromadný graf ", " Bulk graph "),
    "set_label_opts": ("Zobraziť prepínače popisov grafu (SN, Dátum, Stav, VBD)",
                       "Show graph label toggles (SN, Date, Status, VBD)"),
    "set_label_hint": ("Prepínače sa zobrazia v záložke Hromadná kontrola pri hromadnom grafe a určujú, čo sa zobrazí v legende.",
                       "The toggles appear in the Bulk check tab next to the bulk graph and control what is shown in the legend."),
    "set_stat_frame": (" Parametre odhadu (stat) ", " Estimator parameters (stat) "),
    "set_stat_save": ("💾 Uložiť parametre do JSON", "💾 Save parameters to JSON"),
    "lbl_sn": ("SN", "SN"),
    "lbl_date": ("Dátum", "Date"),
    "lbl_status": ("Stav", "Status"),
    "lbl_vbd": ("VBD", "VBD"),

    # --- záložka Štatistika ---
    "st_alias_frame": (" 🔗 Ekvivalentné názvy metód & Ignorované testy ", " 🔗 Equivalent method names & Ignored tests "),
    "st_alias_hint": ("Jedna skupina na riadok, názvy oddeľ znakom = (prvý názov je hlavný). "
                      "Veľkosť písmen sa ignoruje, riadky začínajúce # sa preskočia.",
                      "One group per line, separate names with = (the first name is the main one). "
                      "Case is ignored, lines starting with # are skipped."),
    "st_ignore_label": ("🚫 Ignorované testy / metódy (názvy oddelené čiarkou alebo novým riadkom):",
                        "🚫 Ignored tests / methods (names separated by comma or new line):"),
    "st_alias_save": ("💾 Uložiť a prepočítať", "💾 Save & recalculate"),
    "st_plot_metrics": ("📊 Graf úspešnosti a pomoci", "📊 Plot success & help graph"),
    "st_plot_title": ("Porovnanie metrík podľa metódy (s Wilsonovým intervalom spoľahlivosti)",
                      "Comparison of metrics by method (with Wilson confidence interval)"),
    "st_leg_success": ("Úspešnosť (vrátane ostalo OK)", "Success rate (incl. stayed OK)"),
    "st_leg_help": ("Pomoc pri FAILED (hlavná účinnosť)", "Help when FAILED (main efficacy)"),
    "st_leg_after": ("PASSED po recovery (všetky po)", "PASSED after recovery (all after)"),
    "st_leg_ci": ("Wilsonov interval (z = {z})", "Wilson interval (z = {z})"),
    "st_leg_stat": ("Dolný odhad: úspešnosť", "Lower bound: success rate"),
    "st_leg_stat_help": ("Dolný odhad: pomoc pri FAILED", "Lower bound: help when FAILED"),
    "st_leg_stat_after": ("Dolný odhad: PASSED po recovery", "Lower bound: PASSED after recovery"),
    "st_stat_title": ("Dolný Wilsonov odhad (3 metriky) podľa metódy", "Wilson lower bound (3 metrics) by method"),
    "st_axis_counts": ("{name}\n(celkom: {tot} | neúplné: {inc})", "{name}\n(total: {tot} | incomplete: {inc})"),
    "st_scope_label": ("Rozsah:", "Scope:"),
    "st_scope_all": ("Všetky recovery zásahy", "All recovery interventions"),
    "st_scope_last": ("Len posledný recovery na module", "Only the last recovery per module"),
    "st_include_hv": ("Zahrnúť HV stability testy ako zásah", "Include HV stability tests as intervention"),
    "st_hv_name": ("HV stability", "HV stability"),
    "st_refresh": ("🔄 Prepočítať", "🔄 Recalculate"),
    "st_result_frame": (" 📈 Výsledky podľa metódy ", " 📈 Results by method "),
    "st_col_method": ("🧪 Metóda", "🧪 Method"),
    "st_col_count": ("Počet", "Count"),
    "st_col_improved": ("✅ Zlepšilo", "✅ Improved"),
    "st_col_kept": ("🟢 Ostalo OK", "🟢 Stayed OK"),
    "st_col_worse": ("🔴 Zhoršilo", "🔴 Got worse"),
    "st_col_still": ("⚪ Stále FAILED", "⚪ Still FAILED"),
    "st_col_unknown": ("❔ Neúplné dáta", "❔ Incomplete"),
    "st_col_success": ("🎯 Úspešnosť", "🎯 Success rate"),
    "st_col_help": ("💊 Pomoc pri FAILED", "💊 Help when FAILED"),
    "st_col_after_pass": ("📈 PASSED po recovery", "📈 PASSED after recovery"),
    "st_total": ("Σ Spolu", "Σ Total"),
    "st_summary": ("📊 Zásahov: {n} | z toho HV stability testov: {h} | Modulov: {m} | Vyhodnotených: {e}",
                   "📊 Interventions: {n} | of which HV stability tests: {h} | Modules: {m} | Evaluated: {e}"),
    "st_legend": ("ℹ️ Úspešnosť zahŕňa aj „Ostalo OK“ (moduly OK už pred zásahom). "
                  "O účinnosti metódy vypovedá najmä „Pomoc pri FAILED“ = zlepšilo / (zlepšilo + stále FAILED). "
                  "Pozn.: Udalosti nie sú nezávislé a metódy sa nenasadzujú náhodne — ide o popisný prehľad pozorovaní.",
                  "ℹ️ Success rate also includes 'Stayed OK' (modules already OK before intervention). "
                  "Method efficacy is best reflected by 'Help when FAILED' = improved / (improved + still FAILED). "
                  "Note: Events are not independent and methods are not assigned randomly — this is an observational summary."),
    "st_no_data": ("Žiadne recovery zásahy v načítaných dátach.", "No recovery interventions in the loaded data."),
    "st_detail_frame": (" 🗂 Detail zásahov vybranej metódy ", " 🗂 Interventions of the selected method "),
    "st_d_sn": ("Modul (SN)", "Module (SN)"),
    "st_d_date": ("Dátum zásahu", "Intervention date"),
    "st_d_method": ("Pôvodný názov metódy", "Original method name"),
    "st_d_before": ("Test pred", "Test before"),
    "st_d_after": ("Test po", "Test after"),
    "st_d_result": ("Výsledok", "Result"),
    "st_d_file": ("Súbor testu", "Test file"),
    "st_m_cell": ("📋 Kopírovať túto bunku", "📋 Copy this cell"),
    "st_m_sn": ("📋 Kopírovať SN", "📋 Copy SN"),
    "st_m_raw": ("📋 Kopírovať pôvodný názov metódy", "📋 Copy original method name"),
    "st_m_main": ("📋 Kopírovať hlavný názov metódy", "📋 Copy main method name"),
    "st_m_file": ("📄 Kopírovať názov súboru", "📄 Copy file name"),
    "st_m_rows": ("📑 Kopírovať vybrané riadky", "📑 Copy selected rows"),
    "st_m_open": ("🔍 Otvoriť test v Json inspectore", "🔍 Open test in Json inspector"),
    "st_m_open_before": ("⏮ Otvoriť test PRED zásahom", "⏮ Open test BEFORE intervention"),
    "st_m_open_after": ("⏭ Otvoriť test PO zásahu", "⏭ Open test AFTER intervention"),
    "st_m_method": ("📋 Kopírovať názov metódy", "📋 Copy method name"),
    "st_copied": ("✔ Skopírované: {v}", "✔ Copied: {v}"),
    "st_no_file": ("Súbor testu sa nenašiel.", "Test file not found."),
    "st_res_improved": ("✅ zlepšilo", "✅ improved"),
    "st_res_kept": ("🟢 ostalo OK", "🟢 stayed OK"),
    "st_res_worse": ("🔴 zhoršilo", "🔴 got worse"),
    "st_res_still": ("⚪ stále FAILED", "⚪ still FAILED"),
    "st_res_unknown": ("❔ neúplné dáta", "❔ incomplete"),
}


# spätné vyhľadávanie: text (sk aj en) -> kľúč; používa sa pri prepnutí jazyka
REV = {}


for _k, _v in TR.items():
    for _t in _v:
        REV.setdefault(_t, _k)


# Vráti text pre daný kľúč v aktuálnom jazyku (voliteľne s dosadením hodnôt cez format).
def tr(key, **kw):
    entry = TR.get(key)
    if entry is None:
        return key
    text = entry[_LANG_IDX.get(LANG, 0)]
    return text.format(**kw) if kw else text


# Prepne aktuálny jazyk (premenná LANG patrí tomuto modulu, preto sa mení tu).
def set_lang(code):
    global LANG
    LANG = code
