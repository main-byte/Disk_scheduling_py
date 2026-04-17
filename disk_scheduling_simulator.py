"""
Disk Scheduling Algorithms Simulator
=====================================
Algorithms: SSTF, FCFS, SCAN, CSCAN, LOOK, CLOOK
Visualizes head movement over time with track highlighting and stats.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.gridspec as gridspec
import numpy as np
from matplotlib.animation import FuncAnimation

# ─────────────────────────────────────────────
#  ALGORITHM IMPLEMENTATIONS
# ─────────────────────────────────────────────

def fcfs(requests, head):
    seq = [head] + list(requests)
    return seq

def sstf(requests, head):
    reqs = list(requests)
    seq = [head]
    current = head
    while reqs:
        closest = min(reqs, key=lambda x: abs(x - current))
        seq.append(closest)
        current = closest
        reqs.remove(closest)
    return seq

def scan(requests, head, disk_size=200, direction="right"):
    reqs = sorted(requests)
    seq = [head]
    left  = [r for r in reqs if r < head]
    right = [r for r in reqs if r >= head]
    if direction == "right":
        seq += right
        if right or True:
            seq.append(disk_size - 1)
        seq += left[::-1]
    else:
        seq += left[::-1]
        seq.append(0)
        seq += right
    return seq

def cscan(requests, head, disk_size=200, direction="right"):
    reqs = sorted(requests)
    seq = [head]
    left  = [r for r in reqs if r < head]
    right = [r for r in reqs if r >= head]
    seq += right
    seq.append(disk_size - 1)
    seq.append(0)
    seq += left
    return seq

def look(requests, head, direction="right"):
    reqs = sorted(requests)
    seq = [head]
    left  = [r for r in reqs if r < head]
    right = [r for r in reqs if r >= head]
    if direction == "right":
        seq += right
        seq += left[::-1]
    else:
        seq += left[::-1]
        seq += right
    return seq

def clook(requests, head, direction="right"):
    reqs = sorted(requests)
    seq = [head]
    left  = [r for r in reqs if r < head]
    right = [r for r in reqs if r >= head]
    seq += right
    seq += left
    return seq

ALGORITHMS = {
    "FCFS":  lambda r, h, d, dr: fcfs(r, h),
    "SSTF":  lambda r, h, d, dr: sstf(r, h),
    "SCAN":  lambda r, h, d, dr: scan(r, h, d, dr),
    "CSCAN": lambda r, h, d, dr: cscan(r, h, d, dr),
    "LOOK":  lambda r, h, d, dr: look(r, h, dr),
    "CLOOK": lambda r, h, d, dr: clook(r, h, dr),
}

def compute_stats(seq):
    movements = [abs(seq[i+1] - seq[i]) for i in range(len(seq)-1)]
    total     = sum(movements)
    avg       = total / len(movements) if movements else 0
    return total, avg, movements

# ─────────────────────────────────────────────
#  COLOR PALETTE  (dark industrial sci-fi)
# ─────────────────────────────────────────────

BG       = "#0b0e14"
PANEL    = "#12161f"
ACCENT1  = "#00d4ff"   # cyan
ACCENT2  = "#ff4e6a"   # red-pink
ACCENT3  = "#ffe066"   # yellow
GRID_C   = "#1e2535"
TEXT_FG  = "#c8d0e0"
HEAD_C   = "#ff4e6a"
PATH_C   = "#00d4ff"
REQ_C    = "#ffe066"
ENTRY_BG = "#1a1f2e"

ALGO_COLORS = {
    "FCFS":  "#00d4ff",
    "SSTF":  "#ff4e6a",
    "SCAN":  "#a78bfa",
    "CSCAN": "#34d399",
    "LOOK":  "#fb923c",
    "CLOOK": "#f472b6",
}

# ─────────────────────────────────────────────
#  MAIN APPLICATION
# ─────────────────────────────────────────────

class DiskSimApp:
    def __init__(self, root):
        self.root = root
        self.root.title("⬡  Disk Scheduling Simulator")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)

        self.ani = None
        self.speed_var = tk.DoubleVar(value=500)

        self._build_ui()
        self.root.update()
        self.ani = None  # To hold animation reference
        # Start maximized
        try:
            self.root.state("zoomed")
        except Exception:
            w = self.root.winfo_screenwidth()
            h = self.root.winfo_screenheight()
            self.root.geometry(f"{w}x{h}+0+0")

    # ── UI Layout ──────────────────────────────
    def _build_ui(self):
        # ── LEFT control panel ──
        ctrl = tk.Frame(self.root, bg=PANEL, width=260)
        ctrl.pack(side=tk.LEFT, fill=tk.Y, padx=(8,0), pady=8)
        ctrl.pack_propagate(False)

        self._add_label(ctrl, "⬡ DISK SCHEDULER", size=13, bold=True, fg=ACCENT1)
        self._sep(ctrl)

        self._add_label(ctrl, "REQUEST QUEUE  (comma separated)")
        self.req_var = tk.StringVar(value="98,183,37,122,14,124,65,67")
        self._entry(ctrl, self.req_var)

        self._add_label(ctrl, "INITIAL HEAD POSITION")
        self.head_var = tk.StringVar(value="53")
        self._entry(ctrl, self.head_var)

        self._add_label(ctrl, "DISK SIZE  (tracks 0 – N-1)")
        self.disk_var = tk.StringVar(value="200")
        self._entry(ctrl, self.disk_var)

        self._add_label(ctrl, "ALGORITHM")
        self.algo_var = tk.StringVar(value="SSTF")
        algo_menu = ttk.Combobox(ctrl, textvariable=self.algo_var,
                                  values=list(ALGORITHMS.keys()),
                                  state="readonly", font=("Courier New", 10))
        algo_menu.pack(fill=tk.X, padx=10, pady=4)
        self._style_combo(algo_menu)

        self._add_label(ctrl, "DIRECTION  (SCAN / LOOK variants)")
        self.dir_var = tk.StringVar(value="right")
        dir_frame = tk.Frame(ctrl, bg=PANEL)
        dir_frame.pack(fill=tk.X, padx=10)
        for d in ("right", "left"):
            rb = tk.Radiobutton(dir_frame, text=d.upper(), variable=self.dir_var,
                                value=d, bg=PANEL, fg=TEXT_FG,
                                selectcolor=ACCENT1, activebackground=PANEL,
                                font=("Courier New", 9))
            rb.pack(side=tk.LEFT, padx=6)
        
        self._add_label(ctrl, "SIMULATION SPEED")
        speed_slider = tk.Scale(ctrl, from_=1000, to=10, variable=self.speed_var,
                                orient=tk.HORIZONTAL, bg=PANEL, fg=ACCENT1,
                                troughcolor=GRID_C, highlightthickness=0,
                                font=("Courier New", 8), cursor="hand2")
        speed_slider.pack(fill=tk.X, padx=10, pady=4)

        self._sep(ctrl)

        # Simulate single
        btn1 = tk.Button(ctrl, text="▶  SIMULATE", command=self.run_single,
                         bg=ACCENT1, fg=BG, font=("Courier New", 10, "bold"),
                         relief=tk.FLAT, cursor="hand2")
        btn1.pack(fill=tk.X, padx=10, pady=4)

        # Compare all
        btn2 = tk.Button(ctrl, text="⬡  COMPARE ALL", command=self.run_compare,
                         bg=ACCENT2, fg="white", font=("Courier New", 10, "bold"),
                         relief=tk.FLAT, cursor="hand2")
        btn2.pack(fill=tk.X, padx=10, pady=4)

        # Export
        btn3 = tk.Button(ctrl, text="💾  SAVE IMAGE", command=self.save_image,
                         bg="#2a2f3e", fg=TEXT_FG, font=("Courier New", 9),
                         relief=tk.FLAT, cursor="hand2")
        btn3.pack(fill=tk.X, padx=10, pady=4)

        self._sep(ctrl)

        # Stats box
        self._add_label(ctrl, "STATISTICS", bold=True, fg=ACCENT3)
        self.stats_text = tk.Text(ctrl, bg=ENTRY_BG, fg=ACCENT3,
                                   font=("Courier New", 9),
                                   relief=tk.FLAT, height=14,
                                   insertbackground=ACCENT1)
        self.stats_text.pack(fill=tk.X, padx=10, pady=4)
        self.stats_text.config(state=tk.DISABLED)

        # ── RIGHT canvas area ──
        self.canvas_frame = tk.Frame(self.root, bg=BG)
        self.canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.fig = None
        self.tk_canvas = None
        self._show_placeholder()

    # ── Helpers ───────────────────────────────
    def _add_label(self, parent, text, size=8, bold=False, fg=TEXT_FG):
        f = ("Courier New", size, "bold") if bold else ("Courier New", size)
        tk.Label(parent, text=text, bg=PANEL, fg=fg, font=f,
                 anchor="w").pack(fill=tk.X, padx=10, pady=(6,1))

    def _sep(self, parent):
        tk.Frame(parent, bg=GRID_C, height=1).pack(fill=tk.X, padx=8, pady=6)

    def _entry(self, parent, var):
        e = tk.Entry(parent, textvariable=var, bg=ENTRY_BG, fg=ACCENT1,
                     insertbackground=ACCENT1, relief=tk.FLAT,
                     font=("Courier New", 10), highlightthickness=1,
                     highlightcolor=ACCENT1, highlightbackground=GRID_C)
        e.pack(fill=tk.X, padx=10, pady=3)

    def _style_combo(self, combo):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=ENTRY_BG,
                        background=ENTRY_BG, foreground=ACCENT1,
                        selectbackground=ACCENT1, selectforeground=BG,
                        bordercolor=GRID_C, arrowcolor=ACCENT1)

    def _parse_inputs(self):
        try:
            requests = [int(x.strip()) for x in self.req_var.get().split(",") if x.strip()]
            head     = int(self.head_var.get().strip())
            disk     = int(self.disk_var.get().strip())
            if not requests:
                raise ValueError("No requests")
            if not (0 <= head < disk):
                raise ValueError(f"Head must be 0–{disk-1}")
            for r in requests:
                if not (0 <= r < disk):
                    raise ValueError(f"Request {r} out of range 0–{disk-1}")
            return requests, head, disk
        except ValueError as e:
            messagebox.showerror("Input Error", str(e))
            return None

    def _update_stats(self, text):
        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete("1.0", tk.END)
        self.stats_text.insert(tk.END, text)
        self.stats_text.config(state=tk.DISABLED)

    def _embed_fig(self, fig):
        if self.tk_canvas:
            self.tk_canvas.get_tk_widget().destroy()
        self.fig = fig
        self.tk_canvas = FigureCanvasTkAgg(fig, master=self.canvas_frame)
        self.tk_canvas.draw()
        self.tk_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _show_placeholder(self):
        fig, ax = plt.subplots(figsize=(8, 5), facecolor=BG)
        ax.set_facecolor(BG)
        ax.text(0.5, 0.5, "Press  ▶ SIMULATE  or  ⬡ COMPARE ALL",
                ha="center", va="center", color=GRID_C,
                fontsize=14, fontfamily="monospace", transform=ax.transAxes)
        ax.axis("off")
        fig.tight_layout()
        self._embed_fig(fig)

    # ── Single Simulation ──────────────────────
    def run_single(self):
        parsed = self._parse_inputs()
        if parsed is None:
            return
        requests, head, disk = parsed
        algo_name = self.algo_var.get()
        direction = self.dir_var.get()

        # Stop existing animation
        if self.ani is not None:
            try:
                self.ani.event_source.stop()
            except Exception:
                pass

        seq        = ALGORITHMS[algo_name](requests, head, disk, direction)
        total, avg, movements = compute_stats(seq)

        fig, anim_obj = self._draw_single_animated(seq, requests, head, disk, algo_name, total, avg, movements)
        self.ani = anim_obj
        self._embed_fig(fig)

        stats = (f" Algorithm : {algo_name}\n"
                 f" Head Start: {head}\n"
                 f" Disk Size : {disk}\n"
                 f" Requests  : {len(requests)}\n"
                 f"──────────────────────\n"
                 f" Total Seek: {total} tracks\n"
                 f" Avg Seek  : {avg:.2f} tracks\n"
                 f" Max Move  : {max(movements)} tracks\n"
                 f" Min Move  : {min(movements)} tracks\n"
                 f"──────────────────────\n"
                 f" Sequence  :\n  " +
                 " → ".join(map(str, seq)))
        self._update_stats(stats)

    # ── Compare All ────────────────────────────
    def run_compare(self):
        parsed = self._parse_inputs()
        if parsed is None:
            return
        requests, head, disk = parsed
        direction = self.dir_var.get()

        results = {}
        for name, fn in ALGORITHMS.items():
            seq = fn(requests, head, disk, direction)
            t, a, m = compute_stats(seq)
            results[name] = {"seq": seq, "total": t, "avg": a, "movements": m}

        fig = self._draw_compare(results, requests, head, disk)
        self._embed_fig(fig)

        lines = [" COMPARISON SUMMARY\n──────────────────────\n"]
        for name, d in sorted(results.items(), key=lambda x: x[1]["total"]):
            lines.append(f" {name:<6}: {d['total']:>5} tracks  "
                         f"avg {d['avg']:>6.2f}\n")
        best = min(results, key=lambda n: results[n]["total"])
        lines.append(f"──────────────────────\n Best: {best}")
        self._update_stats("".join(lines))

    # ── Draw Single Animated ───────────────────
    def _draw_single_animated(self, seq, requests, head, disk, algo_name, total, avg, movements):
        plt.rcParams.update({
            "text.color": TEXT_FG, "axes.labelcolor": TEXT_FG,
            "xtick.color": TEXT_FG, "ytick.color": TEXT_FG,
            "figure.facecolor": BG, "axes.facecolor": BG,
        })

        fig = plt.figure(figsize=(13, 7), facecolor=BG)
        fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.22,
                            hspace=0.4)

        gs   = gridspec.GridSpec(2, 2, figure=fig,
                                  height_ratios=[3, 1],
                                  width_ratios=[3, 1])
        ax   = fig.add_subplot(gs[0, 0])   # main timeline
        ax_m = fig.add_subplot(gs[1, 0])   # movement bar
        ax_s = fig.add_subplot(gs[:, 1])   # stats panel

        color = ALGO_COLORS.get(algo_name, ACCENT1)
        steps = list(range(len(seq)))

        # ── Grid ──
        ax.set_facecolor(BG)
        ax.yaxis.grid(True, color=GRID_C, linewidth=0.4, zorder=0)
        ax.xaxis.grid(True, color=GRID_C, linewidth=0.4, zorder=0)
        ax.set_axisbelow(True)

        # ── Static elements ──
        ax.set_xlim(-0.3, len(seq)-0.7)
        ax.set_ylim(-5, disk+5)
        ax.set_xlabel("Time Step", fontsize=9, fontfamily="monospace")
        ax.set_ylabel("Track Number", fontsize=9, fontfamily="monospace")
        ax.set_xticks(steps)
        ax.set_xticklabels([str(s) for s in seq], fontsize=7,
                            rotation=40, ha="right", fontfamily="monospace")
        ax.tick_params(axis="both", labelsize=7, colors=TEXT_FG)

        fig.suptitle(f"  {algo_name}  Disk Scheduling Simulation",
                     fontsize=15, fontfamily="monospace",
                     color=color, x=0.38, y=0.96)

        # ── Animated elements ──
        path_line, = ax.plot([], [], color=color, linewidth=2.0, alpha=0.9, zorder=3, solid_capstyle="round")
        head_marker = ax.scatter([], [], color=HEAD_C, s=120, zorder=6, marker="D", edgecolors="white", linewidths=0.8)
        req_markers = ax.scatter([], [], color=REQ_C, s=55, zorder=5, edgecolors=BG, linewidths=0.8)
        
        # Track bands will be added dynamically or pre-drawn
        bands = []
        for t in set(seq):
            bands.append(ax.axhline(t, color=color, alpha=0, linewidth=6, zorder=0))

        # Movement bar elements
        ax_m.set_facecolor(BG)
        bar_x = list(range(len(movements)))
        bars = ax_m.bar(bar_x, [0]*len(movements), color=color, alpha=0.75, edgecolor=BG, linewidth=0.5)
        ax_m.yaxis.grid(True, color=GRID_C, linewidth=0.4)
        ax_m.set_xlabel("Seek Step", fontsize=8, fontfamily="monospace")
        ax_m.set_ylabel("Distance", fontsize=8, fontfamily="monospace")
        ax_m.tick_params(labelsize=7, colors=TEXT_FG)
        ax_m.set_xlim(-0.5, len(movements)-0.5)
        ax_m.set_ylim(0, max(movements)+10 if movements else 10)
        avg_line = ax_m.axhline(avg, color=ACCENT3, linewidth=1.2, linestyle="--", alpha=0)

        # Stats panel static labels
        ax_s.set_facecolor(PANEL)
        ax_s.axis("off")
        
        # Legend
        color_patch = mpatches.Patch(color=color, label=f"{algo_name} path")
        req_patch   = mpatches.Patch(color=REQ_C, label="Requested track")
        head_patch  = mpatches.Patch(color=HEAD_C, label="Initial head")
        ax.legend(handles=[color_patch, req_patch, head_patch],
                  loc="upper right", facecolor=PANEL, edgecolor=GRID_C,
                  fontsize=7, labelcolor=TEXT_FG)

        req_set = set(requests)
        
        def init():
            path_line.set_data([], [])
            head_marker.set_offsets(np.empty((0, 2)))
            req_markers.set_offsets(np.empty((0, 2)))
            for bar in bars:
                bar.set_height(0)
            avg_line.set_alpha(0)
            return path_line, head_marker, req_markers, *bars, avg_line

        def update(frame):
            # Update path
            path_line.set_data(steps[:frame+1], seq[:frame+1])
            
            # Update head
            head_marker.set_offsets([[frame, seq[frame]]])
            
            # Update request markers
            current_reqs = []
            for i in range(frame + 1):
                if seq[i] in req_set and seq[i] != head:
                    current_reqs.append([i, seq[i]])
            if current_reqs:
                req_markers.set_offsets(current_reqs)
            
            # Update bands (highlight visited)
            for i, t in enumerate(set(seq)):
                if t in seq[:frame+1]:
                    bands[i].set_alpha(0.07)
            
            # Update bar chart
            if frame > 0:
                for i in range(frame):
                    bars[i].set_height(movements[i])
            
            # Show avg line on last frame
            if frame == len(seq) - 1:
                avg_line.set_alpha(1)
                # Update stats panel fully
                self._draw_stats_panel(ax_s, seq, requests, head, disk, algo_name, total, avg, movements, color)

            return path_line, head_marker, req_markers, *bars, avg_line

        self._draw_stats_panel(ax_s, seq, requests, head, disk, algo_name, total, avg, movements, color, minimal=True)

        ani = FuncAnimation(fig, update, frames=len(seq), init_func=init,
                            blit=False, interval=self.speed_var.get(), repeat=False)
        
        return fig, ani

    def _draw_stats_panel(self, ax_s, seq, requests, head, disk, algo_name, total, avg, movements, color, minimal=False):
        ax_s.clear()
        ax_s.set_facecolor(PANEL)
        ax_s.axis("off")
        
        stat_lines = [
            ("ALGORITHM",  algo_name),
            ("HEAD START",  str(head)),
            ("DISK SIZE",   str(disk)),
            ("REQUESTS",    str(len(requests))),
        ]
        
        if not minimal:
            stat_lines += [
                ("",            ""),
                ("TOTAL SEEK",  f"{total} tracks"),
                ("AVG SEEK",    f"{avg:.2f}"),
                ("MAX MOVE",    f"{max(movements)}"),
                ("MIN MOVE",    f"{min(movements)}"),
                ("",            ""),
                ("SEQUENCE",    ""),
            ]

        y0 = 0.97
        for k, v in stat_lines:
            if k == "":
                y0 -= 0.025
                continue
            ax_s.text(0.05, y0, k, fontsize=8, fontfamily="monospace",
                      color=GRID_C, transform=ax_s.transAxes, va="top")
            ax_s.text(0.55, y0, v, fontsize=8, fontfamily="monospace",
                      color=color, transform=ax_s.transAxes, va="top", fontweight="bold")
            y0 -= 0.07

        if not minimal:
            # Write sequence compactly
            seq_str = " → ".join(map(str, seq))
            wrapped = []
            chunk = []
            for s in map(str, seq):
                chunk.append(s)
                if len(" → ".join(chunk)) > 20:
                    wrapped.append(" → ".join(chunk))
                    chunk = []
            if chunk:
                wrapped.append(" → ".join(chunk))

            for line in wrapped:
                ax_s.text(0.05, y0, line, fontsize=7, fontfamily="monospace",
                          color=ACCENT3, transform=ax_s.transAxes, va="top")
                y0 -= 0.055

        for spine in ax_s.spines.values():
            spine.set_edgecolor(GRID_C)
            spine.set_visible(True)

    # ── Draw Compare ──────────────────────────
    def _draw_compare(self, results, requests, head, disk):
        plt.rcParams.update({
            "text.color": TEXT_FG, "axes.labelcolor": TEXT_FG,
            "xtick.color": TEXT_FG, "ytick.color": TEXT_FG,
            "figure.facecolor": BG, "axes.facecolor": BG,
        })

        algos = list(results.keys())
        n     = len(algos)
        fig   = plt.figure(figsize=(14, 8.5), facecolor=BG)
        fig.suptitle("  All Algorithms Comparison",
                     fontsize=14, fontfamily="monospace",
                     color=ACCENT1, x=0.5, y=0.98)

        # Grid: 2 rows × 3 cols for the 6 head-movement plots
        # + bottom strip: bar chart comparison
        gs = gridspec.GridSpec(3, 3, figure=fig,
                               height_ratios=[2, 2, 1],
                               hspace=0.55, wspace=0.35,
                               left=0.06, right=0.98,
                               top=0.93, bottom=0.07)

        algo_order = list(algos)

        for idx, name in enumerate(algo_order):
            row, col = divmod(idx, 3)
            ax = fig.add_subplot(gs[row, col])
            seq   = results[name]["seq"]
            total = results[name]["total"]
            color = ALGO_COLORS.get(name, ACCENT1)
            steps = list(range(len(seq)))

            ax.set_facecolor(BG)
            ax.yaxis.grid(True, color=GRID_C, linewidth=0.3)
            ax.xaxis.grid(True, color=GRID_C, linewidth=0.3)
            ax.set_axisbelow(True)

            # Track highlight bands
            for t in set(seq):
                ax.axhline(t, color=color, alpha=0.06, linewidth=4)

            ax.plot(steps, seq, color=color, linewidth=1.8, alpha=0.95,
                    solid_capstyle="round")

            # Markers
            req_set = set(requests)
            for i, pos in enumerate(seq):
                if pos in req_set and pos != head:
                    ax.scatter(i, pos, color=REQ_C, s=30, zorder=5,
                               edgecolors=BG, linewidths=0.5)
            ax.scatter(0, head, color=HEAD_C, s=70, zorder=6,
                       marker="D", edgecolors="white", linewidths=0.6)

            ax.set_ylim(-5, disk+5)
            ax.set_title(f"{name}  |  {total} tracks",
                         fontsize=8.5, fontfamily="monospace",
                         color=color, pad=4)
            ax.tick_params(labelsize=6, colors=TEXT_FG)
            ax.set_xlabel("Step", fontsize=6.5, fontfamily="monospace")
            ax.set_ylabel("Track", fontsize=6.5, fontfamily="monospace")

        # ── Bottom comparison bar ──
        ax_bar = fig.add_subplot(gs[2, :])
        ax_bar.set_facecolor(BG)
        names  = list(algo_order)
        totals = [results[n]["total"] for n in names]
        colors = [ALGO_COLORS.get(n, ACCENT1) for n in names]
        bars   = ax_bar.bar(names, totals, color=colors, alpha=0.85,
                            edgecolor=BG, linewidth=0.5, width=0.55)
        for bar, val in zip(bars, totals):
            ax_bar.text(bar.get_x() + bar.get_width()/2, bar.get_height()+1,
                        str(val), ha="center", va="bottom",
                        fontsize=9, fontfamily="monospace",
                        color="white", fontweight="bold")
        ax_bar.yaxis.grid(True, color=GRID_C, linewidth=0.4)
        ax_bar.set_ylabel("Total Seek Distance", fontsize=8, fontfamily="monospace")
        ax_bar.set_title("Total Seek Distance Comparison",
                         fontsize=9, fontfamily="monospace", color=ACCENT3, pad=4)
        ax_bar.tick_params(labelsize=8, colors=TEXT_FG)
        ax_bar.set_axisbelow(True)

        # Highlight best
        best_idx = totals.index(min(totals))
        bars[best_idx].set_edgecolor(ACCENT3)
        bars[best_idx].set_linewidth(2.5)

        return fig

    # ── Save Image ────────────────────────────
    def save_image(self):
        if self.fig is None:
            messagebox.showinfo("Nothing to save", "Run a simulation first.")
            return
        from tkinter.filedialog import asksaveasfilename
        path = asksaveasfilename(defaultextension=".png",
                                  filetypes=[("PNG Image", "*.png"),
                                             ("PDF", "*.pdf")],
                                  title="Save Visualization")
        if path:
            self.fig.savefig(path, dpi=150, facecolor=BG, bbox_inches="tight")
            messagebox.showinfo("Saved", f"Image saved to:\n{path}")


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    root = tk.Tk()
    app  = DiskSimApp(root)
    root.mainloop()
