# RNA-seq Analysis Platform

A web application for RNA-seq differential expression analysis, supporting two pipelines:

- **Adlib** — differential expression analysis using PyDESeq2 + GSEA
- **ST vs RF** — Stimulated vs Resting/Frozen sample comparison

Built with React + FastAPI, deployed on [Fly.io](https://rnaseq-webapp.fly.dev).

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Plotly.js |
| Backend | FastAPI, Uvicorn, PyDESeq2, GSEApy, pandas, scikit-learn |
| Deploy | Fly.io (Docker multi-stage build) |

## Local Development

### Backend
```bash
cd backend
.venv39/Scripts/activate   # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

App runs at `http://localhost:5173` (proxies `/api` to `:8000`).

## Deployment

```bash
fly deploy
```

Live at: **https://rnaseq-webapp.fly.dev**
