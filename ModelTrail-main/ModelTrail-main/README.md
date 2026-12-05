# ModelTrail

**Autonomous AI Engineering & MLOps Platform**

### Current Project Status (Phase 2 Completed)
- Initializing project foundation and architecture.
- Core folder structures established.
- Minimal backend (FastAPI) and frontend (Next.js) foundation created.
- **Phase 2 Implemented**: Dataset Upload, Pandas Profiling, Data Quality checks, and Basic Target Leakage Warnings.

### Technology Stack (Currently Implemented)
- **Backend**: Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- **Frontend**: Next.js, TypeScript, Tailwind CSS
- **Data Processing**: Pandas, NumPy
- **Database**: PostgreSQL (psycopg driver)
- **Testing**: pytest, httpx

### Development Environment
- CPU-first architecture optimized for local execution (Windows / 16 GB RAM).

### Local Setup & Testing Instructions
1. Clone the repository and set up a `.env` file based on `.env.example`.
2. Ensure you have PostgreSQL running.
3. Activate the virtual environment and install requirements (FastAPI, Pandas, SQLAlchemy, Alembic, etc.).
4. **Database Migrations**: Run the following to apply the Dataset tables:
   ```bash
   alembic upgrade head
   ```
5. **Testing**: Run the automated test suite to verify endpoints and processing:
   ```bash
   pytest backend/tests/test_datasets.py -v
   ```
6. **Start Application**:
   ```bash
   uvicorn backend.app.main:app --reload
   ```
7. **View MLflow Tracking UI**:
   You can view recorded experiments locally using the provided script:
   ```bash
   scripts\mlflow_ui.bat
   ```
   (This runs MLflow using `sqlite:///mlflow.db` as the backend store.)

### Dataset API Features (Phase 2)
The platform supports tabular data processing suitable for local memory constraints (50 MB upload limit).
- **Supported Formats**: CSV, Parquet.
- `POST /api/datasets`: Upload datasets securely to local storage.
- `GET /api/datasets/{id}/profile`: Returns real Pandas-generated profiling metrics (nulls, min/max, unique counts).
- `GET /api/datasets/{id}/quality`: Data quality summary (constant columns, duplicates, missing values).
- `POST /api/datasets/{id}/analyze`: Set a target column to detect class imbalance and basic leakage warnings (heuristic numeric correlations).

### Limitations
- Target-dependent leakage detection is purely heuristic for V1 (e.g. high correlations) and does not definitively prove leakage.
- Soft file size limit of 50 MB to prevent pandas OOM on a 16GB Windows machine.

### ⚠️ Security Note
API keys and secrets must **never** be committed to the repository. The `.env` file is excluded in `.gitignore`. The `.env.example` contains only placeholder values. All external AI API communication occurs strictly server-side.

### Architecture & Roadmap
Please refer to the [DEVELOPMENT_PLAN.md](./DEVELOPMENT_PLAN.md) for full architectural details and the planned roadmap.
