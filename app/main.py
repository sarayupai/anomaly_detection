# app/main.py
import os
from fastapi import FastAPI
from pydantic import BaseModel
from typing import  Optional, List, Union
from app.model import SignalModel
import uvicorn
from fastapi.middleware.cors import CORSMiddleware

ANOMALY_THRESHOLD = float(os.environ.get("ANOMALY_THRESHOLD", "0.6"))

app = FastAPI(title="Signal AI", version="0.1")
model = SignalModel()


origins = [
    "http://localhost:3000",  # React dev server origin
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Metadata(BaseModel):
    user_id: str
    user_state: str  
    heart_rate_value: int

class SignalIn(BaseModel):
    signal_id: str
    payload: str
    metadata: Metadata

class BatchSignals(BaseModel):
    batch: List[SignalIn]

@app.post("/scoreBatch")
async def score_batch(signals: BatchSignals):
    payload_texts = [signal.payload for signal in signals.batch]
    metadatas = [signal.metadata.model_dump() for signal in signals.batch]
    res = model.score(payload_texts, metadatas)
    results = []
    for signal, score in zip(signals.batch, res):
        results.append({
            "signal_id": signal.signal_id,
            "anomaly_score": score["anomaly_score"],
            "is_anomaly": score["anomaly_score"] >= ANOMALY_THRESHOLD,
        })
    return results

@app.post("/score")
def score(signal: SignalIn):
    res = model.score(signal.payload, signal.metadata.model_dump())
    out = {
        "signal_id": signal.signal_id,
        "anomaly_score": res.get("anomaly_score", 0.0),
        "is_anomaly": res.get("anomaly_score", 0.0) >= ANOMALY_THRESHOLD,
    }
    return out

class RelatedReq(BaseModel):
    payload: str
    k: Optional[int] = 5

@app.post("/related")
def related(req: RelatedReq):
    items = model.query_related(req.payload, k=req.k)
    return {"related": items}

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), reload=True)
