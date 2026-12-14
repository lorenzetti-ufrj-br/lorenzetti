#!/usr/bin/env python3
"""Vector PDF figure and 16:9 Slide Deck generator for Lorenzetti monitoring ROOT files."""

from datetime import datetime
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import ROOT
import typer
from typing_extensions import Annotated

app = typer.Typer(
    name="report_deck",
    help="Generate individual PDF figures and a 16:9 PDF slide deck from Lorenzetti monitoring ROOT files.",
    add_completion=False,
)

SLIDE_SIZE: Tuple[float, float] = (13.33, 7.5)

GROUP_RULES: List[Tuple[str, List[str]]] = [
    ("EventInfo & Pileup", ["avgmu", "totmu", "n_clusters", "n_electrons", "event"]),
    ("Kinematics (Clusters & Electrons)", ["_et", "_e", "_eta", "_phi", "cl_e", "el_e", "pt"]),
    ("Shower Shapes", ["reta", "rphi", "weta2", "eratio", "rhad", "f0", "f1", "f2", "f3"]),
    ("Cluster Moments", ["lambda", "secondr", "fracmax", "lateral", "longitudinal"]),
    ("Electron PID", ["pid", "tight", "medium", "loose", "vloose"]),
    ("Ringer Profiles", ["ring"]),
]


def _git_short_hash() -> str:
    """Returns the current Git short commit hash, or 'unknown' if unavailable."""
    try:
        res = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True)
        return res.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _collect_histograms(directory: Any, prefix: str = "") -> Dict[str, Any]:
    """Recursively extracts TH1/TH2/TProfile objects from a ROOT TDirectory."""
    hists: Dict[str, Any] = {}
    for key in directory.GetListOfKeys():
        obj = key.ReadObj()
        name = f"{prefix}/{key.GetName()}" if prefix else key.GetName()
        if obj.InheritsFrom("TDirectory"):
            hists.update(_collect_histograms(obj, name))
        elif obj.InheritsFrom("TH1"):
            obj.SetDirectory(0)
            hists[name] = obj
    return hists


def _classify_histogram(name: str, hist: Any) -> str:
    """Assigns a histogram to a thematic slide group."""
    if hist.InheritsFrom("TH2"):
        return "2D Correlations"
    low = name.lower()
    for group_name, tokens in GROUP_RULES:
        if any(tok in low for tok in tokens):
            return group_name
    return "Other Histograms"


def _th1_to_arrays(hist: Any) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Converts a ROOT TH1/TProfile into (edges, values, errors) NumPy arrays."""
    nbins = int(hist.GetNbinsX())
    edges = np.array([hist.GetBinLowEdge(i + 1) for i in range(nbins)] + [hist.GetBinLowEdge(nbins + 1)], dtype=float)
    values = np.array([hist.GetBinContent(i + 1) for i in range(nbins)], dtype=float)
    errors = np.array([hist.GetBinError(i + 1) for i in range(nbins)], dtype=float)
    return edges, values, errors


def _th2_to_arrays(hist: Any) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Converts a ROOT TH2 into (x_edges, y_edges, z_matrix) NumPy arrays."""
    nx = int(hist.GetNbinsX())
    ny = int(hist.GetNbinsY())
    x_edges = np.array([hist.GetXaxis().GetBinLowEdge(i + 1) for i in range(nx)] + [hist.GetXaxis().GetBinUpEdge(nx)])
    y_edges = np.array([hist.GetYaxis().GetBinLowEdge(j + 1) for j in range(ny)] + [hist.GetYaxis().GetBinUpEdge(ny)])
    z = np.zeros((ny, nx), dtype=float)
    for ix in range(nx):
        for iy in range(ny):
            z[iy, ix] = float(hist.GetBinContent(ix + 1, iy + 1))
    return x_edges, y_edges, z


def _plot_single_hist(ax: Any, name: str, hist: Any, ref_hist: Optional[Any] = None) -> Optional[float]:
    """Draws a TH1 or TH2 histogram onto a Matplotlib axis and returns optional KS p-value."""
    title = hist.GetTitle() or name.split("/")[-1]
    xlabel = hist.GetXaxis().GetTitle() or ""
    ylabel = hist.GetYaxis().GetTitle() or ("Entries" if not hist.InheritsFrom("TH2") else "")

    if hist.InheritsFrom("TH2"):
        x_edges, y_edges, z = _th2_to_arrays(hist)
        mesh = ax.pcolormesh(x_edges, y_edges, z, cmap="viridis", shading="auto")
        plt.colorbar(mesh, ax=ax, fraction=0.046, pad=0.04)
        ax.set_title(title, fontsize=10, fontweight="bold", color="#0E2942")
        ax.set_xlabel(xlabel, fontsize=8)
        ax.set_ylabel(ylabel, fontsize=8)
        ax.tick_params(labelsize=8)
        return None

    edges, values, errors = _th1_to_arrays(hist)
    centers = 0.5 * (edges[:-1] + edges[1:])
    ks_pval: Optional[float] = None

    if ref_hist is not None and not ref_hist.InheritsFrom("TH2"):
        ref_edges, ref_vals, _ = _th1_to_arrays(ref_hist)
        ax.stairs(ref_vals, ref_edges, fill=True, alpha=0.28, color="#00A3E0", label="Reference")
        ax.errorbar(centers, values, yerr=errors, fmt="o", markersize=3, color="#0E2942", label="Test")
        if hist.GetEntries() > 0 and ref_hist.GetEntries() > 0:
            ks_pval = float(hist.KolmogorovTest(ref_hist))
        ax.legend(fontsize=7, frameon=False, loc="upper right")
    else:
        ax.stairs(values, edges, fill=True, alpha=0.25, color="#00A3E0")
        ax.stairs(values, edges, color="#0E2942", linewidth=1.3)

    stats = f"N={int(hist.GetEntries())}  μ={hist.GetMean():.3g}  σ={hist.GetRMS():.3g}"
    if ks_pval is not None:
        stats += f"  KS={ks_pval:.2f}"
    ax.set_title(f"{title}\n{stats}", fontsize=9, fontweight="bold", color="#0E2942")
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.tick_params(labelsize=8)
    return ks_pval


def _draw_cover_slide(
    pdf: PdfPages,
    detector: str,
    input_path: Path,
    ref_path: Optional[Path],
    total_hists: int,
) -> None:
    """Adds Slide 1 (Cover) to the PDF deck."""
    fig = plt.figure(figsize=SLIDE_SIZE)
    fig.patch.set_facecolor("#0E2942")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")

    ax.text(0.08, 0.72, "LORENZETTI MONITORING REPORT", color="#00A3E0", fontsize=16, fontweight="bold")
    ax.text(0.08, 0.58, f"Reconstruction Validation — {detector}", color="#FFFFFF", fontsize=30, fontweight="bold")
    ax.text(0.08, 0.46, f"Input: {input_path.name}", color="#EAF0F6", fontsize=14)
    if ref_path is not None:
        ax.text(0.08, 0.40, f"Reference: {ref_path.name}", color="#1FA971", fontsize=14)
    else:
        ax.text(0.08, 0.40, "Mode: Standalone Monitoring (no reference)", color="#93A2B2", fontsize=13)

    meta = (
        f"Histograms: {total_hists}   |   "
        f"Commit: {_git_short_hash()}   |   "
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    ax.text(0.08, 0.14, meta, color="#93A2B2", fontsize=11)
    pdf.savefig(fig)
    plt.close(fig)


def _draw_summary_slide(pdf: PdfPages, grouped: Dict[str, List[Tuple[str, Any]]], has_ref: bool) -> None:
    """Adds Slide 2 (Executive Summary Table) to the PDF deck."""
    fig, ax = plt.subplots(figsize=SLIDE_SIZE)
    ax.axis("off")
    ax.set_title("Executive Summary — Monitored Histogram Groups", fontsize=18, fontweight="bold", color="#0E2942", pad=16)

    rows: List[List[str]] = []
    for group_name, items in grouped.items():
        total_entries = sum(int(h.GetEntries()) for _, h in items)
        rows.append([group_name, str(len(items)), str(total_entries), "Comparison" if has_ref else "Standalone"])

    table = ax.table(
        cellText=rows,
        colLabels=["Group", "Histograms", "Total Entries", "Mode"],
        loc="center",
        cellLoc="left",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1.0, 1.8)
    for (r, _c), cell in table.get_celld().items():
        if r == 0:
            cell.set_facecolor("#0E2942")
            cell.set_text_props(color="#FFFFFF", fontweight="bold")
        else:
            cell.set_facecolor("#F7FAFC" if r % 2 == 1 else "#FFFFFF")
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def generate_monitoring_report(
    input_file: Path,
    deck_pdf: Optional[Path] = None,
    figures_dir: Optional[Path] = None,
    reference_file: Optional[Path] = None,
    detector: str = "GALTIC",
) -> Tuple[int, Optional[Path]]:
    """Generates individual PDF figures and/or a 16:9 PDF slide deck from a monitoring ROOT file.

    Args:
        input_file (Path): Path to ``expert_monitoring.root``.
        deck_pdf (Optional[Path]): Output path for the 16:9 PDF slide deck.
        figures_dir (Optional[Path]): Directory to save individual histogram PDFs.
        reference_file (Optional[Path]): Optional reference monitoring ROOT file for comparison.
        detector (str): Detector name shown on the cover slide.

    Returns:
        Tuple[int, Optional[Path]]: Number of histograms processed and path to the generated deck.
    """
    ROOT.gROOT.SetBatch(True)
    tfile = ROOT.TFile.Open(str(input_file), "READ")
    if tfile is None or tfile.IsZombie():
        raise RuntimeError(f"Cannot open monitoring ROOT file: {input_file}")
    hists = _collect_histograms(tfile)
    tfile.Close()

    ref_hists: Dict[str, Any] = {}
    if reference_file is not None and reference_file.is_file():
        rfile = ROOT.TFile.Open(str(reference_file), "READ")
        if rfile is not None and not rfile.IsZombie():
            ref_hists = _collect_histograms(rfile)
            rfile.Close()

    grouped: Dict[str, List[Tuple[str, Any]]] = {}
    for name, hist in sorted(hists.items()):
        grp = _classify_histogram(name, hist)
        grouped.setdefault(grp, []).append((name, hist))

    if figures_dir is not None:
        figures_dir.mkdir(parents=True, exist_ok=True)
        for name, hist in sorted(hists.items()):
            safe_name = name.replace("/", "__").replace(" ", "_")
            fig, ax = plt.subplots(figsize=(7.0, 4.8))
            _plot_single_hist(ax, name, hist, ref_hists.get(name))
            fig.tight_layout()
            fig.savefig(figures_dir / f"{safe_name}.pdf")
            plt.close(fig)

    if deck_pdf is not None:
        deck_pdf.parent.mkdir(parents=True, exist_ok=True)
        with PdfPages(str(deck_pdf)) as pdf:
            _draw_cover_slide(pdf, detector, input_file, reference_file, len(hists))
            _draw_summary_slide(pdf, grouped, bool(ref_hists))

            for group_name, items in grouped.items():
                per_slide = 6 if len(items) > 4 else 4
                nrows, ncols = (2, 3) if per_slide == 6 else (2, 2)
                for start in range(0, len(items), per_slide):
                    chunk = items[start : start + per_slide]
                    fig, axes = plt.subplots(nrows, ncols, figsize=SLIDE_SIZE)
                    axes_flat = np.atleast_1d(axes).ravel()
                    fig.suptitle(f"Lorenzetti Monitoring — {group_name}", fontsize=15, fontweight="bold", color="#0E2942")
                    for idx, ax in enumerate(axes_flat):
                        if idx < len(chunk):
                            hname, hobj = chunk[idx]
                            _plot_single_hist(ax, hname, hobj, ref_hists.get(hname))
                        else:
                            ax.axis("off")
                    fig.tight_layout(rect=[0, 0.02, 1, 0.94])
                    pdf.savefig(fig)
                    plt.close(fig)

    return len(hists), deck_pdf


@app.command()
def main(
    input_file: Annotated[Path, typer.Option("-i", "--input-file", help="Input monitoring ROOT file.")],
    deck: Annotated[Optional[Path], typer.Option("--deck", help="Output 16:9 PDF slide deck path.")] = Path("monitoring_deck.pdf"),
    figures_dir: Annotated[Optional[Path], typer.Option("--figures-dir", help="Directory for individual histogram PDFs.")] = None,
    reference: Annotated[Optional[Path], typer.Option("-r", "--reference", help="Optional reference ROOT file for comparison.")] = None,
    detector: Annotated[str, typer.Option("--detector", help="Detector label for the cover slide.")] = "GALTIC",
) -> None:
    """CLI entry point to generate monitoring PDF figures and 16:9 slide deck."""
    count, out_deck = generate_monitoring_report(
        input_file=input_file,
        deck_pdf=deck,
        figures_dir=figures_dir,
        reference_file=reference,
        detector=detector,
    )
    typer.echo(f"Processed {count} histograms. Deck: {out_deck}")


if __name__ == "__main__":
    app()
