"""Kreslenie grafu z jedného JSON súboru (I-V a HV stability)."""

import os
from tkinter import messagebox

from .i18n import tr
from .data_utils import extract_serial_number
from .extractors import extract_hv_stability_data, extract_iv_data_from_results, is_hv_stability_record


# Kreslenie grafu z jedného JSON súboru (I-V a HV stability).
class FileGraphMixin:
    # Nastaví štýl grafu podľa tmavého/svetlého režimu a vráti priehľadnosť mriežky.
    def _apply_plot_style(self):
        import matplotlib.pyplot as plt
        plt.style.use("dark_background" if self.is_dark_mode else "default")
        return 0.3 if self.is_dark_mode else 0.5

    # Zistí, či záznam HV stability obsahuje aspoň jednu z práve zvolených kriviek (CURRENT / CURRENT_RMS).
    def _hv_has_data(self, hv):
        return bool(
            (self.plot_hv_current_var.get() and hv["current_vals"] is not None)
            or (self.plot_hv_rms_var.get() and hv["current_rms_vals"] is not None)
        )

    # Vykreslí HV stability graf (prúd v čase) do osí ax. Prepínače CURRENT / CURRENT_RMS
    # platia výlučne pre tento graf. items = zoznam (popis_do_legendy, hv_data); prázdny popis = bez predpony.
    def _draw_hv_stability(self, ax, items, grid_alpha, title=None):
        show_curr = self.plot_hv_current_var.get()
        show_rms = self.plot_hv_rms_var.get()
        connect_pts = self.plot_connect_hv_var.get()

        for prefix, hv in items:
            t_vals = hv["time_vals"]
            for key, enabled, name, marker, style in (
                ("current_vals", show_curr, "CURRENT", "o", "-"),
                ("current_rms_vals", show_rms, "CURRENT_RMS", "s", "--"),
            ):
                vals = hv[key]
                if enabled and vals is not None:
                    ax.plot(
                        t_vals[:len(vals)], vals,
                        marker=marker, markersize=3,
                        linestyle=style if connect_pts else "None",
                        linewidth=1.5,
                        label=f"{prefix} — {name}" if prefix else name
                    )

        active = [n for n, on in (("CURRENT", show_curr), ("CURRENT_RMS", show_rms)) if on]
        ax.set_title(title or f"HV Stability — {' & '.join(active)}", fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel("Time [s]", fontsize=10)
        ax.set_ylabel("Current", fontsize=10)
        ax.grid(True, linestyle='--', alpha=grid_alpha)
        ax.legend(loc='best', fontsize=8)

    # Vytvorí graf z jedného načítaného JSON súboru (HV stability alebo I-V charakteristika).
    def create_graph_from_results(self):
        if not self.current_json_data:
            messagebox.showwarning(tr("warn_title"), tr("msg_graph_load_first"))
            return

        results = self.current_json_data.get("results")
        if not results:
            messagebox.showwarning(tr("warn_title"), tr("msg_no_results"))
            return

        try:
            import matplotlib.pyplot as plt
        except ImportError:
            messagebox.showerror(tr("err_library"), tr("msg_matplotlib"))
            return

        fname = os.path.basename(self.file_path_var.get())
        sn = extract_serial_number(self.current_json_data, fname)
        sn_base = sn if sn and sn != "N/A" else "graph"

        # --- HV stability: zobrazí zvolené krivky CURRENT / CURRENT_RMS ---
        if is_hv_stability_record(self.current_json_data, fname):
            if not self.plot_hv_current_var.get() and not self.plot_hv_rms_var.get():
                messagebox.showwarning(tr("warn_title"), tr("msg_pick_curve"))
                return

            hv_data = extract_hv_stability_data(self.current_json_data)
            if hv_data:
                if not self._hv_has_data(hv_data):
                    messagebox.showwarning(tr("err_data"), tr("msg_no_quantity"))
                    return

                plt.close("all")
                grid_alpha = self._apply_plot_style()
                fig, ax = plt.subplots(figsize=(9, 6))

                title_parts = ["HV Stability"]
                if sn and sn != "N/A":
                    title_parts.append(f"SN: {sn}")
                if hv_data.get("set_voltage") is not None:
                    title_parts.append(f"Vset: {hv_data['set_voltage']} V")

                self._draw_hv_stability(ax, [("", hv_data)], grid_alpha, title=" | ".join(title_parts))
                plt.tight_layout()
                self.configure_figure_save_action(fig, base_name=sn_base)
                plt.show()
                return

        # --- I-V charakteristika ---
        voltage_vals, current_vals, vbd_val, xlabel, ylabel = extract_iv_data_from_results(results)
        if voltage_vals is None or current_vals is None:
            messagebox.showerror(tr("err_data"), tr("msg_no_valid_plot"))
            return

        plt.close("all")
        grid_alpha = self._apply_plot_style()
        dark = self.is_dark_mode
        line_color = "#3399ff" if dark else "#0056b3"
        vbd_color = "#ff4d4d" if dark else "#c5221f"

        fig, ax = plt.subplots(figsize=(9, 6))
        ax.plot(
            voltage_vals, current_vals,
            marker='o', markersize=3,
            linestyle='-' if self.plot_connect_iv_var.get() else 'None',
            color=line_color, label=tr("plot_iv_curve")
        )

        if vbd_val is not None:
            ax.axvline(x=vbd_val, color=vbd_color, linestyle='--', linewidth=1.8, label=f'VBD ({vbd_val} V)')
            y_max = max(current_vals) if current_vals else 0
            ax.text(vbd_val, y_max * 0.5, f'  VBD = {vbd_val} V', color=vbd_color,
                    fontweight='bold', verticalalignment='center')
            props = dict(boxstyle='round,pad=0.5', facecolor="#222222" if dark else "#f8f9fa",
                         edgecolor="#555555" if dark else "#adb5bd", alpha=0.9)
            ax.text(0.04, 0.92, f"VBD: {vbd_val} V", transform=ax.transAxes, fontsize=10, fontweight='bold',
                    color="white" if dark else "#212529", verticalalignment='top', bbox=props)

        ax.set_title(tr("plot_iv_title"), fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel(xlabel, fontsize=10)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.grid(True, linestyle='--', alpha=grid_alpha)
        ax.legend(loc='lower right')

        plt.tight_layout()
        self.configure_figure_save_action(fig, base_name=sn_base)
        plt.show()
