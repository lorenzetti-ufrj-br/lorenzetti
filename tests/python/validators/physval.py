"""Physics validation (PhysVal / dcube-style) against versioned JSON references.

Always generates a publication-quality PDF report (``physval_report.pdf``) with
overlay histograms, ratio subplots, and a cover summary table. Supports interactive
review (``--review``) and controlled reference updates (``--update-ref``).
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple
import json
import math
import subprocess

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.gridspec import GridSpec
from rich.console import Console
from rich.table import Table

# (variable_key, display_label, (xmin, xmax, nbins), tol_sigma, max_ks)
PHYSVAL_SPECS: List[Tuple[str, str, Tuple[float, float, int], float, float]] = [
    ("et", r"$E_T\ [\mathrm{GeV}]$", (0.0, 100.0, 20), 4.0, 0.35),
    ("reta", r"$R_\eta$", (0.5, 1.05, 22), 4.0, 0.35),
    ("rphi", r"$R_\phi$", (0.5, 1.05, 22), 4.0, 0.35),
    ("rhad", r"$R_{\mathrm{had}}$", (-0.1, 0.4, 20), 4.0, 0.35),
    ("eratio", r"$E_{\mathrm{ratio}}$", (0.0, 1.05, 21), 4.0, 0.35),
    ("weta2", r"$w_{\eta 2}$", (0.0, 0.03, 20), 4.0, 0.35),
    ("f1", r"$f_1$", (0.0, 0.8, 20), 4.0, 0.35),
    ("f3", r"$f_3$", (0.0, 0.25, 20), 4.0, 0.35),
]


def _extract_aod_variables(aod_path: Path) -> Dict[str, np.ndarray]:
    """Extract CaloCluster physics distributions from Zee.AOD.root."""
    import ROOT
    import GaugiKernel  # noqa: F401 - ensures liblorenzetti ROOT dictionaries are loaded

    data: Dict[str, List[float]] = {spec[0]: [] for spec in PHYSVAL_SPECS}
    f = ROOT.TFile.Open(str(aod_path), "READ")
    assert f and not f.IsZombie(), f"Cannot open AOD file: {aod_path}"
    try:
        tree = f.Get("CollectionTree")
        assert tree is not None, f"Missing CollectionTree in {aod_path}"
        for i in range(tree.GetEntries()):
            tree.GetEntry(i)
            for cl in getattr(tree, "CaloClusterContainer_Clusters", []):
                for key, _, _, _, _ in PHYSVAL_SPECS:
                    val = float(getattr(cl, key, float("nan")))
                    if key == "et":
                        val /= 1000.0  # MeV -> GeV
                    if math.isfinite(val):
                        data[key].append(val)
    finally:
        f.Close()
    return {k: np.asarray(v, dtype=float) for k, v in data.items()}


def _summarize_variable(arr: np.ndarray, xmin: float, xmax: float, nbins: int) -> Dict[str, Any]:
    """Compute compact summary statistics and binned histogram counts."""
    counts, edges = np.histogram(arr, bins=nbins, range=(xmin, xmax))
    return {
        "count": int(arr.size),
        "mean": round(float(np.mean(arr)), 6) if arr.size else 0.0,
        "std": round(float(np.std(arr)), 6) if arr.size else 0.0,
        "p50": round(float(np.median(arr)), 6) if arr.size else 0.0,
        "bin_edges": [round(float(x), 6) for x in edges],
        "bin_counts": [int(c) for c in counts],
    }


def _ks_distance_binned(c_ref: np.ndarray, c_cur: np.ndarray) -> float:
    """Compute Kolmogorov-Smirnov distance between two binned histograms."""
    s_ref = float(np.sum(c_ref))
    s_cur = float(np.sum(c_cur))
    if s_ref <= 0.0 or s_cur <= 0.0:
        return 0.0
    cdf_ref = np.cumsum(c_ref) / s_ref
    cdf_cur = np.cumsum(c_cur) / s_cur
    return float(np.max(np.abs(cdf_ref - cdf_cur)))


def _build_pdf_report(
    pdf_path: Path,
    results: List[Dict[str, Any]],
    detector: str,
    version: int,
    seed: int,
    nov: int,
) -> None:
    """Always generate a publication-quality ATLAS-style PhysVal PDF with ratio plots."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(str(pdf_path)) as pdf:
        # Page 1: Cover summary table
        fig, ax = plt.subplots(figsize=(11.69, 8.27))
        ax.axis("off")
        ax.text(
            0.5, 0.94,
            f"Lorenzetti Physics Validation Report — {detector} v{version}",
            ha="center", va="top", fontsize=16, fontweight="bold", color="#0E2942",
        )
        ax.text(
            0.5, 0.89,
            f"Seed={seed}  |  Events={nov}  |  Generated={datetime.now().isoformat(timespec='seconds')}",
            ha="center", va="top", fontsize=10, color="#495057",
        )
        col_labels = ["Variable", "Ref Mean", "Cur Mean", "Delta (%)", "Delta (sigma)", "KS", "Status"]
        rows = [
            [
                r["key"],
                f"{r['ref_mean']:.4f}",
                f"{r['cur_mean']:.4f}",
                f"{r['delta_pct']:+.2f}%",
                f"{r['delta_sigma']:.2f}",
                f"{r['ks']:.3f}",
                r["status"],
            ]
            for r in results
        ]
        tbl = ax.table(cellText=rows, colLabels=col_labels, loc="center", cellLoc="center")
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(10)
        tbl.scale(1.0, 1.8)
        for (row_i, _), cell in tbl.get_celld().items():
            if row_i == 0:
                cell.set_facecolor("#0E2942")
                cell.set_text_props(color="white", fontweight="bold")
            else:
                st = results[row_i - 1]["status"]
                if st == "FAIL":
                    cell.set_facecolor("#FDE8E8")
                elif st == "WARN":
                    cell.set_facecolor("#FEF3C7")
                elif row_i % 2 == 0:
                    cell.set_facecolor("#F7FAFC")
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        # Following pages: 2x2 grid of ATLAS-style overlay + ratio histograms
        for page_start in range(0, len(results), 4):
            chunk = results[page_start : page_start + 4]
            fig = plt.figure(figsize=(11.69, 8.27))
            outer = GridSpec(2, 2, figure=fig, wspace=0.25, hspace=0.35)
            for idx, r in enumerate(chunk):
                inner = outer[idx // 2, idx % 2].subgridspec(2, 1, height_ratios=[3, 1], hspace=0.06)
                ax_top = fig.add_subplot(inner[0])
                ax_bot = fig.add_subplot(inner[1], sharex=ax_top)

                edges = np.asarray(r["edges"], dtype=float)
                centers = 0.5 * (edges[:-1] + edges[1:])
                widths = edges[1:] - edges[:-1]
                c_ref = np.asarray(r["ref_counts"], dtype=float)
                c_cur = np.asarray(r["cur_counts"], dtype=float)
                err_cur = np.sqrt(np.maximum(c_cur, 0.0))

                # Reference (black line) and New (blue line) — unfilled step histograms
                ax_top.stairs(
                    c_ref, edges, color="black", linewidth=1.6, fill=False, label="Reference",
                )
                ax_top.stairs(
                    c_cur, edges, color="#0d6efd", linewidth=1.6, fill=False, label="New",
                )
                ax_top.errorbar(
                    centers, c_cur, yerr=err_cur, fmt="none", ecolor="#0d6efd",
                    elinewidth=0.9, capsize=2, alpha=0.8,
                )
                ax_top.set_ylabel("Entries", fontsize=9)
                ax_top.legend(loc="upper right", fontsize=8, frameon=False)
                ax_top.tick_params(labelbottom=False)
                ax_top.grid(True, linestyle="--", alpha=0.25)

                badge_color = {"PASS": "#1FA971", "WARN": "#F4B740", "FAIL": "#D64545"}[r["status"]]
                ax_top.set_title(
                    f"{r['label']}  —  Δ={r['delta_sigma']:.2f}σ, KS={r['ks']:.3f} [{r['status']}]",
                    fontsize=10, fontweight="bold", color=badge_color,
                )

                # Ratio subplot (New / Reference)
                with np.errstate(divide="ignore", invalid="ignore"):
                    ratio = np.where(c_ref > 0, c_cur / c_ref, np.nan)
                ax_bot.axhline(1.0, color="black", linestyle="--", linewidth=0.9)
                ax_bot.plot(centers, ratio, "o", color="#0d6efd", markersize=3.2)
                ax_bot.set_ylim(0.5, 1.5)
                ax_bot.set_ylabel("New/Ref", fontsize=8)
                ax_bot.set_xlabel(r["label"], fontsize=9)
                ax_bot.grid(True, linestyle="--", alpha=0.25)

            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)


def run_physval(
    aod_path: Path,
    ref_path: Path,
    pdf_path: Path,
    *,
    detector: str,
    version: int,
    seed: int,
    nov: int,
    update_ref: bool = False,
    review_ref: bool = False,
) -> None:
    """Compare AOD physics distributions against reference JSON and always emit PDF report."""
    console = Console()
    extracted = _extract_aod_variables(aod_path)
    current_vars = {
        key: _summarize_variable(extracted[key], xmin, xmax, nbins)
        for key, _, (xmin, xmax, nbins), _, _ in PHYSVAL_SPECS
    }
    current_doc = {
        "metadata": {
            "detector": detector,
            "version": version,
            "seed": seed,
            "nov": nov,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        },
        "variables": current_vars,
    }

    if update_ref or not ref_path.is_file():
        ref_path.parent.mkdir(parents=True, exist_ok=True)
        ref_path.write_text(json.dumps(current_doc, indent=2) + "\n", encoding="utf-8")
        console.print(f"[bold green]Reference written:[/] {ref_path}")

    ref_doc = json.loads(ref_path.read_text(encoding="utf-8"))
    ref_vars = ref_doc.get("variables", {})

    results: List[Dict[str, Any]] = []
    any_fail = False
    for key, label, (xmin, xmax, nbins), tol_sigma, max_ks in PHYSVAL_SPECS:
        cur = current_vars[key]
        ref = ref_vars.get(key, cur)
        n_eff = max(1, cur["count"])
        sem = max(ref["std"] / math.sqrt(n_eff), 1e-4)
        delta_sigma = abs(cur["mean"] - ref["mean"]) / sem
        delta_pct = (100.0 * (cur["mean"] - ref["mean"]) / abs(ref["mean"])) if abs(ref["mean"]) > 1e-9 else 0.0
        ks = _ks_distance_binned(np.asarray(ref["bin_counts"]), np.asarray(cur["bin_counts"]))

        if delta_sigma > tol_sigma or ks > max_ks:
            status = "FAIL"
            any_fail = True
        elif delta_sigma > 0.75 * tol_sigma or ks > 0.75 * max_ks:
            status = "WARN"
        else:
            status = "PASS"

        results.append(
            {
                "key": key,
                "label": label,
                "ref_mean": ref["mean"],
                "cur_mean": cur["mean"],
                "delta_pct": delta_pct,
                "delta_sigma": delta_sigma,
                "ks": ks,
                "status": status,
                "edges": cur["bin_edges"],
                "ref_counts": ref["bin_counts"],
                "cur_counts": cur["bin_counts"],
            }
        )

    _build_pdf_report(pdf_path, results, detector=detector, version=version, seed=seed, nov=nov)

    # Always emit a Markdown summary alongside physval_report.pdf (for GitHub Actions & PR comments)
    md_path = pdf_path.with_name("physval_summary.md")
    md_lines = [
        f"### Physics Validation (`{detector} v{version}`, seed={seed}, nov={nov})",
        "",
        "| Variable | Ref Mean | Cur Mean | Delta (%) | Delta (σ) | KS | Status |",
        "|---|---:|---:|---:|---:|---:|:---:|",
    ]
    icon_map = {"PASS": "✅ PASS", "WARN": "⚠️ WARN", "FAIL": "❌ FAIL"}
    for r in results:
        md_lines.append(
            f"| `{r['key']}` | {r['ref_mean']:.4f} | {r['cur_mean']:.4f} | "
            f"{r['delta_pct']:+.2f}% | {r['delta_sigma']:.2f} | {r['ks']:.3f} | {icon_map[r['status']]} |"
        )
    md_lines.append("")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    tbl = Table(title=f"PhysVal Comparison ({detector} v{version}) -> {pdf_path}")
    tbl.add_column("Variable", style="cyan")
    tbl.add_column("Ref Mean", justify="right")
    tbl.add_column("Cur Mean", justify="right")
    tbl.add_column("Delta (%)", justify="right")
    tbl.add_column("Delta (σ)", justify="right")
    tbl.add_column("KS", justify="right")
    tbl.add_column("Status")
    for r in results:
        color = {"PASS": "green", "WARN": "yellow", "FAIL": "red"}[r["status"]]
        tbl.add_row(
            r["key"], f"{r['ref_mean']:.4f}", f"{r['cur_mean']:.4f}",
            f"{r['delta_pct']:+.2f}%", f"{r['delta_sigma']:.2f}", f"{r['ks']:.3f}",
            f"[bold {color}]{r['status']}[/]",
        )
    console.print(tbl)
    console.print(f"[bold cyan]PDF Report:[/] {pdf_path}")

    if review_ref:
        ans = input(f"Update reference '{ref_path}'? [y/N]: ").strip().lower()
        if ans in ("y", "yes"):
            ref_path.write_text(json.dumps(current_doc, indent=2) + "\n", encoding="utf-8")
            console.print(f"[bold green]Reference updated:[/] {ref_path}")
            subprocess.run(["git", "diff", "--stat", str(ref_path)], check=False)
            return

    if any_fail and not update_ref:
        raise AssertionError(f"PhysVal regression detected! Inspect {pdf_path}")
