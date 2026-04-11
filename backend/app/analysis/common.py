"""
Shared analysis utilities:
  - Count normalisation via pydeseq2
  - Gene ID mapping via mygene
  - Enrichment analysis via gseapy
  - Plotly heatmap / PCA helpers
  - Pairwise DE via pydeseq2
"""
from __future__ import annotations

import logging
import warnings
from typing import List, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

def normalize_counts(
    count_df: pd.DataFrame,
    metadata_df: pd.DataFrame,
    design_factor: str = "condition",
) -> pd.DataFrame:
    """
    Normalise a raw count matrix using pydeseq2 (median-of-ratios, equivalent
    to DESeq2 size-factor normalisation) and return log2-normalised expression.

    Parameters
    ----------
    count_df : pd.DataFrame
        Rows = samples, columns = genes.  Values must be non-negative integers.
    metadata_df : pd.DataFrame
        Rows = samples (same order as count_df), must contain `design_factor`.
    design_factor : str
        Column in metadata_df to use as the design factor.

    Returns
    -------
    pd.DataFrame
        log2(normalised_counts + 1) with the same shape as count_df.
    """
    try:
        from pydeseq2.dds import DeseqDataSet

        # pydeseq2 requires integer counts – round and cast
        counts_int = count_df.round().astype(int)

        # Drop genes that are all-zero (pydeseq2 will error otherwise)
        gene_sums = counts_int.sum(axis=0)
        keep_genes = gene_sums[gene_sums > 0].index
        counts_int = counts_int[keep_genes]

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dds = DeseqDataSet(
                counts=counts_int,
                metadata=metadata_df,
                design_factors=design_factor,
                quiet=True,
            )
            dds.fit_size_factors()

        size_factors = pd.Series(
            dds.obsm["size_factors"] if "size_factors" in dds.obsm else dds.size_factors,
            index=count_df.index,
        )
        norm = count_df.divide(size_factors, axis=0)
        log_norm = np.log2(norm + 1)
        # Re-add any all-zero genes as zeros
        log_norm = log_norm.reindex(columns=count_df.columns, fill_value=0.0)
        return log_norm

    except Exception as exc:
        logger.warning("pydeseq2 normalisation failed (%s); falling back to CPM.", exc)
        # Fallback: simple CPM + log2
        lib_sizes = count_df.sum(axis=1)
        cpm = count_df.divide(lib_sizes, axis=0) * 1e6
        return np.log2(cpm + 1)


# ---------------------------------------------------------------------------
# Gene ID mapping
# ---------------------------------------------------------------------------

def gene_id_mapping(
    gene_ids: List[str],
    from_type: str = "refseq",
    to_type: str = "entrezgene",
    organism: str = "mouse",
) -> pd.DataFrame:
    """
    Map gene identifiers using mygene.

    Returns a DataFrame with columns [from_type, to_type].
    Unmapped genes are silently dropped.
    """
    try:
        import mygene

        mg = mygene.MyGeneInfo()
        species = "mouse" if organism.lower() in ("mouse", "mus musculus") else "human"
        results = mg.querymany(
            gene_ids,
            scopes=from_type,
            fields=to_type,
            species=species,
            returnall=False,
            verbose=False,
        )
        rows = []
        for r in results:
            if "notfound" in r and r["notfound"]:
                continue
            val = r.get(to_type)
            if val is not None:
                rows.append({"query": r["query"], to_type: str(val)})
        return pd.DataFrame(rows).rename(columns={"query": from_type})
    except Exception as exc:
        logger.warning("Gene ID mapping failed: %s", exc)
        return pd.DataFrame(columns=[from_type, to_type])


# ---------------------------------------------------------------------------
# Enrichment
# ---------------------------------------------------------------------------

def run_enrichment(
    gene_list: List[str],
    background: Optional[List[str]],
    organism: str,
    gene_set: str,
) -> pd.DataFrame:
    """
    Run Enrichr via gseapy.

    Returns the results DataFrame, or an empty DataFrame on failure.
    """
    if not gene_list:
        return pd.DataFrame()
    try:
        import gseapy as gp

        enr = gp.enrichr(
            gene_list=gene_list,
            gene_sets=[gene_set],
            organism=organism.capitalize(),
            background=background if background else "hsapiens_gene_ensembl",
            outdir=None,
            verbose=False,
        )
        return enr.results
    except Exception as exc:
        logger.warning("Enrichment failed for gene_set=%s: %s", gene_set, exc)
        return pd.DataFrame()


def run_go_enrichment(
    gene_symbols: List[str],
    background_symbols: Optional[List[str]],
    organism: str = "Mouse",
) -> pd.DataFrame:
    return run_enrichment(
        gene_symbols, background_symbols, organism, "GO_Biological_Process_2023"
    )


def run_kegg_enrichment(
    gene_symbols: List[str],
    background_symbols: Optional[List[str]],
    organism: str = "Mouse",
) -> pd.DataFrame:
    gene_set = (
        "KEGG_2019_Mouse" if organism.lower() in ("mouse", "mus musculus") else "KEGG_2021_Human"
    )
    return run_enrichment(gene_symbols, background_symbols, organism, gene_set)


# ---------------------------------------------------------------------------
# Plotly helpers
# ---------------------------------------------------------------------------

def make_heatmap(
    data_matrix: np.ndarray,
    row_labels: List[str],
    col_labels: List[str],
    title: str,
    colorscale: str = "RdBu_r",
) -> str:
    """
    Build a Plotly heatmap and return its JSON representation.
    data_matrix rows = genes, columns = samples (already z-scored or log-normalised).
    """
    import plotly.graph_objects as go

    # Cap the number of rows for rendering performance
    MAX_ROWS = 2000
    if data_matrix.shape[0] > MAX_ROWS:
        data_matrix = data_matrix[:MAX_ROWS]
        row_labels = row_labels[:MAX_ROWS]

    height = max(400, min(len(row_labels) * 12, 4000))

    fig = go.Figure(
        data=go.Heatmap(
            z=data_matrix,
            x=col_labels,
            y=row_labels,
            colorscale=colorscale,
            zmid=0,
        )
    )
    fig.update_layout(
        title=title,
        height=height,
        margin=dict(l=150, r=50, t=60, b=80),
        yaxis=dict(autorange="reversed", tickfont=dict(size=max(6, min(10, 300 // len(row_labels))))),
    )
    return fig.to_json()


def make_pca_plot(
    expression_matrix: pd.DataFrame,
    metadata_df: pd.DataFrame,
    color_col: str,
    title: str,
    symbol_col: Optional[str] = None,
    color_map: Optional[dict] = None,
) -> str:
    """
    Run PCA on expression_matrix (genes × samples) and return a Plotly scatter JSON.

    expression_matrix : genes × samples DataFrame
    metadata_df       : samples × metadata DataFrame (index = sample names)
    """
    from sklearn.decomposition import PCA
    import plotly.express as px

    # transpose so rows = samples
    X = expression_matrix.T

    # align metadata to sample order
    meta = metadata_df.loc[X.index].copy()

    n_components = min(2, X.shape[0], X.shape[1])
    if n_components < 2:
        logger.warning("Not enough samples/genes for PCA; skipping.")
        import plotly.graph_objects as go
        return go.Figure().to_json()

    pca = PCA(n_components=n_components)
    coords = pca.fit_transform(X.values)
    var_exp = pca.explained_variance_ratio_ * 100

    meta["PC1"] = coords[:, 0]
    meta["PC2"] = coords[:, 1] if n_components > 1 else 0.0
    meta["sample"] = X.index

    kwargs: dict = {}
    if color_map:
        kwargs["color_discrete_map"] = color_map
    if symbol_col and symbol_col in meta.columns:
        kwargs["symbol"] = symbol_col

    fig = px.scatter(
        meta,
        x="PC1",
        y="PC2",
        color=color_col,
        hover_name="sample",
        title=title,
        labels={
            "PC1": f"PC1: {var_exp[0]:.1f}%",
            "PC2": f"PC2: {var_exp[1]:.1f}%" if n_components > 1 else "PC2: 0%",
        },
        **kwargs,
    )
    fig.update_traces(marker=dict(size=12))
    return fig.to_json()


# ---------------------------------------------------------------------------
# DE analysis (pairwise)
# ---------------------------------------------------------------------------

def run_de_pairwise(
    count_matrix: pd.DataFrame,
    metadata: pd.DataFrame,
    group_col: str,
    ref_level: str,
    test_level: str,
    fdr_cutoff: float = 0.05,
    logfc_cutoff: float = 1.0,
) -> pd.DataFrame:
    """
    Run pairwise DE using pydeseq2.

    count_matrix : samples × genes (raw integer counts)
    metadata     : samples × metadata (must contain group_col)
    ref_level    : reference group label
    test_level   : test group label

    Returns a results DataFrame with columns including
    baseMean, log2FoldChange, lfcSE, stat, pvalue, padj, significant.
    """
    try:
        from pydeseq2.dds import DeseqDataSet
        from pydeseq2.ds import DeseqStats

        mask = metadata[group_col].isin([ref_level, test_level])
        sub_meta = metadata[mask].copy()
        sub_counts = count_matrix.loc[sub_meta.index].copy()

        # Integer counts, drop all-zero genes
        sub_counts = sub_counts.round().astype(int)
        gene_sums = sub_counts.sum(axis=0)
        sub_counts = sub_counts[gene_sums[gene_sums > 0].index]

        # pydeseq2 needs the reference level to be the first alphabetically
        # or explicitly set via reference_level
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dds = DeseqDataSet(
                counts=sub_counts,
                metadata=sub_meta,
                design_factors=group_col,
                ref_level=[group_col, ref_level],
                quiet=True,
            )
            dds.deseq2()

            stat_res = DeseqStats(
                dds,
                contrast=[group_col, test_level, ref_level],
            )
            stat_res.summary()

        results = stat_res.results_df.copy()
        results["significant"] = (
            (results["padj"].fillna(1) < fdr_cutoff)
            & (results["log2FoldChange"].abs() > logfc_cutoff)
        )
        return results

    except Exception as exc:
        logger.warning("DE analysis failed (%s); returning empty results.", exc)
        return pd.DataFrame(
            columns=["baseMean", "log2FoldChange", "lfcSE", "stat", "pvalue", "padj", "significant"]
        )


# ---------------------------------------------------------------------------
# Enrichment bar plot
# ---------------------------------------------------------------------------

def make_enrichment_barplot(
    enrich_df: pd.DataFrame,
    title: str,
    top_n: int = 50,
    pval_col: str = "Adjusted P-value",
) -> str:
    """Return a Plotly horizontal bar chart of top enrichment terms as JSON."""
    import plotly.express as px

    if enrich_df.empty:
        import plotly.graph_objects as go
        fig = go.Figure()
        fig.update_layout(title=title + " (no results)")
        return fig.to_json()

    df = enrich_df.copy()

    # Normalise column names coming from gseapy
    col_map = {}
    for c in df.columns:
        cl = c.lower().replace("-", "").replace("_", "").replace(" ", "")
        if cl in ("adjustedpvalue", "adjpval", "fdr", "adjustedp"):
            col_map[c] = "Adjusted P-value"
        elif cl in ("term", "termname", "geneset", "pathway"):
            col_map[c] = "Term"
        elif cl in ("combinedscores", "combinedscore", "score"):
            col_map[c] = "Combined Score"
    df = df.rename(columns=col_map)

    # Ensure required columns exist
    if "Adjusted P-value" not in df.columns:
        # try P-value
        for c in df.columns:
            if "p-value" in c.lower() or "pval" in c.lower():
                df["Adjusted P-value"] = df[c]
                break
        else:
            df["Adjusted P-value"] = 0.05

    if "Term" not in df.columns:
        df["Term"] = df.iloc[:, 0]

    df["Adjusted P-value"] = pd.to_numeric(df["Adjusted P-value"], errors="coerce").fillna(1.0)
    df = df[df["Adjusted P-value"] < 1.0].sort_values("Adjusted P-value").head(top_n)

    if df.empty:
        import plotly.graph_objects as go
        fig = go.Figure()
        fig.update_layout(title=title + " (no significant terms)")
        return fig.to_json()

    df["-log10(FDR)"] = -np.log10(df["Adjusted P-value"].clip(lower=1e-300))

    fig = px.bar(
        df,
        x="-log10(FDR)",
        y="Term",
        orientation="h",
        title=title,
        color="-log10(FDR)",
        color_continuous_scale="Blues",
    )
    fig.update_layout(
        height=max(400, len(df) * 25 + 100),
        yaxis=dict(autorange="reversed"),
        margin=dict(l=300, r=50, t=60, b=60),
    )
    return fig.to_json()


# ---------------------------------------------------------------------------
# Volcano plot
# ---------------------------------------------------------------------------

def make_volcano_plot(
    de_results: pd.DataFrame,
    title: str,
    fdr_cutoff: float = 0.05,
    logfc_cutoff: float = 1.0,
) -> str:
    """Return a Plotly volcano plot JSON for DE results."""
    import plotly.graph_objects as go

    if de_results.empty:
        fig = go.Figure()
        fig.update_layout(title=title + " (no data)")
        return fig.to_json()

    df = de_results.copy().reset_index()
    df.columns = [str(c) for c in df.columns]

    # Identify the gene name column
    gene_col = "index" if "index" in df.columns else df.columns[0]
    df["gene"] = df[gene_col]

    df["log2FoldChange"] = pd.to_numeric(df.get("log2FoldChange", pd.Series()), errors="coerce")
    df["padj"] = pd.to_numeric(df.get("padj", pd.Series()), errors="coerce").fillna(1.0)
    df["-log10(padj)"] = -np.log10(df["padj"].clip(lower=1e-300))

    up = df[(df["padj"] < fdr_cutoff) & (df["log2FoldChange"] > logfc_cutoff)]
    down = df[(df["padj"] < fdr_cutoff) & (df["log2FoldChange"] < -logfc_cutoff)]
    ns = df[~df.index.isin(up.index) & ~df.index.isin(down.index)]

    fig = go.Figure()
    for subset, color, name in [
        (ns, "lightgrey", "Not significant"),
        (up, "red", "Up-regulated"),
        (down, "blue", "Down-regulated"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=subset["log2FoldChange"],
                y=subset["-log10(padj)"],
                mode="markers",
                marker=dict(color=color, size=5, opacity=0.6),
                name=name,
                text=subset["gene"],
                hovertemplate="%{text}<br>log2FC: %{x:.2f}<br>-log10(padj): %{y:.2f}<extra></extra>",
            )
        )

    fig.add_vline(x=logfc_cutoff, line_dash="dash", line_color="grey")
    fig.add_vline(x=-logfc_cutoff, line_dash="dash", line_color="grey")
    fig.add_hline(y=-np.log10(fdr_cutoff), line_dash="dash", line_color="grey")

    fig.update_layout(
        title=title,
        xaxis_title="log2 Fold Change",
        yaxis_title="-log10(adjusted p-value)",
        height=500,
    )
    return fig.to_json()


# ---------------------------------------------------------------------------
# Scatter plot (mean expression comparison)
# ---------------------------------------------------------------------------

def make_scatter_plot(
    x_vals: pd.Series,
    y_vals: pd.Series,
    gene_names: pd.Index,
    title: str,
    xlabel: str,
    ylabel: str,
    highlight: Optional[pd.Series] = None,
) -> str:
    """Scatter plot comparing mean expression values between two conditions."""
    import plotly.graph_objects as go

    colors = "lightgrey"
    if highlight is not None:
        colors = ["red" if h else "lightgrey" for h in highlight]

    fig = go.Figure(
        go.Scatter(
            x=x_vals,
            y=y_vals,
            mode="markers",
            marker=dict(color=colors, size=5, opacity=0.6),
            text=gene_names,
            hovertemplate="%{text}<br>" + xlabel + ": %{x:.2f}<br>" + ylabel + ": %{y:.2f}<extra></extra>",
        )
    )
    # Diagonal reference line
    lim = max(x_vals.max(), y_vals.max()) * 1.05
    fig.add_trace(
        go.Scatter(
            x=[0, lim], y=[0, lim],
            mode="lines",
            line=dict(color="black", dash="dash"),
            showlegend=False,
        )
    )
    fig.update_layout(title=title, xaxis_title=xlabel, yaxis_title=ylabel, height=500)
    return fig.to_json()
