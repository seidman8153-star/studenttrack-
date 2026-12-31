"""Machine learning core. Independent of Flask and Django."""
import os
 
import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
 
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
 
_model = None   # loaded once, then reused for every request
 
 
def make_data(n=600, seed=42):
    """Create example data (replace with a real CSV in a real project)."""
    rng = np.random.default_rng(seed)
    hours = rng.uniform(0, 30, n)          # study hours per week
    attendance = rng.uniform(40, 100, n)   # attendance percent
    previous = rng.uniform(20, 100, n)     # previous score
 
    # Hidden pattern + random noise: more study, attendance and past
    # performance make passing more likely.
    signal = 0.08 * hours + 0.04 * attendance + 0.03 * previous
    signal = signal + rng.normal(0, 0.4, n)
    passed = (signal > 5.8).astype(int)    # 1 = pass, 0 = fail
 
    X = np.column_stack([hours, attendance, previous])
    return X, passed
 
 
def train_and_save(path=MODEL_PATH):
    """Train the model, save it and return the test accuracy."""
    global _model
    X, y = make_data()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42)
 
    # Scale the numbers, then fit logistic regression
    model = make_pipeline(StandardScaler(), LogisticRegression())
    model.fit(X_train, y_train)
 
    # Check quality on data the model has never seen
    accuracy = accuracy_score(y_test, model.predict(X_test))
    joblib.dump(model, path)
    if path == MODEL_PATH:
        _model = model
    return accuracy
 
 
def load_model(path=MODEL_PATH):
    """Return the model, loading the file only the first time."""
    global _model
    if _model is None and os.path.exists(path):
        _model = joblib.load(path)
    return _model
 
 
def pass_chance(hours, attendance, previous):
    """Chance of passing in percent, or None if there is no model."""
    model = load_model()
    if model is None:
        return None
    chance = model.predict_proba([[hours, attendance, previous]])[0][1]
    return round(float(chance) * 100, 1)
 
 
def risk_level(chance):
    if chance >= 70:
        return "Low risk"
    if chance >= 40:
        return "Medium risk"
    return "High risk"
