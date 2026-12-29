"""EDM Container, Object, and Link Count Audit (checkxAOD-style)."""

from pathlib import Path
from typing import Any, Dict, List, Tuple

from rich.console import Console
from rich.table import Table


def _audit_single_file(filepath: Path) -> Tuple[int, List[Dict[str, Any]]]:
    """Discover all container branches in CollectionTree and count objects + links."""
    import ROOT
    import GaugiKernel  # noqa: F401 - loads liblorenzetti ROOT dictionaries

    f = ROOT.TFile.Open(str(filepath), "READ")
    assert f and not f.IsZombie(), f"Cannot open ROOT file: {filepath}"
    try:
        tree = f.Get("CollectionTree")
        assert tree is not None, f"Missing CollectionTree in {filepath}"
        n_evts = int(tree.GetEntries())
        branches = [b.GetName() for b in tree.GetListOfBranches()]

        stats: Dict[str, Dict[str, Any]] = {
            b: {"total": 0, "min": None, "max": 0, "links_total": 0, "links_valid": 0}
            for b in branches
        }

        for i in range(n_evts):
            tree.GetEntry(i)
            descs = list(getattr(tree, "CaloDetDescriptorContainer_CaloDetDescriptors", []))
            desc_hashes = {getattr(d, "hash", idx) for idx, d in enumerate(descs)}
            cells = list(getattr(tree, "CaloCellContainer_Cells", []))
            cell_hashes = {getattr(c, "descriptor_link", idx) for idx, c in enumerate(cells)}
            clusters = list(getattr(tree, "CaloClusterContainer_Clusters", []))

            for b in branches:
                col = getattr(tree, b, None)
                items = list(col) if col is not None and hasattr(col, "__len__") else []
                n = len(items)
                st = stats[b]
                st["total"] += n
                st["min"] = n if st["min"] is None else min(st["min"], n)
                st["max"] = max(st["max"], n)

                # Count & verify links where applicable
                if b.startswith("CaloCellContainer_") and descs:
                    for c in items:
                        st["links_total"] += 1
                        lk = getattr(c, "descriptor_link", -1)
                        if lk in desc_hashes or (0 <= lk < len(descs)):
                            st["links_valid"] += 1
                elif b.startswith("CaloClusterContainer_") and cells:
                    for cl in items:
                        for lk in getattr(cl, "cell_links", []):
                            st["links_total"] += 1
                            if lk in cell_hashes or (0 <= lk < len(cells)):
                                st["links_valid"] += 1
                elif (b.startswith("CaloRingsContainer_") or b.startswith("ElectronContainer_")) and clusters:
                    for obj in items:
                        st["links_total"] += 1
                        lk = getattr(obj, "cluster_index", getattr(obj, "cluster_link", -1))
                        if 0 <= lk < len(clusters):
                            st["links_valid"] += 1

        rows = []
        for b in branches:
            st = stats[b]
            total = st["total"]
            mean = (total / n_evts) if n_evts > 0 else 0.0
            rows.append(
                {
                    "container": b,
                    "total": total,
                    "mean": mean,
                    "min": st["min"] if st["min"] is not None else 0,
                    "max": st["max"],
                    "links_total": st["links_total"],
                    "links_valid": st["links_valid"],
                }
            )
        return n_evts, rows
    finally:
        f.Close()


def run_object_counts(files: List[Path], md_path: Path) -> None:
    """Audit all existing HIT/ESD/AOD files, print Rich tables, write Markdown, and verify zero broken links."""
    console = Console()
    md_lines = ["### EDM Container & Link Counts", ""]
    broken_total = 0

    for fp in files:
        if not fp.is_file():
            continue
        n_evts, rows = _audit_single_file(fp)

        tbl = Table(title=f"EDM Object Counts — {fp.name} ({n_evts} events)")
        tbl.add_column("Container", style="cyan")
        tbl.add_column("Total", justify="right")
        tbl.add_column("Mean / Evt", justify="right")
        tbl.add_column("Min / Max", justify="right")
        tbl.add_column("Valid Links", justify="right")

        md_lines.extend(
            [
                f"#### `{fp.name}` ({n_evts} events)",
                "",
                "| Container | Total | Mean / Evt | Min / Max | Valid Links |",
                "|---|---:|---:|---:|---:|",
            ]
        )

        for r in rows:
            if r["links_total"] > 0:
                ok = r["links_valid"] == r["links_total"]
                if not ok:
                    broken_total += r["links_total"] - r["links_valid"]
                lk_rich = f"[{'green' if ok else 'red'}]{r['links_valid']} / {r['links_total']}[/]"
                lk_md = f"{'✅' if ok else '❌'} {r['links_valid']} / {r['links_total']}"
            else:
                lk_rich = "-"
                lk_md = "-"

            tbl.add_row(
                r["container"],
                str(r["total"]),
                f"{r['mean']:.2f}",
                f"{r['min']} / {r['max']}",
                lk_rich,
            )
            md_lines.append(
                f"| `{r['container']}` | {r['total']} | {r['mean']:.2f} | {r['min']} / {r['max']} | {lk_md} |"
            )

        console.print(tbl)
        md_lines.append("")

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    assert broken_total == 0, f"Detected {broken_total} broken EDM links during object count audit!"
