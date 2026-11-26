from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

BASE = Path(__file__).resolve().parent
data = pd.read_csv(BASE / "crop_recommendation.csv")
features = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
target = "label"
missing = [c for c in features + [target] if c not in data.columns]
if missing:
    raise ValueError("Missing dataset columns: " + ", ".join(missing))
data = data[features + [target]].dropna()
X, y = data[features], data[target].astype(str)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y)
model = RandomForestClassifier(n_estimators=200, random_state=42,
                               class_weight="balanced", n_jobs=-1)
model.fit(X_train, y_train)
pred = model.predict(X_test)
print(f"Accuracy: {accuracy_score(y_test, pred)*100:.2f}%")
print(classification_report(y_test, pred))
joblib.dump(model, BASE / "crop_model.pkl", compress=3)
print("Saved crop_model.pkl")
