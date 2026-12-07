"""Grafy z vybraných súborov v priečinku."""

import json
import os
from tkinter import messagebox

from .i18n import tr
from .data_utils import extract_serial_number, parse_date
from .extractors import extract_hv_stability_data, extract_iv_data_from_results, is_hv_stability_record


# Grafy z vybraných súborov v priečinku.
class FolderPlotsMixin:
    # Načíta označené JSON súbory a roztriedi ich na I-V krivky, recovery záznamy a HV stability záznamy.
    def _collect_plot_records(self, file_paths):
        iv_curves, recovery_notes, hv_records = [], [], []

        for path in file_paths:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                filename = os.path.basename(path)
                date_str, date_dt = parse_date(data.get("date") or data.get("cts") or "N/A")
                base = {
                    "sn": extract_serial_number(data, filename),
                    "date": date_str,
                    "date_dt": date_dt,
                    "passed": data.get("passed"),
                    "filename": filename,
                }

                # HV stability záznam
                if is_hv_stability_record(data, filename):
                    hv = extract_hv_stability_data(data)
                    if hv:
                        hv_records.append({**base, "hv": hv})
                        continue

                # I-V krivka (napätie + prúd)
                results = data.get("results", [])
                voltage_vals, current_vals, vbd_val, _, _ = extract_iv_data_from_results(results)
                if voltage_vals is not None and current_vals is not None:
                    iv_curves.append({**base, "voltage": voltage_vals, "current": current_vals, "vbd": vbd_val})
                    continue

                # Recovery záznam (bez I-V dát, obsahuje METHOD / DURATION)
                method_val = duration_val = None
                if isinstance(results, list):
                    for item in results:
                        if isinstance(item, dict):
                            code_val = str(item.get("code", "")).upper()
                            if code_val == "METHOD":
                                method_val = item.get("value")
                            elif code_val == "DURATION":
                                duration_val = item.get("value")

                if (method_val is not None or "recovery" in filename.lower()
                        or "recovery" in str(data.get("testType", "")).lower()):
                    recovery_notes.append({
                        **base,
                        "method": method_val or "N/A",
                        "duration": duration_val,
                    })
            except Exception:
                continue

        return iv_curves, recovery_notes, hv_records

    # Spojí recovery a HV stability záznamy do jedného zoznamu "udalostí" s rovnakou logikou:
    # každá udalosť má popis v legende I-V grafu a (ak je medzi dvoma I-V krivkami) šípku posunu VBD.
    def _build_events(self, recovery_notes, hv_records):
        events = []

        for rn in recovery_notes:
            dur = rn["duration"]
            dur_str = tr("plot_duration", v=dur) if dur is not None else ""
            events.append({
                "tag": "Recovery",
                "date": rn["date"],
                "date_dt": rn["date_dt"],
                "label": tr("plot_method_line", m=rn["method"], dur=dur_str, d=rn["date"]),
                "label_zero": tr("plot_method_line2", m=rn["method"], dur=dur, d=rn["date"]),
            })

        for rec in hv_records:
            vset = rec["hv"].get("set_voltage")
            dur = rec["hv"].get("test_time")
            vset = "N/A" if vset is None else vset
            dur = "N/A" if dur is None else dur
            events.append({
                "tag": "HV stability",
                "date": rec["date"],
                "date_dt": rec["date_dt"],
                "label": tr("plot_hv_line", v=vset, dur=dur, d=rec["date"]),
                "label_zero": tr("plot_hv_line2", v=vset, dur=dur, d=rec["date"]),
            })

        return events

    # Ku každej udalosti nájde najbližšiu I-V krivku pred ňou a po nej a spočíta posun VBD.
    # Vráti zoznam dvojíc pre šípky; pri nulovom posune nekreslí šípku, ale zmení popis udalosti na "Posun: 0V".
    def _match_event_shifts(self, events, iv_curves):
        vbd_points = [c for c in iv_curves if c["vbd"] is not None]
        pairs = {}

        for ev in sorted(events, key=lambda e: e["date_dt"]):
            before = [c for c in vbd_points if c["date_dt"] < ev["date_dt"]]
            after = [c for c in vbd_points if c["date_dt"] > ev["date_dt"]]
            if not before or not after:
                continue

            start = max(before, key=lambda c: c["date_dt"])
            end = min(after, key=lambda c: c["date_dt"])
            diff = end["vbd"] - start["vbd"]

            if diff == 0:
                ev["label"] = ev["label_zero"]
                continue

            key = (start["filename"], end["filename"])
            entry = pairs.setdefault(key, {"start": start, "end": end, "diff": diff, "tags": []})
            entry["tags"].append(f"{ev['tag']}: {ev['date']}")

        return list(pairs.values())

    # Zloží popis záznamu do legendy podľa zapnutých možností (SN / Dátum / Stav / VBD).
    def _build_label(self, rec, show_sn, with_vbd=False):
        parts = []
        if show_sn and rec["sn"] != "N/A":
            parts.append(f"SN: {rec['sn']}")
        if self.plot_show_date_var.get() and rec["date"] != "N/A":
            parts.append(tr("plot_date", v=rec["date"]))
        if self.plot_show_status_var.get() and rec["passed"] is not None:
            ok = rec["passed"] is True or str(rec["passed"]).lower() == "true"
            parts.append(tr("plot_status", v="PASSED" if ok else "FAILED"))
        if with_vbd and self.plot_show_vbd_var.get() and rec["vbd"] is not None:
            parts.append(f"VBD: {rec['vbd']} V")
        return " | ".join(parts)

    # Vykreslí I-V krivky (so zvislou čiarou VBD), udalosti (Recovery / HV stability) v legende
    # a šípky posunu VBD medzi meraniami pred a po udalosti.
    def _draw_iv_panel(self, ax, iv_curves, events, show_sn, title, grid_alpha):
        from matplotlib.lines import Line2D

        dark = self.is_dark_mode
        connect_pts = self.plot_connect_iv_var.get()
        markers = ['o', 's', 'D', '^', 'v', '<', '>', 'p', '*', 'h', 'H', '+', 'x', '|', '_']
        event_color = "darkorange" if dark else "#d95f02"
        arrow_color = "orange" if dark else "#d95f02"

        iv_curves.sort(key=lambda c: c["date_dt"], reverse=True)

        # krivky: (čas, handle, popis, farba textu v legende)
        legend_items = []
        for idx, curve in enumerate(iv_curves):
            line, = ax.plot(
                curve["voltage"], curve["current"],
                marker=markers[idx % len(markers)], markersize=6,
                linestyle='-' if connect_pts else 'None', linewidth=1.5
            )
            if curve["vbd"] is not None:
                ax.axvline(x=curve["vbd"], color=line.get_color(), linestyle='--', alpha=0.6, linewidth=1.2)

            ok = curve["passed"] is True or str(curve["passed"]).lower() == "true"
            if ok:
                color = "#2ee59d" if dark else "#137333"
            else:
                color = "#ff4d4d" if dark else "#c5221f"
            label = self._build_label(curve, show_sn, with_vbd=True) or curve["filename"]
            legend_items.append((curve["date_dt"], line, label, color))

        # udalosti sa musia spracovať pred legendou (pri nulovom posune menia svoj popis)
        shifts = self._match_event_shifts(events, iv_curves)
        for ev in events:
            handle = Line2D([0], [0], color=event_color, marker='o', markersize=3)
            legend_items.append((ev["date_dt"], handle, ev["label"], event_color))

        legend_items.sort(key=lambda x: x[0], reverse=True)

        ax.set_title(title, fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel("Voltage [V]", fontsize=10)
        ax.set_ylabel("Current [nA]", fontsize=10)
        ax.grid(True, linestyle='--', alpha=grid_alpha)

        if legend_items:
            leg = ax.legend([i[1] for i in legend_items], [i[2] for i in legend_items],
                            loc='upper left', bbox_to_anchor=(0.03, 0.97), fontsize=8)
            for text, item in zip(leg.get_texts(), legend_items):
                text.set_color(item[3])

        # šípky posunu VBD
        y_min, y_max = ax.get_ylim()
        for i, shift in enumerate(shifts):
            vbd_start, vbd_end = shift["start"]["vbd"], shift["end"]["vbd"]

            if len(shifts) == 1:
                y_arrow = y_min + (y_max - y_min) * 0.75
            else:
                y_arrow = y_min + (y_max - y_min) * (0.68 + 0.22 * i / (len(shifts) - 1))

            ax.annotate(
                '', xy=(vbd_end, y_arrow), xytext=(vbd_start, y_arrow),
                arrowprops=dict(arrowstyle="->" if vbd_end > vbd_start else "<-",
                                color=arrow_color, lw=2, mutation_scale=15)
            )
            ax.text(
                (vbd_start + vbd_end) / 2,
                y_arrow + (y_max - y_min) * 0.025,
                tr("plot_vbd_shift", s=f" ({', '.join(shift['tags'])})", d=f"{shift['diff']:+.1f} V"),
                horizontalalignment='center', fontsize=8.5, fontweight='bold', color=arrow_color
            )

    # Vykreslí označené testy z priečinka: I-V krivky, udalosti (Recovery aj HV stability) a HV stability graf.
    # Prepínač 'Jedno okno' určuje, či sa I-V a HV stability graf zobrazia v jednom okne
    # (plt.subplot_mosaic) alebo ako dva samostatné grafy.
    def plot_selected_folder_results(self):
        file_paths = self.get_selected_folder_file_paths()
        if not file_paths:
            messagebox.showwarning(tr("warn_title"), tr("msg_select_files"))
            return

        try:
            import matplotlib.pyplot as plt
        except ImportError:
            messagebox.showerror(tr("err_library"), tr("msg_matplotlib"))
            return

        iv_curves, recovery_notes, hv_records = self._collect_plot_records(file_paths)
        if not (iv_curves or recovery_notes or hv_records):
            messagebox.showerror(tr("err_data"), tr("msg_no_valid_folder"))
            return

        has_iv = bool(iv_curves or recovery_notes)

        if hv_records and not (self.plot_hv_current_var.get() or self.plot_hv_rms_var.get()):
            messagebox.showwarning(tr("warn_title"), tr("msg_hv_pick_curve"))
            if not has_iv:
                return

        # HV stability záznamy, ktoré obsahujú zvolenú veličinu (CURRENT / CURRENT_RMS)
        hv_plot_records = [r for r in hv_records if self._hv_has_data(r["hv"])]
        show_hv = bool(hv_plot_records)

        if not has_iv and not show_hv:
            messagebox.showwarning(tr("err_data"), tr("msg_no_quantity_folder"))
            return

        plt.close("all")
        grid_alpha = self._apply_plot_style()

        sns = {r["sn"] for r in iv_curves + recovery_notes + hv_records if r["sn"] and r["sn"] != "N/A"}
        single_sn = len(sns) == 1
        show_sn = self.plot_show_module_var.get() and not single_sn
        title = tr("plot_title_sn", sn=next(iter(sns))) if single_sn else tr("plot_title_cmp")
        base_name = "_".join(sorted(sns)) if sns else "graph"

        # rozloženie: jedno okno (mosaic) alebo samostatné okná
        figs = []
        ax_iv = ax_hv = None
        if has_iv and show_hv and self.plot_same_window_var.get():
            fig, axes = plt.subplot_mosaic([["iv", "hv"]], figsize=(17, 6.5))
            figs.append(fig)
            ax_iv, ax_hv = axes["iv"], axes["hv"]
        else:
            if has_iv:
                fig, ax_iv = plt.subplots(figsize=(10, 6.5))
                figs.append(fig)
            if show_hv:
                fig, ax_hv = plt.subplots(figsize=(10, 6.5))
                figs.append(fig)

        if ax_iv is not None:
            events = self._build_events(recovery_notes, hv_records)
            self._draw_iv_panel(ax_iv, iv_curves, events, show_sn, title, grid_alpha)

        if ax_hv is not None:
            hv_plot_records.sort(key=lambda r: r["date_dt"], reverse=True)
            items = [(self._build_label(r, show_sn) or r["filename"], r["hv"]) for r in hv_plot_records]
            self._draw_hv_stability(ax_hv, items, grid_alpha)

        for fig in figs:
            fig.tight_layout()
            self.configure_figure_save_action(fig, base_name=base_name)
        plt.show()
