import React, { useState } from "react";

const baseUrl = "http://localhost:8000";

export default function App() {
  const [signalId, setSignalId] = useState("");
  const [userId, setUserId] = useState("");
  const [payload, setPayload] = useState("");
  const [userState, setUserState] = useState("resting");
  const [heartRateValue, setHeartRateValue] = useState("");
  const [result, setResult] = useState("");
  const [loading, setLoading] = useState(false);
  const [batchInput, setBatchInput] = useState(`[{
    "signal_id": "sig_1",
    "payload": "heart rate reading 80 bpm",
    "metadata": {
      "user_id": "user_1",
      "user_state": "resting",
      "heart_rate_value": 80
    }
  }]`);

  const clearResult = () => setResult("");

  async function handleSubmit(endpoint) {
    if (!payload.trim()) {
      alert("Payload is required");
      return;
    }
    if (!userState.trim()) {
      alert("User state is required");
      return;
    }
    if (!userId.trim()) {
      alert("User ID is required");
      return;
    }
    if (!signalId.trim()) {
      alert("Signal ID is required");
      return;
    }
    if (heartRateValue === "" || isNaN(heartRateValue)) {
      alert("Heart Rate Value is required and must be a number");
      return;
    }

    const data = {
      signal_id: signalId,
      payload,
      metadata: {
        user_id: userId,
        user_state: userState,
        heart_rate_value: Number(heartRateValue),
      },
    };

    setLoading(true);
    setResult("Loading...");    

    try {
      const res = await fetch(baseUrl + endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });

      if (!res.ok) {
        const errorText = await res.text();
        setResult(`Error ${res.status}: ${res.statusText}\n${errorText}`);
        setLoading(false);
        return;
      }

      const json = await res.json();
      setResult(json);
    } catch (err) {
      setResult("Fetch failed: " + err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleBatchSubmit(endpoint) {
    let data;
    try {
      data = JSON.parse(batchInput);
      if (!Array.isArray(data)) {
        alert("Batch input must be a JSON array");
        return;
      }
    } catch (e) {
      alert("Invalid JSON input");
      return;
    }
  
    setLoading(true);
    setResult("Loading...");
  
    try {
      const res = await fetch(baseUrl + endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ batch: data }), // wrap in an object if backend expects
      });
  
      if (!res.ok) {
        const errorText = await res.text();
        setResult(`Error ${res.status}: ${res.statusText}\n${errorText}`);
        setLoading(false);
        return;
      }
  
      const json = await res.json();
      setResult(json);
    } catch (err) {
      setResult("Fetch failed: " + err.message);
    } finally {
      setLoading(false);
    }
  }
  

  return (
    <div style={containerStyle}>
      <h1 style={headerStyle}>Signal AI Dashboard</h1>

      <div style={{ display: "grid", gap: "1rem" }}>
        <label style={labelStyle}>
          Signal ID (required):
          <input
            type="text"
            value={signalId}
            onChange={(e) => setSignalId(e.target.value)}
            placeholder="sig_123"
            style={inputStyle}
            required
          />
        </label>

        <label style={labelStyle}>
          User ID (required):
          <input
            type="text"
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            placeholder="user_42"
            style={inputStyle}
            required
          />
        </label>

        <label style={labelStyle}>
          User State (required):
          <select
            value={userState}
            onChange={(e) => setUserState(e.target.value)}
            style={inputStyle}
            required
          >
            <option value="resting">resting</option>
            <option value="active">active</option>
          </select>
        </label>

        <label style={labelStyle}>
          Heart Rate Value (required):
          <input
            type="number"
            value={heartRateValue}
            onChange={(e) => setHeartRateValue(e.target.value)}
            placeholder="e.g., 75"
            style={inputStyle}
            required
          />
        </label>

        <label style={labelStyle}>
          Payload (required):
          <textarea
            value={payload}
            onChange={(e) => setPayload(e.target.value)}
            placeholder="Enter signal text"
            rows={4}
            style={{ ...inputStyle, resize: "vertical" }}
            required
          />
        </label>
      </div>

      <label style={labelStyle}>
        Batch Input (JSON array of signals):
        <textarea
          value={batchInput}
          onChange={(e) => setBatchInput(e.target.value)}
          rows={8}
          style={{ ...inputStyle, fontFamily: "monospace", resize: "vertical" }}
        />
      </label>

      <div style={buttonContainerStyle}>
        <button
          onClick={() => handleSubmit("/score")}
          disabled={loading}
          style={buttonStyle}
        >
          Score Signal
        </button>
        <button
          onClick={() => handleSubmit("/related")}
          disabled={loading}
          style={buttonStyle}
        >
          Find Related
        </button>
        <button onClick={clearResult} disabled={loading} style={buttonStyle}>
          Clear Result
        </button>
        <button
          onClick={() => handleBatchSubmit("/scoreBatch")}
          disabled={loading}
          style={buttonStyle}
        >   
          Score Batch
        </button>
      </div>

      <PrettyJSON data={result} />
    </div>
  );
}

const containerStyle = {
  maxWidth: 650,
  margin: "2rem auto",
  fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
  backgroundColor: "#f9fafb",
  borderRadius: 8,
  boxShadow: "0 4px 12px rgba(0,0,0,0.1)",
  padding: "2rem",
};

const headerStyle = {
  textAlign: "center",
  color: "#334155",
  marginBottom: "1.5rem",
  fontWeight: "700",
};

const labelStyle = {
  fontWeight: "600",
  color: "#475569",
  display: "block",
};

const inputStyle = {
  width: "100%",
  padding: "0.5rem",
  marginTop: "0.25rem",
  borderRadius: 4,
  border: "1px solid #cbd5e1",
  fontSize: "1rem",
  fontFamily: "inherit",
  boxSizing: "border-box",
  transition: "border-color 0.2s ease-in-out",
};

const buttonContainerStyle = {
  display: "flex",
  gap: "1rem",
  marginTop: "1.5rem",
  flexWrap: "wrap",
  justifyContent: "center",
};

const buttonStyle = {
  flex: "1 1 140px",
  padding: "0.65rem 1rem",
  backgroundColor: "#3b82f6",
  color: "white",
  border: "none",
  borderRadius: 6,
  fontWeight: "600",
  cursor: "pointer",
  transition: "background-color 0.2s ease-in-out",
  boxShadow: "0 2px 6px rgba(59, 130, 246, 0.5)",
};

function PrettyJSON({ data }) {
  if (!data) return null;

  let obj;
  try {
    obj = typeof data === "string" ? JSON.parse(data) : data;
  } catch {
    return <pre style={outputStyle}>{data}</pre>;
  }

  const renderJSON = (obj) => {
    if (typeof obj !== "object" || obj === null) {
      const color =
        typeof obj === "string"
          ? "teal"
          : typeof obj === "number"
          ? "purple"
          : typeof obj === "boolean"
          ? "blue"
          : "gray";
      return <span style={{ color }}>{JSON.stringify(obj)}</span>;
    }

    if (Array.isArray(obj)) {
      return (
        <span>
          [<br />
          {obj.map((item, i) => (
            <div key={i} style={{ paddingLeft: 20, whiteSpace: "pre-wrap" }}>
              {renderJSON(item)}
              {i < obj.length - 1 ? "," : ""}
            </div>
          ))}
          <br />
          ]
        </span>
      );
    }

    const keys = Object.keys(obj);
    return (
      <span>
        &#123;<br />
        {keys.map((key, i) => (
          <div key={key} style={{ paddingLeft: 20, whiteSpace: "pre-wrap" }}>
            <span style={{ color: "brown" }}>"{key}"</span>: {renderJSON(obj[key])}
            {i < keys.length - 1 ? "," : ""}
          </div>
        ))}
        <br />
        &#125;
      </span>
    );
  };

  return <pre style={outputStyle}>{renderJSON(obj)}</pre>;
}

const outputStyle = {
  backgroundColor: "#f1f5f9",
  padding: "1rem",
  borderRadius: 6,
  marginTop: "1.5rem",
  maxHeight: "400px",
  overflowY: "auto",
  whiteSpace: "pre-wrap",
  wordBreak: "break-word",
  fontSize: "0.9rem",
  fontFamily: "'Courier New', Courier, monospace",
  border: "1px solid #cbd5e1",
};




