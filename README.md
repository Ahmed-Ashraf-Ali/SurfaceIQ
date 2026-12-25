# SurfaceIQ — Visual Quality Inspection & SOP Assistant

**SurfaceIQ** is an end-to-end, AI-powered visual quality inspection system for painted sheet metal. An inspector uploads a sheet-metal image, a PyTorch object detector locates surface defects (`Scratch` and `Dent`) with bounding boxes and confidence scores, assigns a `PASS` / `DEFECT FOUND` verdict, persists the result and image in PostgreSQL, and—on demand—generates a grounded bilingual (**English / Arabic**) Standard Operating Procedure (SOP) explanation via Retrieval-Augmented Generation (RAG).

---

## Key Features

- **Offline-First Defect Detection:** Runs locally on GPU/CPU with **Faster R-CNN (MobileNetV3 Large FPN)**—upload, inference, bounding-box rendering, verdict decision, and PostgreSQL persistence work without an LLM key or internet connection.
- **Interactive Defect Viewer:** Responsive SVG bounding-box overlay scaled to original image coordinates, class color-coding (`Scratch` / `Dent`), hover highlighting, and box visibility toggle.
- **Inspection History & Details:** Persisted inspection archive with verdict filtering (`All` / `PASS` / `DEFECT FOUND`), thumbnails, metadata (`model_version`, resolution, timestamp), and full detail view.
- **Role-Based Access Control (RBAC):**
  - **Inspector:** Runs inspections and views/explains only their own inspection records.
  - **Supervisor:** Runs inspections and views/explains records across all inspectors.
- **On-Demand Bilingual SOP Assistant (RAG):**
  - Section-level markdown ingestion (`sops/en/`, `sops/ar/`) with cached OpenAI `text-embedding-3-small` vectors, NumPy cosine similarity, dual-query merging, and automatic lexical fallback if offline.
  - Generates grounded explanations citing exact SOP IDs (`SOP-01`–`SOP-04`) using **text-only** findings (images never leave the local machine).
- **Full Bilingual UI & Adaptive Theme:** English (`LTR`) and Arabic (`RTL`) via `react-i18next`, plus Light / Dark / System theme persistence.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Machine Learning & CV** | Python 3.11+, PyTorch, Torchvision (`FasterRCNN_MobileNet_V3_Large_FPN`), Pillow, Torchmetrics, PyCOCOTools, NumPy |
| **Backend API** | FastAPI, Uvicorn, Pydantic v2, Python-Multipart, Python-Dotenv |
| **Database & Auth** | PostgreSQL, SQLAlchemy 2, Alembic, `psycopg[binary]`, PBKDF2-SHA256 + HMAC-SHA256 Bearer Tokens |
| **RAG & LLM** | OpenAI API (`text-embedding-3-small` + configurable chat/reasoning model), NumPy Cosine Retrieval + Lexical Fallback, MRR / nDCG Evaluation |
| **Frontend** | React 19, Vite 8, Tailwind CSS v4, React Router 7, `i18next` / `react-i18next`, Lucide Icons |
| **Testing** | Python `unittest` (58 automated tests), Vite production build check |

---

## Project Structure

```text
sheet-metal-inspection/
├── artifacts/
│   ├── detector/               # Production detector checkpoint (Git LFS)
│   └── training/               # Training checkpoints & metrics
├── backend/
│   ├── app/
│   │   ├── db/                 # SQLAlchemy models, repository, session, seed
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Auth, validation, storage, verdict, RAG & explainer
│   │   ├── config.py           # Centralized environment config
│   │   └── main.py             # FastAPI app & routes
│   ├── migrations/             # Alembic database migrations
│   └── requirements.txt        # Backend + ML dependencies
├── frontend/
│   ├── src/
│   │   ├── api/                # Auth & inspection API clients
│   │   ├── components/         # Dropzone, SVG Canvas, Summary, SOP Assistant, Layout
│   │   ├── contexts/           # AuthContext & ThemeContext
│   │   ├── i18n/               # English (en.json) & Arabic (ar.json) locales
│   │   ├── pages/              # Login, Inspection, History, Details, Settings
│   │   └── routes/             # ProtectedRoute & AppRoutes
│   ├── .env.example
│   └── package.json
├── ml/                         # Dataset prep, training, evaluation, threshold tuning, inference
├── sops/                       # Sample bilingual SOPs (en/, ar/)
├── tests/                      # 58 backend, auth, storage, verdict & RAG unit tests
├── .env.example
├── .gitattributes              # Git LFS rules for .pth weights
└── requirements.txt            # Core ML Python dependencies
```

---

## Model Performance Summary (`best_improved_v1`)

Trained and evaluated on a 409-image painted sheet-metal dataset (75 sheet groups; group-disjoint splits: `train=259`, `val=69`, `test=81`):

- **Validation (`val.json`, 69 images):** `mAP@50:95 = 0.3736`, `mAP@50 = 0.6311`, `Scratch AP = 0.5429`, `Dent AP = 0.2044`.
- **Test (`test.json`, 81 images):** `mAP@50:95 = 0.2489` (up from `0.2308`), `mAP@50 = 0.5479` (up from `0.5111`), inference latency `0.221s/image` on RTX 4050 CUDA.
- **Active thresholds (`ml/inference.py`):** `scratch >= 0.86`, `dent >= 0.28` (recall-oriented; note that Dent detection remains constrained by only 134 labeled dent boxes in the dataset).

---

## Installation & Setup

### Prerequisites
- Python 3.11+
- Node.js 20+ & npm
- PostgreSQL 15+
- Git LFS (`git lfs install` before cloning/pulling model checkpoints)

### 1. Clone & Pull Model Weights
```powershell
git lfs install
git clone <your-repo-url>
cd sheet-metal-inspection
git lfs pull
```

### 2. Python Environment & Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Optional (recommended for NVIDIA CUDA GPUs — install matching CUDA PyTorch wheel first):
# pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124

pip install -r backend/requirements.txt
```

### 3. Environment Variables
Create `.env` from `.env.example` and configure your PostgreSQL password, auth secret, and optional OpenAI API key:
```powershell
Copy-Item .env.example .env
```
Required variables in `.env`:
- `INSPECTION_DB_PASSWORD`: PostgreSQL password for `INSPECTION_DB_USER`
- `AUTH_SECRET_KEY`: Long random secret for signing Bearer tokens
- `OPENAI_API_KEY` *(optional)*: Only needed when clicking **Generate Explanation**
- `OPENAI_MODEL` *(optional)*: Defaults to `gpt-6-luna` (set to any enabled OpenAI model on your account)

### 4. Database Migrations & Demo Accounts
Ensure your PostgreSQL database (`sheet_metal_inspection`) exists, then run:
```powershell
alembic upgrade head
python -m backend.app.db.seed
```
Seeded demo accounts:
- `inspector1` / `inspector123` (`inspector` — own inspections only)
- `inspector2` / `inspector123` (`inspector` — own inspections only)
- `supervisor1` / `supervisor123` (`supervisor` — all inspections)

### 5. Pre-Index Sample SOPs (Optional)
```powershell
python -m backend.app.services.sop_ingest
```

### 6. Run Backend & Frontend
Terminal 1 (FastAPI):
```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 (Vite React):
```powershell
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173`.

---

## API Overview

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Server health, detector load state, `model_version` |
| `POST` | `/auth/login` | Public | Authenticate and receive Bearer token |
| `GET` | `/auth/me` | Bearer | Current user profile & role |
| `POST` | `/inspect` | Bearer | Validate image (`.bmp`/`.jpg`/`.jpeg`/`.png`, `<= 10 MB`), run detector, save to DB & disk |
| `GET` | `/inspections` | Bearer | List inspections (`inspector`: own; `supervisor`: all) |
| `GET` | `/inspections/{id}` | Bearer | Inspection details & detections (role-enforced) |
| `GET` | `/inspections/{id}/image` | Bearer | Serve stored inspection image (role-enforced) |
| `POST` | `/inspections/{id}/explain` | Bearer | On-demand SOP RAG explanation (`en` / `ar`) |

---

## Running Tests & Production Build

```powershell
# Backend, auth, storage, verdict & RAG unit tests
python -m unittest discover -s tests -v

# Frontend production bundle check
npm --prefix frontend run build
```

---

## Security & Privacy Notes
- `.env`, `storage/`, `data/raw/`, `data/prepared/`, and `sops/.cache/` are excluded from Git via `.gitignore`.
- Inspection images remain strictly on the local machine; only text defect summaries and retrieved SOP passages are sent to the OpenAI API when **Generate Explanation** is clicked.
- Documents under `sops/en/` and `sops/ar/` are sample SOPs with example numeric limits—replace them with your production SOPs and re-run `sop_ingest` before factory deployment.
