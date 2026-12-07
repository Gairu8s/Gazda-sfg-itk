"""Graf štatistiky metód."""

from tkinter import messagebox

from .settings import SETTINGS
from .i18n import tr


# Graf štatistiky metód.
class StatsPlotMixin:
    # Vykreslí cez subplot_mosaic dva grafy pod sebou:
    # - "top": 3 metriky s Wilsonovým intervalom spoľahlivosti (dolná aj horná hranica ako chybové úsečky)
    #          a označením "n/a" namiesto 0 % pri chýbajúcich dátach (None)
    # - "stat": dolný Wilsonov odhad cez metódu self.stat() (taktiež s "n/a" pri None)
    def plot_stats_metrics(self):
        if not self._stats_plot_rows:
            messagebox.showwarning(tr("warn_title"), tr("st_no_data"))
            return
        try:
            import matplotlib.pyplot as plt
            import numpy as np
        except ImportError:
            messagebox.showerror(tr("err_library"), tr("msg_matplotlib"))
            return

        plt.close("all")
        grid_alpha = self._apply_plot_style()
        z_val = float(SETTINGS.get("stat_params", {}).get("z", 1.96))

        labels = [
            tr("st_axis_counts", name=r["name"], tot=r["total_count"], inc=r["incomplete_count"])
            for r in self._stats_plot_rows
        ]

        # Vráti (hodnoty_na_vykreslenie, maska_platných, yerr_dolná, yerr_horná, dolný_odhad_stat)
        def prepare_series(val_key, count_key):
            heights = []
            valid_mask = []
            err_low = []
            err_high = []
            stat_heights = []

            for r in self._stats_plot_rows:
                raw_pct = r[val_key]
                n_eff = r[count_key]
                if raw_pct is None or n_eff <= 0:
                    heights.append(0.0)
                    valid_mask.append(False)
                    err_low.append(0.0)
                    err_high.append(0.0)
                    stat_heights.append(0.0)
                else:
                    heights.append(raw_pct)
                    valid_mask.append(True)
                    lo, hi = self.wilson_interval(raw_pct / 100.0, n_eff, z=z_val)
                    err_low.append(max(0.0, raw_pct - lo))
                    err_high.append(max(0.0, hi - raw_pct))
                    stat_heights.append(
                        self.stat(probability=raw_pct / 100.0, total=n_eff, incomplete=0)
                    )
            return heights, valid_mask, [err_low, err_high], stat_heights

        s_vals, s_valid, s_err, stat_s_vals = prepare_series("success", "eval_count")
        h_vals, h_valid, h_err, stat_h_vals = prepare_series("help", "failed_before_count")
        a_vals, a_valid, a_err, stat_a_vals = prepare_series("after_pass", "after_count")

        x = np.arange(len(labels))
        width = 0.26

        cb_colors = ("#0072B2", "#E69F00", "#009E73")
        stat_colors = ("#56B4E9", "#F0E442", "#CC79A7")
        hatches = ("", "//", "..")
        stat_hatches = ("xx", "\\\\", "++")
        edge_col = "#ffffff" if self.is_dark_mode else "#1f2328"
        err_col = "#ffffff" if self.is_dark_mode else "#111111"
        na_col = "#bbbbbb" if self.is_dark_mode else "#666666"
        sep_color = "#888888" if self.is_dark_mode else "#9aa0a6"
        figsize = (max(11, len(labels) * 1.6), 9.8)

        fig, axes = plt.subplot_mosaic([["top"], ["stat"]], figsize=figsize, sharex=True)
        ax = axes["top"]
        ax_stat = axes["stat"]

        def draw_bar_group(target_ax, x_pos, vals, valid_mask, label, color, hatch, yerr=None, fmt="{:.0f}%"):
            bars = target_ax.bar(
                x_pos, vals, width,
                label=label,
                color=color, edgecolor=edge_col, linewidth=0.8, hatch=hatch
            )
            if yerr is not None:
                valid_x = [xp for xp, ok in zip(x_pos, valid_mask) if ok]
                valid_y = [v for v, ok in zip(vals, valid_mask) if ok]
                valid_lo = [lo for lo, ok in zip(yerr[0], valid_mask) if ok]
                valid_hi = [hi for hi, ok in zip(yerr[1], valid_mask) if ok]
                if valid_x:
                    target_ax.errorbar(
                        valid_x, valid_y,
                        yerr=[valid_lo, valid_hi],
                        fmt="none", ecolor=err_col, elinewidth=1.3, capsize=3.5, capthick=1.2, zorder=4
                    )

            for idx, (rect, ok) in enumerate(zip(bars, valid_mask)):
                cx = rect.get_x() + rect.get_width() / 2
                if not ok:
                    rect.set_alpha(0.0)
                    target_ax.annotate(
                        "n/a",
                        xy=(cx, 1.5),
                        ha="center", va="bottom", fontsize=7.5, style="italic", color=na_col
                    )
                else:
                    h = rect.get_height()
                    top_y = h + (yerr[1][idx] if yerr is not None else 0.0)
                    target_ax.annotate(
                        fmt.format(h),
                        xy=(cx, top_y),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha="center", va="bottom", fontsize=8, fontweight="bold"
                    )
            return bars

        # --- Horný graf (3 metriky + Wilsonove chybové úsečky) ---
        draw_bar_group(ax, x - width, s_vals, s_valid, tr("st_leg_success"),
                       cb_colors[0], hatches[0], yerr=s_err, fmt="{:.0f}%")
        draw_bar_group(ax, x, h_vals, h_valid, tr("st_leg_help"),
                       cb_colors[1], hatches[1], yerr=h_err, fmt="{:.0f}%")
        draw_bar_group(ax, x + width, a_vals, a_valid, tr("st_leg_after"),
                       cb_colors[2], hatches[2], yerr=a_err, fmt="{:.0f}%")

        # fiktívny prvok do legendy pre vysvetlenie chybových úsečiek
        ax.errorbar([], [], yerr=[[1], [1]], fmt="none", ecolor=err_col,
                    elinewidth=1.3, capsize=3.5, label=tr("st_leg_ci", z=f"{z_val:g}"))

        for i in range(len(labels) - 1):
            ax.axvline(x=i + 0.5, color=sep_color, linestyle="-", linewidth=1.1, alpha=0.65)

        ax.set_title(tr("st_plot_title"), fontsize=13, fontweight="bold", pad=12)
        ax.set_ylabel("[%]")
        ax.set_ylim(0, 118)
        ax.set_xlim(-0.55, len(labels) - 0.45)
        ax.grid(True, axis="y", linestyle="--", alpha=grid_alpha)
        ax.legend(loc="best", frameon=True, fontsize=8.5)

        # --- Dolný mosaic graf (dolný Wilsonov odhad cez stat()) ---
        draw_bar_group(ax_stat, x - width, stat_s_vals, s_valid, tr("st_leg_stat"),
                       stat_colors[0], stat_hatches[0], fmt="{:.1f}%")
        draw_bar_group(ax_stat, x, stat_h_vals, h_valid, tr("st_leg_stat_help"),
                       stat_colors[1], stat_hatches[1], fmt="{:.1f}%")
        draw_bar_group(ax_stat, x + width, stat_a_vals, a_valid, tr("st_leg_stat_after"),
                       stat_colors[2], stat_hatches[2], fmt="{:.1f}%")

        for i in range(len(labels) - 1):
            ax_stat.axvline(x=i + 0.5, color=sep_color, linestyle="-", linewidth=1.1, alpha=0.65)

        all_stat = stat_s_vals + stat_h_vals + stat_a_vals
        ax_stat.set_title(tr("st_stat_title"), fontsize=11, fontweight="bold", pad=10)
        ax_stat.set_ylabel("[%]")
        ax_stat.set_ylim(0, max(114.0, (max(all_stat) * 1.18) if all_stat else 114.0))
        ax_stat.set_xticks(x)
        ax_stat.set_xticklabels(labels, rotation=15, ha="right", fontsize=9)
        ax_stat.grid(True, axis="y", linestyle="--", alpha=grid_alpha)
        ax_stat.legend(loc="best", frameon=True, fontsize=8.5)

        fig.tight_layout()
        self.configure_figure_save_action(fig, base_name="statistics_metrics")
        plt.show()
