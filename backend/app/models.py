from pydantic import BaseModel
from typing import List, Optional


class TissueConfig(BaseModel):
    name: str
    color: str


class AdlibParams(BaseModel):
    tissues: List[TissueConfig] = [
        TissueConfig(name="Duo", color="pink"),
        TissueConfig(name="Jej", color="darkgrey"),
        TissueConfig(name="Ile", color="#007FFF"),
    ]
    replicates: List[str] = ["AL1", "AL2", "AL3"]
    fdr_cutoff: float = 0.05
    logfc_cutoff: float = 1.0
    enrich_pval: float = 0.05
    enrich_qval: float = 0.05
    top_n_terms: int = 50
    heatmap_top_genes: int = 1000
    genes_of_interest: List[str] = [
        "Cpt1a", "Cd36", "Slc2a2", "Slc2a5", "G6pc1", "Pck1",
        "Srebf1", "Hmgcs1", "Srebf2", "Slc15a1", "Slc6a19",
        "Fabp2", "Slc27a2", "Hmgcs2", "Prdm16", "Slc5a1", "Insr",
    ]
    organism: str = "mouse"


class STRFParams(BaseModel):
    tissues: List[TissueConfig] = [
        TissueConfig(name="Duodenum", color="pink"),
        TissueConfig(name="Jejunum", color="darkgrey"),
        TissueConfig(name="Ileum", color="#007FFF"),
    ]
    conditions: List[TissueConfig] = [
        TissueConfig(name="ST", color="cyan"),
        TissueConfig(name="RF", color="lightcoral"),
    ]
    n_replicates: int = 3
    fdr_cutoff: float = 0.05
    logfc_cutoff: float = 1.0
    enrich_pval: float = 0.05
    enrich_qval: float = 0.05
    top_n_terms: int = 50
    top_var_genes: int = 1000
    organism: str = "mouse"


class JobStatus(BaseModel):
    job_id: str
    status: str  # pending | running | completed | failed
    progress: str = ""
    error: Optional[str] = None


class PlotResult(BaseModel):
    name: str
    figure: str  # plotly JSON


class FileResult(BaseModel):
    name: str
    url: str


class JobResults(BaseModel):
    plots: List[PlotResult] = []
    files: List[FileResult] = []
