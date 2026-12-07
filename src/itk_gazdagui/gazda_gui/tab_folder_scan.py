"""Načítanie JSON súborov z priečinka a vykreslenie stromu (filtre, zoradenie)."""

import json
import os
from datetime import datetime

from .i18n import ORDER_CODES, SORT_CODES, STATUS_CODES, tr
from .data_utils import extract_serial_number, parse_date
from .extractors import is_hv_stability_record


# Načítanie JSON súborov z priečinka a vykreslenie stromu (filtre, zoradenie).
class FolderScanMixin:
    # Vráti interný kód vybraného filtra stavu (all / passed / failed).
    def get_status_code(self):
        i = self.status_combo.current()
        return STATUS_CODES[i] if 0 <= i < len(STATUS_CODES) else "all"

    # Vráti interný kód vybraného stĺpca zoradenia.
    def get_sort_code(self):
        i = self.sort_combo.current()
        return SORT_CODES[i] if 0 <= i < len(SORT_CODES) else "date"

    # Vráti interný kód smeru zoradenia (asc / desc).
    def get_order_code(self):
        i = self.order_combo.current()
        return ORDER_CODES[i] if 0 <= i < len(ORDER_CODES) else "desc"

    # Nastaví zoradenie podľa stĺpca (opakované kliknutie prepne smer).
    def set_sort_column(self, col_code):
        if self.get_sort_code() == col_code:
            self.order_combo.current(1 if self.get_order_code() == "asc" else 0)
        else:
            self.sort_combo.current(SORT_CODES.index(col_code))
            self.order_combo.current(0)
        self.refresh_tree_display()

    # Prehľadá priečinok s dátami, načíta JSON súbory a obnoví tabuľku.
    def scan_folder_json_files(self):
        folder_path = self.folder_path_var.get().strip()
        self.raw_folder_data.clear()

        if not os.path.exists(folder_path):
            self.refresh_tree_display()
            self.refresh_stats()
            msg = tr("err_folder_missing", p=folder_path)
            self.stats_label.config(text=msg, bootstyle="danger")
            self._update_settings_data_count(status_msg=msg)
            return

        json_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.json')]

        if not json_files:
            self.refresh_tree_display()
            self.refresh_stats()
            msg = tr("err_no_json", p=folder_path)
            self.stats_label.config(text=msg, bootstyle="warning")
            self._update_settings_data_count(0, 0)
            return

        for filename in json_files:
            full_path = os.path.join(folder_path, filename)
            test_type_str = "N/A"
            tt_code = ""
            tt_name = ""
            date_display = "N/A"
            date_dt = datetime.min
            passed_status = None
            serial_number = None
            is_hv_stab = False
            method_val = None
            is_recovery = False

            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if isinstance(data, dict):
                    serial_number = extract_serial_number(data, filename)
                    if not serial_number or serial_number == "N/A":
                        serial_number = tr("unknown_module")

                    is_hv_stab = is_hv_stability_record(data, filename)

                    tt = data.get("testType")
                    if isinstance(tt, dict):
                        tt_code = str(tt.get("code", ""))
                        tt_name = str(tt.get("name", ""))
                        test_type_str = f"{tt_code} - {tt_name}" if tt_code and tt_name else (tt_code or tt_name or "N/A")
                    elif isinstance(tt, str):
                        test_type_str = tt
                        tt_name = tt
                    else:
                        for known in ["HVSTABILITY", "MODULE_IV_AMAC", "ATLAS18_RECOVERY", "MODULE_IV_PS_V1", "MODULE_IV_PS_BONDED"]:
                            if known in filename:
                                test_type_str = known
                                tt_code = known
                                break

                    raw_date = data.get("date") or data.get("cts") or "N/A"
                    date_display, date_dt = parse_date(raw_date)
                    passed_status = data.get("passed")

                    # METHOD z results (zoznam {"code": "METHOD", "value": ...} alebo slovník)
                    res = data.get("results")
                    if isinstance(res, list):
                        for item in res:
                            if isinstance(item, dict) and str(item.get("code", "")).upper() == "METHOD":
                                method_val = item.get("value")
                    elif isinstance(res, dict):
                        for k, v in res.items():
                            if str(k).upper() == "METHOD":
                                method_val = v
                    if method_val is not None:
                        method_val = str(method_val).strip() or None
                    is_recovery = (not is_hv_stab) and (
                        method_val is not None
                        or "recovery" in tt_code.lower()
                        or "recovery" in tt_name.lower()
                        or "recovery" in filename.lower()
                    )

            except Exception:
                serial_number = filename.split("_")[0] if "_" in filename else tr("load_error_module")
                test_type_str = tr("file_error")

            if not serial_number:
                serial_number = tr("unknown_module")

            file_record = {
                "filename": filename,
                "full_path": full_path,
                "test_type": test_type_str,
                "tt_code": tt_code,
                "tt_name": tt_name,
                "date": date_display,
                "date_dt": date_dt,
                "passed": passed_status,
                "sn": serial_number,
                "is_hv_stability": is_hv_stab,
                "method": method_val,
                "is_recovery": is_recovery
            }

            if serial_number not in self.raw_folder_data:
                self.raw_folder_data[serial_number] = []
            self.raw_folder_data[serial_number].append(file_record)

        self._update_settings_data_count(len(json_files), len(self.raw_folder_data))
        self.refresh_tree_display()
        self.refresh_stats()

    # Prekreslí tabuľku testov podľa vyhľadávania, filtrov a zoradenia (zoskupené podľa modulu).
    def refresh_tree_display(self):
        # zapamätá si rozbalené moduly (podľa SN), aby sa po prekreslení nezbalili
        open_sns = {
            self.tree_folder.item(i, "tags")[1]
            for i in self.tree_folder.get_children()
            if self.tree_folder.item(i, "open") and len(self.tree_folder.item(i, "tags")) >= 2
        }
        for item in self.tree_folder.get_children():
            self.tree_folder.delete(item)

        if not self.raw_folder_data:
            return

        search_query = self.search_var.get().strip().lower()
        filter_status = self.get_status_code()
        filter_recovery = self.filter_recovery_var.get()
        filter_hvstability = self.filter_hvstability_var.get()
        sort_by = self.get_sort_code()
        reverse_order = self.get_order_code() == "desc"

        total_files = 0
        total_passed = 0
        total_failed = 0
        total_unknown = 0
        displayed_modules_count = 0

        filtered_modules = {}

        for sn, records in self.raw_folder_data.items():
            if filter_recovery:
                has_recovery = any(
                    "recovery" in r["tt_code"].lower() or
                    "recovery" in r["tt_name"].lower() or
                    "recovery" in r["test_type"].lower()
                    for r in records
                )
                if not has_recovery:
                    continue

            if filter_hvstability:
                has_hv_stab = any(
                    r.get("is_hv_stability") or
                    "hvstability" in r["tt_code"].lower() or
                    "hvstability" in r["tt_name"].lower() or
                    "stability" in r["test_type"].lower()
                    for r in records
                )
                if not has_hv_stab:
                    continue

            matching_records = []
            if search_query:
                sn_matches = search_query in sn.lower()
                for rec in records:
                    if (sn_matches or
                        search_query in rec["filename"].lower() or
                        search_query in rec["test_type"].lower() or
                        search_query in rec["tt_code"].lower() or
                        search_query in rec["tt_name"].lower()):
                        matching_records.append(rec)
            else:
                matching_records = list(records)

            if not matching_records:
                continue

            mod_passed = sum(1 for r in matching_records if r["passed"] is True or str(r["passed"]).lower() == "true")
            mod_failed = sum(1 for r in matching_records if r["passed"] is False or str(r["passed"]).lower() == "false")
            mod_total = len(matching_records)

            if filter_status == "passed" and (mod_failed > 0 or mod_passed < mod_total):
                continue
            if filter_status == "failed" and mod_failed == 0:
                continue

            filtered_modules[sn] = matching_records

        # Vráti kľúč na zoradenie modulov podľa zvoleného kritéria.
        def get_module_sort_key(sn_key):
            records = filtered_modules[sn_key]
            if sort_by == "date":
                return max((r["date_dt"] for r in records), default=datetime.min)
            elif sort_by == "type":
                return records[0]["test_type"] if records else ""
            elif sort_by == "filename":
                return records[0]["filename"] if records else ""
            else:
                return sn_key

        sorted_sn_list = sorted(filtered_modules.keys(), key=get_module_sort_key, reverse=reverse_order)

        for sn in sorted_sn_list:
            records = filtered_modules[sn]

            if sort_by == "date":
                records = sorted(records, key=lambda x: x["date_dt"], reverse=reverse_order)
            elif sort_by == "type":
                records = sorted(records, key=lambda x: x["test_type"], reverse=reverse_order)
            elif sort_by == "filename":
                records = sorted(records, key=lambda x: x["filename"], reverse=reverse_order)

            mod_passed = sum(1 for r in records if r["passed"] is True or str(r["passed"]).lower() == "true")
            mod_failed = sum(1 for r in records if r["passed"] is False or str(r["passed"]).lower() == "false")
            mod_total = len(records)

            total_files += mod_total
            total_passed += mod_passed
            total_failed += mod_failed
            total_unknown += (mod_total - mod_passed - mod_failed)
            displayed_modules_count += 1

            if mod_failed > 0:
                mod_status = tr("mod_failed", p=mod_passed, t=mod_total)
            elif mod_passed == mod_total and mod_total > 0:
                mod_status = f"✓ ALL PASSED ({mod_passed}/{mod_total})"
            else:
                mod_status = f"? INCOMPLETE ({mod_passed}/{mod_total})"

            all_checked = all(r["full_path"] in self.checked_paths for r in records)
            some_checked = any(r["full_path"] in self.checked_paths for r in records)
            parent_chk = "☑" if all_checked else ("☒" if some_checked else "☐")

            parent_node = self.tree_folder.insert(
                "",
                "end",
                text=tr("module_node", sn=sn),
                values=(parent_chk, tr("n_tests", n=mod_total), "", "", mod_status),
                open=sn in open_sns,
                tags=("module_parent", sn)
            )

            for rec in records:
                p_stat = rec["passed"]
                if p_stat is True or str(p_stat).lower() == "true":
                    status_text = tr("row_pass")
                    tag = "passed"
                elif p_stat is False or str(p_stat).lower() == "false":
                    status_text = tr("row_fail")
                    tag = "failed"
                else:
                    status_text = "? UNKNOWN"
                    tag = "unknown"

                child_chk = "☑" if rec["full_path"] in self.checked_paths else "☐"

                self.tree_folder.insert(
                    parent_node,
                    "end",
                    text="",
                    values=(child_chk, rec["filename"], rec["test_type"], rec["date"], status_text),
                    tags=(tag, rec["full_path"], sn)
                )

        self.apply_theme_colors()

        self.stats_label.config(
            text=tr("stats", m=displayed_modules_count, f=total_files, p=total_passed, fa=total_failed, u=total_unknown),
            bootstyle="info"
        )

    # Prepíše zaškrtávacie políčka (☑ / ☒ / ☐) priamo v existujúcich riadkoch podľa checked_paths.
    # Strom sa neprestavuje, takže rozbalené moduly zostanú rozbalené.
    def _sync_checkboxes(self):
        for parent_id in self.tree_folder.get_children():
            states = []
            for cid in self.tree_folder.get_children(parent_id):
                ctags = self.tree_folder.item(cid, "tags")
                checked = len(ctags) >= 2 and ctags[1] in self.checked_paths
                states.append(checked)
                self.tree_folder.set(cid, "chk", "☑" if checked else "☐")
            if states and all(states):
                self.tree_folder.set(parent_id, "chk", "☑")
            elif any(states):
                self.tree_folder.set(parent_id, "chk", "☒")
            else:
                self.tree_folder.set(parent_id, "chk", "☐")
