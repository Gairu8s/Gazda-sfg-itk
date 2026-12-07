"""Výpočty štatistiky metód (bez rozhrania)."""

import math

from .external import mg
from .settings import SETTINGS
from .i18n import tr
from .extractors import _to_pass


# Výpočty štatistiky metód (bez rozhrania).
class StatsComputeMixin:
    # Odhad pre dolný graf v mosaic – deleguje na StatEstimator.stat v modulegazda
    # a odovzdá registrované parametre zo SETTINGS["stat_params"].
    @staticmethod
    def stat(probability, total, incomplete, **kwargs):
        params = dict(SETTINGS.get("stat_params", {}))
        params.update(kwargs)
        if mg is not None and hasattr(mg, "StatEstimator") and hasattr(mg.StatEstimator, "stat"):
            return mg.StatEstimator.stat(probability, total, incomplete, **params)
        if mg is not None and callable(getattr(mg, "stat", None)):
            return mg.stat(probability, total, incomplete, **params)

        if total <= 0:
            return 0.0
        exclude_inc = params.get("exclude_incomplete", True)
        n = max(0, total - incomplete) if exclude_inc else total
        if n <= 0:
            return 0.0
        lower, _ = StatsComputeMixin.wilson_interval(probability, n, z=params.get("z", 1.96))
        return lower

    # Vráti (lower_pct, upper_pct) – dolnú a hornú hranicu Wilsonovho intervalu v % (0.0 .. 100.0).
    @staticmethod
    def wilson_interval(probability, n, z=None):
        if z is None:
            z = SETTINGS.get("stat_params", {}).get("z", 1.96)
        if mg is not None and hasattr(mg, "StatEstimator") and hasattr(mg.StatEstimator, "wilson_interval"):
            return mg.StatEstimator.wilson_interval(probability, n, z=z)

        if n <= 0:
            return 0.0, 0.0
        p = min(max(float(probability), 0.0), 1.0)
        z_val = float(z)
        z2 = z_val * z_val
        denom = 1.0 + z2 / n
        center = p + z2 / (2.0 * n)
        margin = z_val * math.sqrt(max(0.0, (p * (1.0 - p) / n) + (z2 / (4.0 * n * n))))
        lower = max(0.0, (center - margin) / denom) * 100.0
        upper = min(1.0, (center + margin) / denom) * 100.0
        return lower, upper

    # Vráti množinu normalizovaných názvov ignorovaných testov / metód.
    def _get_ignored_tests(self):
        raw = self.stats_ignore_text.get("1.0", "end-1c") if hasattr(self, "stats_ignore_text") else SETTINGS.get("ignored_tests", "")
        ignored = set()
        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            for part in line.split(","):
                norm = self._norm_method(part)
                if norm:
                    ignored.add(norm)
        return ignored

    # Zistí, či je záznam testu (alebo metódy) zaradený medzi ignorované položky.
    def _is_ignored_record(self, rec, ignored_set, mapping=None):
        if not ignored_set:
            return False
        raw_method = tr("st_hv_name") if rec.get("is_hv_stability") else (rec.get("method") or "")
        canon_method = mapping.get(self._norm_method(raw_method), raw_method) if (mapping and raw_method) else raw_method
        candidates = [
            rec.get("test_type"),
            rec.get("tt_code"),
            rec.get("tt_name"),
            rec.get("filename"),
            raw_method,
            canon_method,
        ]
        for cand in candidates:
            if cand:
                norm = self._norm_method(cand)
                if norm in ignored_set or any(ign in norm for ign in ignored_set):
                    return True
        return False

    # Zjednotí názov metódy na porovnávanie (malé písmená, jedna medzera medzi slovami).
    @staticmethod
    def _norm_method(name):
        return " ".join(str(name).lower().split())

    # Z textu "a = b = c" (jedna skupina na riadok) vytvorí slovník {normalizovaný názov: hlavný názov}.
    def _parse_method_aliases(self, text):
        mapping = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            names = [n.strip() for n in line.split("=") if n.strip()]
            for n in names:
                mapping[self._norm_method(n)] = names[0]
        return mapping

    # Vyhodnotí každý recovery zásah: porovná najbližší test pred ním a po ňom (I-V / HV stability).
    # Vráti (zoznam zásahov, počet modulov s recovery, počet HV stability testov).
    def compute_method_statistics(self, scope="all"):
        mapping = self._parse_method_aliases(self.stats_alias_text.get("1.0", "end-1c"))
        ignored = self._get_ignored_tests()
        events, modules, hv_count = [], set(), 0

        include_hv = self.stats_include_hv_var.get()
        hv_name = tr("st_hv_name")

        for sn, records in self.raw_folder_data.items():
            recs = [r for r in records if not self._is_ignored_record(r, ignored, mapping)]
            recs = sorted(recs, key=lambda r: r["date_dt"])
            hv_tests = [r for r in recs if r.get("is_hv_stability")]
            hv_count += len(hv_tests)
            recoveries = [r for r in recs if r.get("is_recovery")]
            interventions = [(r, False) for r in recoveries]
            if include_hv:
                interventions += [(r, True) for r in hv_tests]
            if not interventions:
                continue
            modules.add(sn)
            refs = [r for r in recs if not r.get("is_recovery") and _to_pass(r["passed"]) is not None]
            if scope == "last":
                last = {}
                for item in sorted(interventions, key=lambda x: x[0]["date_dt"]):
                    last[item[1]] = item
                interventions = list(last.values())

            for rv, is_hv in interventions:
                raw = hv_name if is_hv else (rv.get("method") or "N/A")
                norm = self._norm_method(raw)
                canon = mapping.get(norm, raw)
                if self._norm_method(canon) in ignored or any(ign in self._norm_method(canon) for ign in ignored):
                    continue
                others = [r for r in refs if r["full_path"] != rv["full_path"]]
                before = [r for r in others if r["date_dt"] < rv["date_dt"]]
                after = [r for r in others if r["date_dt"] > rv["date_dt"]]
                b = _to_pass(before[-1]["passed"]) if before else None
                a = _to_pass(after[0]["passed"]) if after else None

                if a is None or b is None:
                    outcome = "unknown"
                elif not b and a:
                    outcome = "improved"
                elif b and a:
                    outcome = "kept"
                elif b and not a:
                    outcome = "worse"
                else:
                    outcome = "still"

                events.append({
                    "key": self._norm_method(canon), "method": canon, "raw": raw, "sn": sn,
                    "date": rv["date"], "before": b, "after": a, "outcome": outcome,
                    "file": rv["filename"], "path": rv["full_path"],
                    "before_path": before[-1]["full_path"] if before else None,
                    "after_path": after[0]["full_path"] if after else None,
                })
        return events, len(modules), hv_count
