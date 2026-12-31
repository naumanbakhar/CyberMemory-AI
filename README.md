# CyberMemory AI
## Adaptive security incident classification with incident memory and analyst feedback

A local, research-oriented course project by Muhammad Nauman. A Django REST Framework API, React dashboard and reproducible scikit-learn pipeline analyze normalized security telemetry. Analyst decisions form a memory that supports text-similarity retrieval and optional supervised retraining.

### Screenshots

![Desktop dashboard](docs/dashboard-desktop.png)

![Model laboratory](docs/model-evaluation.png)

[Mobile dashboard screenshot](docs/dashboard-mobile.png)

### Documentation

- [Editable technical documentation and installation guide](docs/CyberMemory_AI_Technical_Documentation.docx)
- [Dataset methodology and research limitations](docs/DATASET_AND_RESEARCH.md)
- [API reference](docs/API.md)
- [Verification results](docs/TEST_RESULTS.md)
- [Benchmark metrics](docs/benchmark_metrics.json)

### Quick start (Windows, Linux, macOS)

Requirements: Python 3.11 or 3.12, Node.js 20.19+ or 22+, npm, a terminal. No paid API, cloud service or GPU needed. Clone this repository, then open the CyberMemory-AI folder.

```bash
git clone https://github.com/naumanbakhar/CyberMemory-AI.git
cd CyberMemory-AI
```

**Terminal 1 — Django**

```bash
cd backend
python -m venv .venv
```

Activate the environment:
- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Linux/macOS: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py train_models YOUR_USERNAME
python manage.py runserver 127.0.0.1:8000
```

Choose your own strong password at the prompt. There is no shipped user account, database or password. Training can also occur automatically on first import or when opening Model Laboratory.

**Terminal 2 — React**

From the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open **http://127.0.0.1:5173** and sign in with the username/password you created. Vite proxies the API to Django at port 8000. Django admin is at http://127.0.0.1:8000/admin/.

Optional production frontend build (local preview, not public deployment):
```bash
npm run build
npm run preview
```
Keep Django running and open the preview address reported by Vite (usually 4173). The preview proxy is configured, and the default CSRF trusted origins include 4173.

### First demonstration

1. On **Overview**, select **Load demo** (160 unlabelled synthetic event windows).
2. Select an anomaly to examine features, isolation score, classifier probability, deviation explanations and batch-cluster ID.
3. Confirm or dismiss an incident using analyst notes. The decision is retained privately in the SQLite database.
4. Review another event to see similar reviewed cases and the similarity-weighted advisory suggestion.
5. Open **Incident memory**; use the confirmed/dismissed filters.
6. Open **Model laboratory**, inspect precision, recall, F1, PR-AUC, ROC-AUC and confusion matrices for the individual and hybrid models. Retrain with or without reviewed feedback.
7. Use **Import logs** to upload additional normalized CSV windows. Use **Export CSV** in Incidents for the results.

### Included data

| File | Rows | Purpose |
|---|---:|---|
| backend/data/train.csv | 3,200 | Labelled model training |
| backend/data/test.csv | 800 | Independent seeded holdout |
| backend/data/demo.csv | 160 | Unlabelled UI demonstration |

These are **synthetic datasets generated for this project**, not real incidents, and contain no personal or production log data. Training and testing use different random seeds. Variations and benign bursts create overlap. The exact generator is `backend/core/dataset.py` (run `python core/dataset.py` from backend). Labels represent abnormal windows, not confirmed attacks. See docs/DATASET_AND_RESEARCH.md. The bundled results are reproducible, not evidence of deployment-ready detection accuracy. No real-world performance claims are made.

### ML methods implemented

- Isolation Forest trained only on normal-labelled training rows, with a robust numeric scaler.
- Random Forest binary classifier trained on normal and abnormal labelled windows.
- Hybrid OR decision: flag a window if either model flags it; this trades precision against recall.
- DBSCAN group labels within each uploaded batch (noise = -1). Cluster numbers are not global incident IDs.
- TF-IDF word/bigram vectors and cosine similarity search over up to 500 reviewed cases, excluding the current case.
- Memory suggestion uses similarity-weighted verified labels, for analyst review only. It does not overwrite predictions.
- Three largest robust deviations from training-normal medians provide descriptive explanations, and global Random Forest feature importances are shown. These are **not** causal explanations or SHAP values.
- Explicit retraining can add up to 2,500 reviewed windows belonging to the signed-in analyst. A fresh model is written atomically. The holdout is never included in training. Existing stored predictions are unchanged; future imports use the new model.

### Tests

From backend, with dependencies installed:
```bash
python manage.py test --verbosity 2
python manage.py check
```
From frontend:
```bash
npm ci
npm run build
```

The automated Django workflow test covers CSRF, login, account isolation, demo ingestion, predictions, analyst feedback, incident retrieval, feedback training, invalid/valid CSV uploads and export. The React production build is reproducible with npm run build. See docs/TEST_RESULTS.md for actual verification details.

### Deployment and data boundaries

This is a semester research application, not a production SIEM. Input must already be aggregated into the documented CSV schema (not raw syslog, EVTX, live events, or packet captures). No attack execution, scanning, external service or live collector is included. Use only authorized, de-identified telemetry. Review all model outputs; anomalies are not proof of compromise. The default development server binds to loopback only. Do not expose it publicly. Before production, configure TLS, a strong secret, allowed hosts, production web server, centralized rate limiting, database/backup strategy, auditing and role-based authorization beyond per-account isolation. Model artifacts are generated locally, never loaded from an uploaded untrusted pickle. Analysts see only their own incident records, while Django administrators are privileged.

### Repository layout

- backend/config: Django configuration and endpoint routing
- backend/core: models, API, ML pipeline, dataset generation, migration and tests
- backend/data: reproducible CSV datasets
- frontend/src: responsive React dashboard
- frontend/dist: generated locally by npm run build (not tracked)
- docs: methodology, baseline evaluation metrics, verification notes

No API keys, credentials or real security logs are included.
