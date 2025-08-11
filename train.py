import uuid
import random
import numpy as np
import matplotlib.pyplot as plt
from app.model import SignalModel

# Synthetic data and build_and_test updated to label signals for supervised learning
def make_synthetic_data(num=300, anomaly_ratio=0.1):
    signals = []
    for i in range(num):
        user_id = f"user_{i % 10}"
        user_state = random.choice(["resting", "active"])
        is_anomaly = (random.random() < anomaly_ratio)

        if not is_anomaly:
            if user_state == "resting":
                hr_value = np.random.randint(50, 70)
            else:
                hr_value = np.random.randint(70, 100)
            text = f"heart rate reading {hr_value} bpm"
        else:
            if user_state == "resting":
                hr_value = np.random.randint(110, 140)
                text = f"heart rate spike {hr_value} bpm!!!"
            else:
                hr_value = np.random.randint(20, 40)
                text = f"heart rate low alert {hr_value} bpm!!!"

        meta = {
            "user_id": user_id,
            "user_state": user_state,
            "heart_rate_value": hr_value,
        }
        signals.append((str(uuid.uuid4()), text, meta, int(is_anomaly)))
    return signals


def build_and_test(test_ratio=0.2):
    sm = SignalModel()
    data = make_synthetic_data(num=300, anomaly_ratio=0.1)

    # Split data
    split_idx = int(len(data) * (1 - test_ratio))
    train_data = data[:split_idx]
    test_data = data[split_idx:]

    # Train supervised logistic regression once on all training data
    sm.train_supervised(train_data)

    # Test scoring
    y_true = []
    y_scores = []
    anomaly_scores = []
    normal_scores = []

    for sid, text, meta, is_anomaly in test_data:
        res = sm.score(text, meta)
        anomaly_score = res["anomaly_score"]
        y_true.append(is_anomaly)
        y_scores.append(anomaly_score)
        if is_anomaly:
            anomaly_scores.append(anomaly_score)
        else:
            normal_scores.append(anomaly_score)

    # Save the anomaly score stats to a file
    with open("anomaly_score_stats.txt", "w") as f:
        f.write(f"Anomaly score min: {min(y_scores):.4f}, max: {max(y_scores):.4f}, mean: {np.mean(y_scores):.4f}\n")

    # Plot histogram and save to file
    plt.hist(normal_scores, bins=20, alpha=0.6, label="Normal", color="green")
    plt.hist(anomaly_scores, bins=20, alpha=0.6, label="Anomaly", color="red")
    plt.title("Anomaly Score Distribution")
    plt.xlabel("Anomaly Score (probability)")
    plt.ylabel("Count")
    plt.legend()
    plt.savefig("anomaly_score_distribution.png")  # Save plot to PNG file
    plt.close()  # Close the plot to free memory


if __name__ == "__main__":
    build_and_test()
