"""
Adlib (intestinal region characterisation) analysis pipeline.

Input: 9 CSV files (3 tissues × 3 replicates).
Each CSV: columns  id | symbol | count
"""
from __future__ import annotations

import logging
import os
from itertools import combinations
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from .common import (
    make_enrichment_barplot,
    make_heatmap,
    make_pca_plot,
    make_volcano_plot,
    normalize_counts,
    run_de_pairwise,
    run_go_enrichment,
    run_kegg_enrichment,
)
from ..jobs import set_progress

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _load_csv(path: str, sample_name: str) -> pd.DataFrame:
    """Load a count CSV and return a single-column DataFrame (gene id as index)."""
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]

    # normalise column names
    id_col = next((c for c in df.columns if c.lower() in ("id", "gene_id", "refseq")), df.columns[0])
    sym_col = next((c for c in df.columns if c.lower() in ("symbol", "gene_symbol", "gene_name")), None)
    cnt_col = next(
        (c for c in df.columns if c.lower() in ("count", "counts", "read_count", "reads")),
        [c for c in df.columns if c not in (id_col, sym_col)][0] if sym_col else df.columns[-1],
    )

    out = df[[id_col]].copy()
    out.columns = ["id"]
    if sym_col:
        out["symbol"] = df[sym_col].values
    else:
        out["symbol"] = df[id_col].values
    out[sample_name] = pd.to_numeric(df[cnt_col], errors="coerce").fillna(0).astype(int)
    return out


def _merge_counts(
    files_dict: Dict[str, str],
    tissue_names: List[str],
    replicate_names: List[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Merge all CSV files into a count matrix.

    Returns
    -------
    count_matrix : samples × genes (int)
    metadata     : samples × {tissue}
    """
    sample_names = [
        f"{tissue}_{rep}"
        for tissue in tissue_names
        for rep in replicate_names
    ]

    merged: pd.DataFrame | None = None
    for sample in sample_names:
        key = sample  # keys in files_dict match sample names
        path = files_dict.get(key)
        if path is None:
            logger.warning("Missing file for sample %s", sample)
            continue
        df = _load_csv(path, sample)
        if merged is None:
            merged = df
        else:
            merged = merged.merge(df[["id", sample]], on="id", how="outer")

    if merged is None:
        raise ValueError("No count files could be loaded.")

    merged = merged.fillna(0)

    # Build metadata
    meta_rows = []
    for tissue in tissue_names:
        for rep in replicate_names:
            meta_rows.append({"sample": f"{tissue}_{rep}", "tissue": tissue})
    metadata = pd.DataFrame(meta_rows).set_index("sample")

    # Build count matrix (samples × genes)
    count_matrix = merged.set_index("id").drop(columns=["symbol"], errors="ignore")
    count_matrix = count_matrix[metadata.index.tolist()].T  # samples × genes
    count_matrix = count_matrix.round().astype(int)

    return count_matrix, metadata, merged.set_index("id")["symbol"] if "symbol" in merged.columns else pd.Series(dtype=str)


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def run_adlib_analysis(
    files_dict: Dict[str, str],
    params: Any,
    job_id: str,
    output_dir: str,
) -> tuple[List[dict], List[dict]]:
    """
    Execute the full Adlib analysis pipeline.

    Parameters
    ----------
    files_dict  : {sample_name: local_file_path}
    params      : AdlibParams instance
    job_id      : str (for progress updates)
    output_dir  : path to store CSV outputs

    Returns
    -------
    plots : list of {name: str, figure: plotly_json_str}
    files : list of {name: str, url: str}
    """
    plots: List[dict] = []
    output_files: List[dict] = []

    tissue_names = [t.name for t in params.tissues]
    tissue_colors = {t.name: t.color for t in params.tissues}
    replicate_names = params.replicates
    fdr = params.fdr_cutoff
    lfc = params.logfc_cutoff
    organism = params.organism.capitalize()

    # ------------------------------------------------------------------
    # Step 1: Merge count files
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 1/10: Loading and merging count files…")
    count_matrix, metadata, symbol_map = _merge_counts(files_dict, tissue_names, replicate_names)

    # ------------------------------------------------------------------
    # Step 2: Normalise
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 2/10: Normalising counts with pydeseq2…")
    log_norm = normalize_counts(count_matrix, metadata, design_factor="tissue")

    # Save normalised matrix
    norm_path = os.path.join(output_dir, "normalised_counts.csv")
    log_norm.to_csv(norm_path)
    output_files.append({"name": "Normalised Counts (CSV)", "url": f"/api/jobs/{job_id}/files/normalised_counts.csv"})

    # ------------------------------------------------------------------
    # Step 3: PCA
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 3/10: Generating PCA plot…")
    pca_json = make_pca_plot(
        expression_matrix=log_norm.T,
        metadata_df=metadata,
        color_col="tissue",
        title="PCA – Adlib (by Tissue)",
        color_map=tissue_colors,
    )
    plots.append({"name": "PCA Plot", "figure": pca_json})

    # ------------------------------------------------------------------
    # Step 4: Global heatmap
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 4/10: Building global heatmap…")
    top_n = params.heatmap_top_genes
    gene_vars = log_norm.var(axis=0)
    top_genes = gene_vars.nlargest(top_n).index
    hmap_data = log_norm[top_genes].T  # genes × samples
    # z-score by row
    row_mean = hmap_data.mean(axis=1)
    row_std = hmap_data.std(axis=1).replace(0, 1)
    hmap_z = hmap_data.subtract(row_mean, axis=0).divide(row_std, axis=0)
    # Map gene IDs to symbols where available
    row_labels = [symbol_map.get(g, g) for g in hmap_z.index]
    hmap_json = make_heatmap(
        hmap_z.values,
        row_labels,
        hmap_z.columns.tolist(),
        f"Global Heatmap – Top {top_n} Variable Genes",
    )
    plots.append({"name": "Global Heatmap", "figure": hmap_json})

    # ------------------------------------------------------------------
    # Step 5: Pairwise DE analysis
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 5/10: Running pairwise DE analysis…")
    contrasts = list(combinations(tissue_names, 2))
    all_de_results: Dict[str, pd.DataFrame] = {}

    for ref, test in contrasts:
        contrast_name = f"{test}_vs_{ref}"
        set_progress(job_id, f"Step 5/10: DE – {contrast_name}…")
        de_res = run_de_pairwise(
            count_matrix=count_matrix,
            metadata=metadata,
            group_col="tissue",
            ref_level=ref,
            test_level=test,
            fdr_cutoff=fdr,
            logfc_cutoff=lfc,
        )
        if not de_res.empty:
            # Add symbol column
            de_res.index.name = "gene_id"
            de_res = de_res.reset_index()
            de_res["symbol"] = de_res["gene_id"].map(symbol_map).fillna(de_res["gene_id"])
            de_res = de_res.set_index("gene_id")
            all_de_results[contrast_name] = de_res

            # Save CSV
            fname = f"DE_{contrast_name}.csv"
            de_res.to_csv(os.path.join(output_dir, fname))
            output_files.append({"name": f"DE Results – {contrast_name}", "url": f"/api/jobs/{job_id}/files/{fname}"})

            # Volcano plot
            vol_json = make_volcano_plot(de_res, f"Volcano – {contrast_name}", fdr, lfc)
            plots.append({"name": f"Volcano – {contrast_name}", "figure": vol_json})

    # ------------------------------------------------------------------
    # Step 6: Heatmap of significant DE genes
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 6/10: Heatmap of significant DE genes…")
    sig_genes = set()
    for de_res in all_de_results.values():
        if "significant" in de_res.columns:
            sig_genes |= set(de_res[de_res["significant"]].index.tolist())

    sig_genes = [g for g in sig_genes if g in log_norm.columns]
    if sig_genes:
        sig_hmap = log_norm[sig_genes].T
        row_mean_s = sig_hmap.mean(axis=1)
        row_std_s = sig_hmap.std(axis=1).replace(0, 1)
        sig_hmap_z = sig_hmap.subtract(row_mean_s, axis=0).divide(row_std_s, axis=0)
        sig_labels = [symbol_map.get(g, g) for g in sig_hmap_z.index]
        sig_hmap_json = make_heatmap(
            sig_hmap_z.values,
            sig_labels,
            sig_hmap_z.columns.tolist(),
            f"Significant DE Genes Heatmap (FDR<{fdr}, |logFC|>{lfc})",
        )
        plots.append({"name": "Significant DE Genes Heatmap", "figure": sig_hmap_json})
    else:
        logger.warning("No significant DE genes found at current thresholds.")

    # ------------------------------------------------------------------
    # Step 7 & 8: GO and KEGG enrichment per contrast
    # ------------------------------------------------------------------
    background_symbols = list(symbol_map.values())

    for contrast_name, de_res in all_de_results.items():
        if de_res.empty:
            continue

        sig_de = de_res[de_res.get("significant", False)]
        sig_syms = sig_de["symbol"].dropna().tolist() if "symbol" in sig_de.columns else []
        if not sig_syms:
            continue

        # GO
        set_progress(job_id, f"Step 7/10: GO enrichment – {contrast_name}…")
        go_res = run_go_enrichment(sig_syms, background_symbols, organism)
        if not go_res.empty:
            go_fname = f"GO_enrichment_{contrast_name}.csv"
            go_res.to_csv(os.path.join(output_dir, go_fname), index=False)
            output_files.append({"name": f"GO Enrichment – {contrast_name}", "url": f"/api/jobs/{job_id}/files/{go_fname}"})
            go_plot = make_enrichment_barplot(go_res, f"GO-BP Enrichment – {contrast_name}", params.top_n_terms)
            plots.append({"name": f"GO Enrichment – {contrast_name}", "figure": go_plot})

        # KEGG
        set_progress(job_id, f"Step 8/10: KEGG enrichment – {contrast_name}…")
        kegg_res = run_kegg_enrichment(sig_syms, background_symbols, organism)
        if not kegg_res.empty:
            kegg_fname = f"KEGG_enrichment_{contrast_name}.csv"
            kegg_res.to_csv(os.path.join(output_dir, kegg_fname), index=False)
            output_files.append({"name": f"KEGG Enrichment – {contrast_name}", "url": f"/api/jobs/{job_id}/files/{kegg_fname}"})
            kegg_plot = make_enrichment_barplot(kegg_res, f"KEGG Enrichment – {contrast_name}", params.top_n_terms)
            plots.append({"name": f"KEGG Enrichment – {contrast_name}", "figure": kegg_plot})

    # ------------------------------------------------------------------
    # Step 9: Target gene expression table
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 9/10: Extracting target gene expression…")
    genes_of_interest = [g.strip() for g in params.genes_of_interest if g.strip()]

    if genes_of_interest:
        # Match by symbol
        sym_to_id = {v: k for k, v in symbol_map.items()}
        target_ids = [sym_to_id[g] for g in genes_of_interest if g in sym_to_id]
        available_ids = [g for g in target_ids if g in log_norm.columns]

        if available_ids:
            target_expr = log_norm[available_ids].T
            target_expr.index = [symbol_map.get(g, g) for g in target_expr.index]
            target_fname = "target_gene_expression.csv"
            target_expr.to_csv(os.path.join(output_dir, target_fname))
            output_files.append({"name": "Target Gene Expression", "url": f"/api/jobs/{job_id}/files/{target_fname}"})

            # Heatmap of target genes
            tm = target_expr.mean(axis=1)
            ts = target_expr.std(axis=1).replace(0, 1)
            target_z = target_expr.subtract(tm, axis=0).divide(ts, axis=0)
            tgt_hmap = make_heatmap(
                target_z.values,
                target_z.index.tolist(),
                target_z.columns.tolist(),
                "Target Gene Expression Heatmap",
            )
            plots.append({"name": "Target Gene Heatmap", "figure": tgt_hmap})

    set_progress(job_id, "Step 10/10: Finalising outputs…")
    return plots, output_files
