# Signal-AI Prototype

## What’s included
- FastAPI service (`app/main.py`) exposing `/score`, `/related`, `/scoreBatch`.
- Simple model wrapper (`app/model.py`) using sentence-transformers + FAISS for similarity + Logistic Regression for anomaly scoring.
- `train.py` to build a synthetic dataset and create initial artifacts.
- `Dockerfile.backend`, `Dockerfile.frontend`, `docker-compose.yml` for local containerized testing.
- `requirements.txt` for required python modules

## Quick local run
1. Create virtualenv and install:
   ```
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Build initial artifacts (this creates a synthetic dataset and trains the model. It outputs a visualization for threshold tuning):
   ```
   python train.py
   ```

3. Run the API:
   ```
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. Run the frontend
   ```
   cd signal-ai-ui
   npm start
   ```

## Docker
1. Build docker images (note this assumes artifacts are built)
   ```
   docker-compose up --build
   ```

## Notes
- Tune `ANOMALY_THRESHOLD` via environment variable.
