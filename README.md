# SurfaceIQ — Visual Quality Inspection + SOP Assistant

AI-powered visual quality inspection system for painted sheet metal, built with **FastAPI**, **PostgreSQL / SQLAlchemy / Alembic**, **PyTorch (Faster R-CNN MobileNetV3 Large FPN)**, **React + Vite + Tailwind CSS**, and an on-demand bilingual (**EN / AR**) **SOP RAG Assistant**.

## Prerequisites
- Windows 11 + PowerShell
- Python 3.11+ (`.venv-check`) with CUDA PyTorch for RTX 4050 GPU
- Node.js + npm
- PostgreSQL running locally

## Quick Start (Local Development)

1. **Configure `.env`** (copy from `.env.example` and fill in `INSPECTION_DB_PASSWORD`, `AUTH_SECRET_KEY`, and optionally `OPENAI_API_KEY` + `OPENAI_MODEL`):
   ```powershell
   Copy-Item .env.example .env
   ```

2. **Apply database migrations & seed local accounts**:
   ```powershell
   .\.venv-check\Scripts\alembic.exe upgrade head
   .\.venv-check\Scripts\python.exe -m backend.app.db.seed
   ```
   Default local demo accounts:
   - `inspector1` / `inspector123` (`inspector` — own inspections only)
   - `inspector2` / `inspector123` (`inspector` — own inspections only)
   - `supervisor1` / `supervisor123` (`supervisor` — all inspections)

3. **(Optional) Pre-index bilingual sample SOPs (`sops/en/`, `sops/ar/`)**:
   ```powershell
   .\.venv-check\Scripts\python.exe -m backend.app.services.sop_ingest
   ```

4. **Start Backend (Terminal 1)**:
   ```powershell
   .\.venv-check\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000
   ```

5. **Start Frontend (Terminal 2)**:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://127.0.0.1:5173`.

## Running Tests & Production Frontend Build
```powershell
.\.venv-check\Scripts\python.exe -m unittest discover -s tests -v
npm --prefix frontend run build
```

## Notes on Sample SOPs & Privacy
- Documents under `sops/en/` and `sops/ar/` are **sample SOPs** with **example numeric limits**. Replace them with real factory SOPs when ready and re-run `sop_ingest`.
- Images stay strictly local under `storage/inspections/`; only text findings and retrieved SOP passages are sent to OpenAI when the user clicks **Generate Explanation**.
- Detection (`POST /inspect`), bounding boxes, verdicts, and history continue working without an LLM key or internet connection.
