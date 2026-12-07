#!/usr/bin/python
"""
Funkcie pre Gazda GUI (záložka „Funkcie“) – dajú sa spustiť aj z príkazového riadku.

Pravidlá, aby sa funkcia dala spustiť z GUI:
  * Funkcia, ktorej meno nezačína na "_", sa zobrazí v zozname v GUI.
    Pomocné funkcie pomenujte s podčiarkovníkom (napr. _get_testdata).
  * GUI doplní parametre podľa ICH MENA (nemusíte ich zadávať):
        client          prihlásený klient itkdb
        verbose         True
        args            argparse.Namespace(verbose=True)
        bad_connection  príznak zlého spojenia (staré použitie, radšej nechajte vyhodiť chybu)
        w_data          zoznam, do ktorého sa dajú ukladať dáta pre GUI
        data            práve načítaný JSON zo záložky Json inspector
        out_dir         priečinok s dátami z Nastavení (alias: data_folder)
        log             funkcia log("text") – vypíše riadok do výstupného poľa v GUI
    Všetky ostatné parametre zadáva používateľ v poli „Argumenty“ (texty v úvodzovkách),
    alebo sa použije ich predvolená hodnota.
  * Čo funkcia vráti (return) alebo vypíše (print/log), uvidíte vo výstupnom poli.
  * Chyby nechajte vyhodiť (raise) – GUI ich zobrazí aj s detailom.
  * Vo funkcii nevolajte sys.exit(), input() ani parser.parse_args().
"""
import copy
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
import itkdb

# Zistenie adresára aplikácie aj pre funkcie.py
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Definovanie priečinka pre dáta (z GUI sa použije priečinok z Nastavení)
DATA_MODULE_JSINS = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_MODULE_JSINS, exist_ok=True)

# Typy testov, ktoré sa sťahujú: názov -> True, ak sa ukladá len test, ktorý má výsledky (results)
WANTED_TESTS = {
    "ATLAS18_RECOVERY": False,
    "MODULE_IV_PS_V1": True,
    "MODULE_IV_PS_BONDED": True,
    "MODULE_IV_AMAC": True,
}


def _get_cdata(line, fields):
    """Spracuje riadok oddelený čiarkami a vráti slovník {pole: hodnota} (pomocná funkcia)."""
    values = line.strip().split(',')
    cdata = {}
    for f in range(len(fields)):
        cdata[fields[f]] = values[f]
    return cdata


def _get_testdata(client, test_id, log=print):
    """Stiahne detail testu z ITk. Pri zakázanom prístupe (Forbidden) vyhodí chybu, pri iných chybách vráti None."""
    try:
        return client.get('getTestRun', json={'testRun': test_id})
    except Exception as e:
        if type(e).__name__ == 'Forbidden':
            raise
        log(f"  Skipping test run {test_id}: {e}")
        return None


def get_components(client, batch_id="69d65f28b3d4daa62c2efdca", out_dir=DATA_MODULE_JSINS,
                   w_data=None, verbose=False, log=print):
    """
Stiahne testy všetkých komponentov z jednej dávky a uloží ich ako JSON súbory (SN_TYP_ID.json).

Čo vložiť do funkcie (vstupné parametre):
    - client, w_data, out_dir, verbose, log: doplní GUI samo (out_dir je priečinok z Nastavení).
    - batch_id (str, voliteľné): ID dávky v ITk databáze (predvolená je produkčná dávka CUNI).
      Napr.: "69d65f28b3d4daa62c2efdca"

Vráti krátky súhrn (počet uložených testov a preskočených komponentov).
"""
    # iPRODUCTION_CUNI
    os.makedirs(out_dir, exist_ok=True)
    batch = client.get('getBatch', json={"id": batch_id})

    saved = skipped = 0
    for item in batch["components"]:
        sn = item['serialNumber']
        log(sn)
        try:
            testruns = client.get('listTestRunsByComponent', json={"filterMap": {'serialNumber': sn}})
        except Exception as e:
            if type(e).__name__ == 'Forbidden':
                raise
            if verbose:
                log(str(e))
            log(" Skipping: did not find the test runs ")
            skipped += 1
            continue

        for testrun in testruns:
            code = testrun['testType']['code']
            if code not in WANTED_TESTS:
                continue
            test_id = testrun['id']
            test_data = _get_testdata(client, test_id, log)
            if test_data is None:
                continue
            if WANTED_TESTS[code] and test_data.get('results') is None:
                continue
            if code == 'MODULE_IV_PS_BONDED' and w_data is not None:
                w_data.append(test_data)
            out_json = os.path.join(out_dir, f"{sn}_{code}_{test_id}.json")
            with open(out_json, 'w') as f2:
                json.dump(test_data, f2, indent=2)
            saved += 1

    return f"Stiahnuté testy: {saved}, preskočené komponenty: {skipped}"


# ---------------------------------------------------------------------------
# Kompresia HVSTABILITY súborov (priemerovanie po q bodoch)
# ---------------------------------------------------------------------------
SERIES_KEYS = ("CURRENT_RMS", "CURRENT", "AMAC_CURRENT_RANGE", "AMAC_NTCpb",
               "AMAC_NTCx", "AMAC_NTCy", "AMAC_PTAT", "PS_CURRENT", "PS_VOLTAGE")
DISCRETE_KEYS = ("AMAC_CURRENT_RANGE",)   # namiesto priemeru sa berie najčastejšia hodnota


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _compress_mean(values, q):
    """Priemer z každých q po sebe idúcich hodnôt (nečíselné hodnoty sa ignorujú)."""
    out = []
    for i in range(0, len(values), q):
        chunk = [v for v in values[i:i + q] if _is_num(v)]
        out.append(sum(chunk) / len(chunk) if chunk else None)
    return out


def _compress_mode(values, q):
    """Najčastejšia hodnota z každých q po sebe idúcich hodnôt."""
    out = []
    for i in range(0, len(values), q):
        chunk = [v for v in values[i:i + q] if v is not None]
        out.append(Counter(chunk).most_common(1)[0][0] if chunk else None)
    return out


def _resample_timestamps(ts, n_out):
    """n_out časov rovnomerne po celom rozsahu (prvý a posledný ostávajú)."""
    if not ts or n_out <= 0:
        return []
    if len(ts) <= n_out:          # nedostatok bodov: nič nezdvojovať, nechať ako je
        return list(ts)
    if n_out == 1:
        return [ts[0]]
    last = len(ts) - 1
    return [ts[round(k * last / (n_out - 1))] for k in range(n_out)]


def _iter_series(results):
    """Yield (názov, hodnota, setter) pre results ako dict aj ako zoznam {name, value}."""
    if isinstance(results, dict):
        for k, v in list(results.items()):
            yield k, v, (lambda new, k=k: results.__setitem__(k, new))
    elif isinstance(results, list):
        for item in results:
            if isinstance(item, dict) and "value" in item:
                name = item.get("name") or item.get("key") or item.get("id")
                if name is not None:
                    yield name, item["value"], (lambda new, item=item: item.__setitem__("value", new))


def _scale_measure_interval(obj, q, path=""):
    """Vynásobí q kľúč 'measure interval' (kdekoľvek v JSON) a vráti zoznam zmien."""
    changes = []
    if isinstance(obj, dict):
        for key, val in obj.items():
            norm = re.sub(r"[^a-z]", "", str(key).lower())
            here = f"{path}/{key}"
            if "interval" in norm and ("meas" in norm or "mess" in norm) and _is_num(val):
                obj[key] = val * q
                changes.append((here, val, obj[key]))
                continue
            changes += _scale_measure_interval(val, q, here)
    elif isinstance(obj, list) and len(obj) < 1000:
        for i, item in enumerate(obj):
            changes += _scale_measure_interval(item, q, f"{path}[{i}]")
    return changes


def _set_property(comp, key, value):
    """Nastaví (alebo pridá) property v zázname; properties môžu byť dict aj zoznam {code, name, value}."""
    props = comp.get("properties")
    if isinstance(props, list):
        for item in props:
            if isinstance(item, dict) and str(item.get("code") or item.get("name") or "").upper() == key:
                item["value"] = value
                return
        props.append({"code": key, "name": key, "value": value})
        return
    if not isinstance(props, dict):
        props = comp["properties"] = {}
    props[key] = value


def _compress_hv_file(file_path, q, log=print, time_shift=0):
    """Skomprimuje jeden HVSTABILITY JSON a uloží ho ako <meno>-comp.json (pomocná funkcia)."""
    with file_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    comp = copy.deepcopy(data)
    results = comp.get("results")
    lengths = {}
    ts_entry = None

    for name, val, setter in _iter_series(results):
        if name == "timestamp":
            ts_entry = (val, setter)
            continue
        if name not in SERIES_KEYS or not isinstance(val, list) or not val:
            continue
        new = _compress_mode(val, q) if name in DISCRETE_KEYS else _compress_mean(val, q)
        setter(new)
        lengths[name] = len(new)
        log(f"  {name}: {len(val)} -> {len(new)}")

    if ts_entry and lengths:
        ts, ts_setter = ts_entry
        n_out = next(iter(lengths.values()))
        if len(set(lengths.values())) > 1:
            log(f"  POZOR: série majú rôzne dĺžky: {lengths}")
        new_ts = _resample_timestamps(ts, n_out)
        if time_shift:
            if all(_is_num(t) for t in new_ts):
                new_ts = [t + time_shift for t in new_ts]
            else:
                log("  POZOR: timestamp nie je číselný, posun sa v ňom nepoužil.")
        ts_setter(new_ts)
        if ts and new_ts:
            log(f"  timestamp: {len(ts)} -> {len(new_ts)} | {ts[0]}..{ts[-1]} -> {new_ts[0]}..{new_ts[-1]}")

    changes = _scale_measure_interval(comp, q)
    for p, old, new in changes:
        log(f"  {p}: {old} -> {new}")
    if not changes:
        log("  POZOR: kľúč pre measure interval sa nenašiel.")

    # MEASUREMENT_COUNT musí sedieť s novým počtom bodov
    if lengths:
        n_new = next(iter(lengths.values()))
        for holder in (comp.get("properties"), comp):
            if isinstance(holder, dict) and "MEASUREMENT_COUNT" in holder:
                log(f"  MEASUREMENT_COUNT: {holder['MEASUREMENT_COUNT']} -> {n_new}")
                holder["MEASUREMENT_COUNT"] = n_new

    # Posun času komprimovaného priebehu (GUI ho pripočíta k osi X, aby sa nekryl s originálom)
    if time_shift and lengths:
        _set_property(comp, "COMP_TIME_OFFSET", time_shift)
        log(f"  COMP_TIME_OFFSET: {time_shift} s")

    out = file_path.with_name(f"{file_path.stem}-comp{file_path.suffix}")
    with out.open("w", encoding="utf-8") as f:
        json.dump(comp, f, indent=2)
    log(f"  Vytvorený súbor: {out.name}")
    return out


def compress_hvstability(out_dir=DATA_MODULE_JSINS, q=100, path=None, time_shift=1, log=print):
    """
Skomprimuje HVSTABILITY JSON súbory: z každých q meraní spraví jeden priemer (AMAC_CURRENT_RANGE
najčastejšiu hodnotu), prepočíta časy, measure interval (krát q) a MEASUREMENT_COUNT.
Výsledok uloží vedľa originálu ako <meno>-comp.json. Pôvodné súbory sa nemenia.
Staré -comp.json súbory (v priečinku, resp. k danému súboru) sa najprv zmažú a vytvoria sa nové.
Spracujú sa len súbory, ktoré majú v mene HVSTABILITY.

Čo vložiť do funkcie (vstupné parametre):
    - out_dir, log: doplní GUI samo (out_dir je priečinok s dátami z Nastavení).
    - q (int, voliteľné): počet meraní spriemerovaných do jedného bodu (predvolené 100). Napr.: 50
    - path (str, voliteľné): cesta k jednému súboru alebo priečinku; bez nej sa použije priečinok z Nastavení.
      Napr.: 100, "/cesta/k/HVSTABILITY_xyz.json"
    - time_shift (číslo, voliteľné): o koľko sekúnd neskôr sa zobrazí komprimovaný priebeh (predvolené 1),
      aby sa v grafe nekryl s originálom. Zapíše sa do timestamp a do property COMP_TIME_OFFSET (0 = bez posunu).

Vráti súhrn (počet skomprimovaných, preskočených a chybných súborov).
"""
    if not _is_num(q) or int(q) != q or q <= 0:
        raise ValueError("Parameter q musí byť kladné celé číslo.")
    q = int(q)
    if not _is_num(time_shift):
        raise ValueError(f"Parameter time_shift musí byť číslo (zadané: {time_shift!r}).")

    target = Path(path) if path else Path(out_dir)
    if not target.exists():
        raise FileNotFoundError(f"Nenájdené: {target}")

    if target.is_file():
        candidates = [target]
        old_comps = [] if target.stem.endswith("-comp") else \
            [target.with_name(f"{target.stem}-comp{target.suffix}")]
    else:
        candidates = sorted(target.glob("*.json"))
        old_comps = sorted(target.glob("*-comp.json"))

    deleted = 0
    for old in old_comps:
        if old.exists():
            old.unlink()
            deleted += 1
            log(f"Zmazané: {old.name}")

    files, skipped = [], 0
    for p in candidates:
        if p.stem.endswith("-comp") or "HVSTABILITY" not in p.name.upper():
            skipped += 1
            continue
        files.append(p)

    done = failed = 0
    for p in files:
        log(f"=== {p.name}")
        try:
            _compress_hv_file(p, q, log, time_shift)
            done += 1
        except Exception as e:
            failed += 1
            log(f"  CHYBA: {e}")

    return (f"Skomprimované: {done}, preskočené (nie HVSTABILITY): {skipped}, "
            f"chyby: {failed}, zmazané staré -comp: {deleted}")


def del_comp(out_dir=DATA_MODULE_JSINS, path=None, log=print):
    """
Zmaže skomprimované súbory <meno>-comp.json vytvorené funkciou compress_hvstability.
Pôvodné (necomprimované) súbory sa nikdy nemažú.

Čo vložiť do funkcie (vstupné parametre):
    - out_dir, log: doplní GUI samo (out_dir je priečinok s dátami z Nastavení).
    - path (str, voliteľné): cesta k jednému pôvodnému súboru (zmaže sa len jeho -comp) alebo k priečinku
      (zmažú sa všetky -comp.json v ňom); bez nej sa použije priečinok z Nastavení.
      Napr.: "/cesta/k/HVSTABILITY_xyz.json"

Vráti súhrn (počet zmazaných súborov).
"""
    target = Path(path) if path else Path(out_dir)
    if not target.exists():
        raise FileNotFoundError(f"Nenájdené: {target}")

    if target.is_file():
        if target.stem.endswith("-comp"):
            old_comps = [target]
        else:
            old_comps = [target.with_name(f"{target.stem}-comp{target.suffix}")]
    else:
        old_comps = sorted(target.glob("*-comp.json"))

    deleted = failed = 0
    for old in old_comps:
        if not old.exists():
            continue
        try:
            old.unlink()
            deleted += 1
            log(f"Zmazané: {old.name}")
        except Exception as e:
            failed += 1
            log(f"CHYBA pri mazaní {old.name}: {e}")

    return f"Zmazané -comp súbory: {deleted}, chyby: {failed}"


def _main(client, args):
    """Vstupný bod pre príkazový riadok."""
    if args.verbose:
        print(" calling the <get_components> now ")
    return get_components(client, verbose=args.verbose)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Create local database of modules')
    parser.add_argument('-v', '--verbose', dest='verbose', action="store_true", help='To write more processing details')
    args = parser.parse_args()

    client = itkdb.Client()  # expires_after=dict(days=1) )
    client.user._access_code1 = "0"
    client.user._access_code2 = "0"
    client.user.authenticate()

    print(_main(client, args))
