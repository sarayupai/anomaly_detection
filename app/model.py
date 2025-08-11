import os
import json
import numpy as np
import pickle
from sentence_transformers import SentenceTransformer
import faiss
from sklearn.linear_model import LogisticRegression

ARTIFACT_DIR = os.environ.get("ARTIFACT_DIR", "./artifacts")
os.makedirs(ARTIFACT_DIR, exist_ok=True)

MODEL_PATH = os.path.join(ARTIFACT_DIR, "logreg_model.pkl")
VECTORMAP_PATH = os.path.join(ARTIFACT_DIR, "id_map.json")
FAISS_INDEX_PATH = os.path.join(ARTIFACT_DIR, "faiss.index")
SIGNALS_DB_PATH = os.path.join(ARTIFACT_DIR, "signals.json")
EMBED_MODEL_NAME = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
HR_RANGE_PATH = os.path.join(ARTIFACT_DIR, "hr_range.json")

class SignalModel:
    def __init__(self):
        self.embedder = SentenceTransformer(EMBED_MODEL_NAME)
        self.id_map = []
        self.signals = {}
        self.index = None
        self.model = None  
        self.hr_min = 0
        self.hr_max = 0
        self._load_artifacts()

    # Load artifacts (signals, id_map, FAISS index, Logistic Regression model) if they exist (ie if opening model after training)
    def _load_artifacts(self):
        if os.path.exists(SIGNALS_DB_PATH):
            with open(SIGNALS_DB_PATH, "r") as f:
                self.signals = json.load(f)
        if os.path.exists(VECTORMAP_PATH):
            with open(VECTORMAP_PATH, "r") as f:
                self.id_map = json.load(f)
        if os.path.exists(FAISS_INDEX_PATH):    
            try:
                self.index = faiss.read_index(FAISS_INDEX_PATH)
            except Exception:
                self.index = None
        if os.path.exists(MODEL_PATH):
            with open(MODEL_PATH, "rb") as f:
                self.model = pickle.load(f)
        if os.path.exists(HR_RANGE_PATH):
            with open(HR_RANGE_PATH, "r") as f:
                hr_range = json.load(f)
                self.hr_min = hr_range.get("hr_min", 0)
                self.hr_max = hr_range.get("hr_max", 0)

    # Save artifacts after training
    def save_artifacts(self):
        faiss.write_index(self.index, FAISS_INDEX_PATH)
        with open(MODEL_PATH, "wb") as f:
                pickle.dump(self.model, f)
        with open(VECTORMAP_PATH, "w") as f:
            json.dump(self.id_map, f, indent=2)
        with open(SIGNALS_DB_PATH, "w") as f:
            json.dump(self.signals, f, indent=2)
        with open(HR_RANGE_PATH, "w") as f:
            json.dump({"hr_min": self.hr_min, "hr_max": self.hr_max}, f, indent=2)

    # Embed texts 
    def embed(self, texts):
        embs = self.embedder.encode(texts, show_progress_bar=True, convert_to_numpy=True)
        norms = np.linalg.norm(embs, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return embs / norms

    def init_faiss(self, dim):
        self.index = faiss.IndexFlatIP(dim)

    def _metadata_to_features(self, metadata):
        HR_MIN = self.hr_min 
        HR_MAX = self.hr_max 
        hr = metadata.get("heart_rate_value", 0) if metadata else 0
        print(hr, HR_MIN, HR_MAX)

        hr_scaled = (hr - HR_MIN) / (HR_MAX - HR_MIN)
        hr_scaled = max(0, min(1, hr_scaled))

        #user_id = metadata.get("user_id", "unknown") if metadata else "unknown"
        user_state = metadata.get("user_state", "unknown") if metadata else "unknown"
        states = ["resting", "active"]
        state = [1.0 if user_state == s else 0.0 for s in states]
        return np.array(state + [hr_scaled], dtype=float)

    def _build_feature_matrix_and_labels(self, data):
        # Compute HR_MIN and HR_MAX here only once, before feature extraction
        hr_values = [m.get("heart_rate_value", 0) for (_, _, m, _) in data if m]
        self.hr_min = min(hr_values)
        self.hr_max = max(hr_values)

        texts = [t for (id, t, md, label) in data]
        embs = self.embed(texts)
        self.init_faiss(embs.shape[1])
        self.index.add(embs.astype("float32"))
        meta_feats = np.array([self._metadata_to_features(m) for (_, _, m, _) in data])
        X = np.hstack([embs, meta_feats])
        y = np.array([int(label) for (_, _, _, label) in data])
        return X, y

    def train_supervised(self, train_data):
        # Populate signals and id_map
        for signal_id, payload, metadata, label in train_data:
            self.signals[signal_id] = {"payload": payload, "metadata": metadata, "label": label}
            self.id_map.append(signal_id)

        # Train logistic regression on labeled signals
        labeled_data = [
            (sid, d["payload"], d["metadata"], d.get("label", 0))
            for sid, d in self.signals.items()
            if "label" in d
        ]
        print(self.signals)
        X, y = self._build_feature_matrix_and_labels(labeled_data)
        self.model = LogisticRegression(max_iter=1000)
        self.model.fit(X, y)
        print(f"Trained Logistic Regression on {len(y)} samples.")
        self.save_artifacts()

    # backend for /score endpoint 
    def score(self, payload_texts, metadatas):
        # payload_texts and metadatas can be single item or list for streaming or batch inference  
        single_input = False
        if isinstance(payload_texts, str):
            payload_texts = [payload_texts]
            metadatas = [metadatas]
            single_input = True
        
        print(payload_texts, metadatas)
        embs = self.embed(payload_texts)
        meta_feats = np.array([self._metadata_to_features(m) for m in metadatas])
        X = np.hstack([embs, meta_feats])

        probs = self.model.predict_proba(X)[:, 1]  # Probability of positive class (anomaly)
        if single_input:
            return {"anomaly_score": float(probs[0])}
        else:
            return [{"anomaly_score": float(p)} for p in probs]
        

    # backend for /related endpoint 
    def query_related(self, payload_text, k=5):
        # Embed input text 
        emb = self.embed([payload_text])[0]
        # Search FAISS index for top k similar items 
        D, I = self.index.search(np.expand_dims(emb.astype(np.float32), axis=0), k=min(k, len(self.id_map)))
        out = []
        # Get data for each similar signal 
        for sim, idx in zip(D[0], I[0]):
            sid = self.id_map[int(idx)]
            signal_data = self.signals.get(sid, {}) 
            md = signal_data.get("metadata", {})
            payload = signal_data.get("payload", "")
            score = self.score(payload, md).get("anomaly_score", 0.0)
            out.append({"id": sid, "sim": float(sim), "metadata": md, "payload": payload, "score": float(score)})
        return out