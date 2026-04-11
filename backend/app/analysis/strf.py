"""
ST vs RF (Starved vs Refed) analysis pipeline.

Input: 18 CSV files (3 tissues × 2 conditions × 3 replicates).
Each CSV: columns  id | symbol | count
"""
from __future__ import annotations

import logging
import os
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from .common import (
    make_enrichment_barplot,
    make_heatmap,
    make_pca_plot,
    make_scatter_plot,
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
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]

    id_col = next((c for c in df.columns if c.lower() in ("id", "gene_id", "refseq")), df.columns[0])
    sym_col = next((c for c in df.columns if c.lower() in ("symbol", "gene_symbol", "gene_name")), None)
    cnt_col = next(
        (c for c in df.columns if c.lower() in ("count", "counts", "read_count", "reads")),
        [c for c in df.columns if c not in (id_col, sym_col)][0] if sym_col else df.columns[-1],
    )

    out = df[[id_col]].copy()
    out.columns = ["id"]
    out["symbol"] = df[sym_col].values if sym_col else df[id_col].values
    out[sample_name] = pd.to_numeric(df[cnt_col], errors="coerce").fillna(0).astype(int)
    return out


def _merge_counts(
    files_dict: Dict[str, str],
    tissue_names: List[str],
    condition_names: List[str],
    n_replicates: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """
    Merge all CSV files into a count matrix.

    Returns
    -------
    count_matrix : samples × genes (int)
    metadata     : samples × {tissue, condition}
    symbol_map   : gene_id → symbol Series
    """
    sample_names = [
        f"{tissue}_{cond}_R{r+1}"
        for tissue in tissue_names
        for cond in condition_names
        for r in range(n_replicates)
    ]

    merged: pd.DataFrame | None = None
    for sample in sample_names:
        path = files_dict.get(sample)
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

    # Metadata
    meta_rows = []
    for tissue in tissue_names:
        for cond in condition_names:
            for r in range(n_replicates):
                meta_rows.append({
                    "sample": f"{tissue}_{cond}_R{r+1}",
                    "tissue": tissue,
                    "condition": cond,
                    "tissue_condition": f"{tissue}_{cond}",
                })
    metadata = pd.DataFrame(meta_rows).set_index("sample")

    count_matrix = merged.set_index("id").drop(columns=["symbol"], errors="ignore")
    available_samples = [s for s in metadata.index if s in count_matrix.columns]
    count_matrix = count_matrix[available_samples].T
    count_matrix = count_matrix.round().astype(int)
    metadata = metadata.loc[available_samples]

    symbol_map = merged.set_index("id")["symbol"] if "symbol" in merged.columns else pd.Series(dtype=str)
    return count_matrix, metadata, symbol_map


# ---------------------------------------------------------------------------
# Venn diagram data
# ---------------------------------------------------------------------------

def _make_venn_table(
    de_by_tissue: Dict[str, pd.DataFrame],
    tissue_names: List[str],
    fdr: float,
    lfc: float,
) -> str:
    """
    Build an upset-style table and return a Plotly figure JSON showing
    overlap counts between tissues (Venn-like bar chart).
    """
    import plotly.graph_objects as go

    sig_sets = {}
    for tissue, de_res in de_by_tissue.items():
        if de_res.empty:
            sig_sets[tissue] = set()
        else:
            sig_sets[tissue] = set(de_res[de_res.get("significant", False)].index.tolist())

    # Pairwise and triple overlaps
    labels, values, colors_bar = [], [], []
    for tissue in tissue_names:
        if tissue in sig_sets:
            labels.append(f"{tissue} unique")
            others = [sig_sets[t] for t in tissue_names if t != tissue and t in sig_sets]
            union_others = set().union(*others) if others else set()
            values.append(len(sig_sets[tissue] - union_others))
            colors_bar.append("steelblue")

    # Pairwise overlaps
    tn = [t for t in tissue_names if t in sig_sets]
    from itertools import combinations as comb
    for a, b in comb(tn, 2):
        inter = sig_sets[a] & sig_sets[b]
        if len(tn) > 2:
            # exclude triple overlap
            others = [sig_sets[t] for t in tn if t not in (a, b)]
            union_others = set().union(*others)
            inter = inter - union_others
        labels.append(f"{a} ∩ {b}")
        values.append(len(inter))
        colors_bar.append("orange")

    if len(tn) >= 3:
        triple = set.intersection(*[sig_sets[t] for t in tn])
        labels.append("All tissues")
        values.append(len(triple))
        colors_bar.append("green")

    fig = go.Figure(
        go.Bar(x=labels, y=values, marker_color=colors_bar)
    )
    fig.update_layout(
        title="DE Gene Overlap Across Tissues",
        xaxis_title="Group",
        yaxis_title="Number of DE Genes",
        height=450,
    )
    return fig.to_json()


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def run_strf_analysis(
    files_dict: Dict[str, str],
    params: Any,
    job_id: str,
    output_dir: str,
) -> tuple[List[dict], List[dict]]:
    """
    Execute the full ST vs RF analysis pipeline.
    """
    plots: List[dict] = []
    output_files: List[dict] = []

    tissue_names = [t.name for t in params.tissues]
    tissue_colors = {t.name: t.color for t in params.tissues}
    condition_names = [c.name for c in params.conditions]
    condition_colors = {c.name: c.color for c in params.conditions}
    n_rep = params.n_replicates
    fdr = params.fdr_cutoff
    lfc = params.logfc_cutoff
    organism = params.organism.capitalize()

    # ------------------------------------------------------------------
    # Step 1: Merge count files
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 1/10: Loading and merging count files…")
    count_matrix, metadata, symbol_map = _merge_counts(
        files_dict, tissue_names, condition_names, n_rep
    )

    # ------------------------------------------------------------------
    # Step 2: Per-tissue normalisation + combined log-norm matrix
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 2/10: Normalising counts per tissue…")
    log_norm_parts = []
    for tissue in tissue_names:
        tissue_samples = metadata[metadata["tissue"] == tissue].index.tolist()
        tissue_samples = [s for s in tissue_samples if s in count_matrix.index]
        if not tissue_samples:
            continue
        sub_counts = count_matrix.loc[tissue_samples]
        sub_meta = metadata.loc[tissue_samples, ["condition"]]
        log_norm_t = normalize_counts(sub_counts, sub_meta, design_factor="condition")
        log_norm_parts.append(log_norm_t)

    if not log_norm_parts:
        raise ValueError("Normalisation produced no results.")

    # Align all parts to the same gene set
    common_genes = log_norm_parts[0].columns
    for part in log_norm_parts[1:]:
        common_genes = common_genes.intersection(part.columns)
    log_norm = pd.concat([part[common_genes] for part in log_norm_parts], axis=0)
    log_norm = log_norm.reindex(count_matrix.index).fillna(0.0)

    # Save
    norm_path = os.path.join(output_dir, "normalised_counts.csv")
    log_norm.to_csv(norm_path)
    output_files.append({"name": "Normalised Counts (CSV)", "url": f"/api/jobs/{job_id}/files/normalised_counts.csv"})

    # ------------------------------------------------------------------
    # Step 3: Combined PCA (coloured by tissue + condition)
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 3/10: Generating PCA plot…")
    pca_json = make_pca_plot(
        expression_matrix=log_norm.T,
        metadata_df=metadata,
        color_col="tissue",
        symbol_col="condition",
        title="PCA – ST vs RF (by Tissue & Condition)",
        color_map=tissue_colors,
    )
    plots.append({"name": "PCA Plot", "figure": pca_json})

    # ------------------------------------------------------------------
    # Step 4: Global heatmap (top variable genes)
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 4/10: Building global heatmap…")
    top_n = params.top_var_genes
    gene_vars = log_norm.var(axis=0)
    top_genes = gene_vars.nlargest(top_n).index
    hmap_data = log_norm[top_genes].T
    row_mean = hmap_data.mean(axis=1)
    row_std = hmap_data.std(axis=1).replace(0, 1)
    hmap_z = hmap_data.subtract(row_mean, axis=0).divide(row_std, axis=0)
    row_labels = [symbol_map.get(g, g) for g in hmap_z.index]
    hmap_json = make_heatmap(
        hmap_z.values,
        row_labels,
        hmap_z.columns.tolist(),
        f"Global Heatmap – Top {top_n} Variable Genes",
    )
    plots.append({"name": "Global Heatmap", "figure": hmap_json})

    # ------------------------------------------------------------------
    # Steps 5-9: Per-tissue analysis
    # ------------------------------------------------------------------
    cond_ref = condition_names[0]   # e.g. "ST"
    cond_test = condition_names[1]  # e.g. "RF"
    contrast_name_global = f"{cond_test}_vs_{cond_ref}"

    de_by_tissue: Dict[str, pd.DataFrame] = {}

    for tissue in tissue_names:
        set_progress(job_id, f"Step 5/10: DE analysis – {tissue} ({contrast_name_global})…")

        tissue_samples = metadata[metadata["tissue"] == tissue].index.tolist()
        tissue_samples = [s for s in tissue_samples if s in count_matrix.index]
        if not tissue_samples:
            continue

        sub_counts = count_matrix.loc[tissue_samples]
        sub_meta = metadata.loc[tissue_samples, ["condition"]]

        de_res = run_de_pairwise(
            count_matrix=sub_counts,
            metadata=sub_meta,
            group_col="condition",
            ref_level=cond_ref,
            test_level=cond_test,
            fdr_cutoff=fdr,
            logfc_cutoff=lfc,
        )

        if not de_res.empty:
            de_res.index.name = "gene_id"
            de_res = de_res.reset_index()
            de_res["symbol"] = de_res["gene_id"].map(symbol_map).fillna(de_res["gene_id"])
            de_res = de_res.set_index("gene_id")
            de_by_tissue[tissue] = de_res

            fname = f"DE_{tissue}_{contrast_name_global}.csv"
            de_res.to_csv(os.path.join(output_dir, fname))
            output_files.append({"name": f"DE Results – {tissue}", "url": f"/api/jobs/{job_id}/files/{fname}"})

            # Volcano
            vol_json = make_volcano_plot(de_res, f"Volcano – {tissue} ({contrast_name_global})", fdr, lfc)
            plots.append({"name": f"Volcano – {tissue}", "figure": vol_json})

        # --- Scatter plot: mean expression ST vs RF ---
        set_progress(job_id, f"Step 6/10: Scatter plot – {tissue}…")
        st_samples = [s for s in tissue_samples if metadata.loc[s, "condition"] == cond_ref]
        rf_samples = [s for s in tissue_samples if metadata.loc[s, "condition"] == cond_test]
        if st_samples and rf_samples:
            sub_log = log_norm.loc[tissue_samples] if all(s in log_norm.index for s in tissue_samples) else None
            if sub_log is not None:
                mean_st = sub_log.loc[st_samples].mean(axis=0)
                mean_rf = sub_log.loc[rf_samples].mean(axis=0)
                highlight = None
                if tissue in de_by_tissue and not de_by_tissue[tissue].empty:
                    sig_ids = de_by_tissue[tissue][de_by_tissue[tissue].get("significant", False)].index
                    highlight = pd.Series([g in sig_ids for g in mean_st.index], index=mean_st.index)
                scatter_json = make_scatter_plot(
                    x_vals=mean_st,
                    y_vals=mean_rf,
                    gene_names=mean_st.index.map(lambda g: symbol_map.get(g, g)),
                    title=f"Mean Expression – {tissue} ({cond_ref} vs {cond_test})",
                    xlabel=f"Mean log2 ({cond_ref})",
                    ylabel=f"Mean log2 ({cond_test})",
                    highlight=highlight,
                )
                plots.append({"name": f"Scatter – {tissue}", "figure": scatter_json})

        # --- Significant genes heatmap per tissue ---
        set_progress(job_id, f"Step 7/10: Significant DE heatmap – {tissue}…")
        if tissue in de_by_tissue:
            de_t = de_by_tissue[tissue]
            sig_ids = de_t[de_t.get("significant", False)].index.tolist()
            sig_ids = [g for g in sig_ids if g in log_norm.columns]
            if sig_ids:
                sub_log_t = log_norm.loc[tissue_samples, sig_ids].T
                rm = sub_log_t.mean(axis=1)
                rs = sub_log_t.std(axis=1).replace(0, 1)
                z = sub_log_t.subtract(rm, axis=0).divide(rs, axis=0)
                r_labels = [symbol_map.get(g, g) for g in z.index]
                sig_hmap_json = make_heatmap(
                    z.values,
                    r_labels,
                    z.columns.tolist(),
                    f"Significant DE Heatmap – {tissue} ({contrast_name_global})",
                )
                plots.append({"name": f"DE Heatmap – {tissue}", "figure": sig_hmap_json})

        # --- GO + KEGG enrichment per tissue ---
        if tissue in de_by_tissue:
            de_t = de_by_tissue[tissue]
            sig_de = de_t[de_t.get("significant", False)]
            sig_syms = sig_de["symbol"].dropna().tolist() if "symbol" in sig_de.columns else []
            background_symbols = list(symbol_map.values())

            if sig_syms:
                set_progress(job_id, f"Step 8/10: GO enrichment – {tissue}…")
                go_res = run_go_enrichment(sig_syms, background_symbols, organism)
                if not go_res.empty:
                    go_fname = f"GO_enrichment_{tissue}.csv"
                    go_res.to_csv(os.path.join(output_dir, go_fname), index=False)
                    output_files.append({"name": f"GO Enrichment – {tissue}", "url": f"/api/jobs/{job_id}/files/{go_fname}"})
                    go_plot = make_enrichment_barplot(go_res, f"GO-BP Enrichment – {tissue}", params.top_n_terms)
                    plots.append({"name": f"GO Enrichment – {tissue}", "figure": go_plot})

                set_progress(job_id, f"Step 9/10: KEGG enrichment – {tissue}…")
                kegg_res = run_kegg_enrichment(sig_syms, background_symbols, organism)
                if not kegg_res.empty:
                    kegg_fname = f"KEGG_enrichment_{tissue}.csv"
                    kegg_res.to_csv(os.path.join(output_dir, kegg_fname), index=False)
                    output_files.append({"name": f"KEGG Enrichment – {tissue}", "url": f"/api/jobs/{job_id}/files/{kegg_fname}"})
                    kegg_plot = make_enrichment_barplot(kegg_res, f"KEGG Enrichment – {tissue}", params.top_n_terms)
                    plots.append({"name": f"KEGG Enrichment – {tissue}", "figure": kegg_plot})

    # ------------------------------------------------------------------
    # Step 10: Venn diagram (overlap of DE genes)
    # ------------------------------------------------------------------
    set_progress(job_id, "Step 10/10: Computing DE gene overlap (Venn)…")
    venn_json = _make_venn_table(de_by_tissue, tissue_names, fdr, lfc)
    plots.append({"name": "DE Gene Overlap", "figure": venn_json})

    # Save overlap table
    overlap_rows = []
    for tissue, de_res in de_by_tissue.items():
        if not de_res.empty:
            sig = de_res[de_res.get("significant", False)].copy()
            sig["tissue"] = tissue
            overlap_rows.append(sig)
    if overlap_rows:
        overlap_df = pd.concat(overlap_rows)
        overlap_path = os.path.join(output_dir, "DE_gene_overlap.csv")
        overlap_df.to_csv(overlap_path)
        output_files.append({"name": "DE Gene Overlap Table", "url": f"/api/jobs/{job_id}/files/DE_gene_overlap.csv"})

    return plots, output_files
