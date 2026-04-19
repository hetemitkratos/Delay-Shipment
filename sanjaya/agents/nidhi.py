import joblib
import json
import shap
import pandas as pd
import os

MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "model",
    "sanjaya_model.pkl"
)

FEATURES_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "model",
    "features.json"
)

_model = None
_explainer = None
_features = None


def load_model():
    global _model, _explainer, _features

    if _model is None:
        _model = joblib.load(MODEL_PATH)

        with open(FEATURES_PATH, "r") as f:
            _features = json.load(f)

        _explainer = shap.TreeExplainer(_model)

    return _model, _explainer, _features


def get_delay_probability(features: dict):
    model, explainer, feature_names = load_model()

    row = pd.DataFrame(
        [[features.get(f, 0) for f in feature_names]],
        columns=feature_names
    )

    for col in ["Shipping Mode", "Order Region", "Type"]:
        if col in row.columns:
            row[col] = row[col].astype("category")

    # raw probability
    p_delay = float(model.predict_proba(row)[0][1])

    # threshold optimized probability flag
    risk_flag = 1 if p_delay > 0.4 else 0

    # SHAP explainability
    shap_vals = explainer.shap_values(row)[0].tolist()

    shap_pairs = sorted(
        zip(feature_names, shap_vals),
        key=lambda x: abs(x[1]),
        reverse=True
    )

    FEATURE_EXPLAIN = {
        "Days for shipment (scheduled)": "Planned shipment SLA in days",
        "Benefit per order": "Expected order profit",
        "Sales per customer": "Shipment monetary value",
        "Category Id": "Product category type",
        "Product Price": "Product price / shipment value",
        "Shipping Mode": "Shipping service type",
        "Order Region": "Destination / route region",
        "Type": "Order type"
    }

    evidence_points = []

    for feat, shap_val in shap_pairs[:4]:
        feat_val = features.get(feat, 0)

        evidence_points.append({
            "feature": feat,
            "value": feat_val,
            "shap_contribution": round(shap_val, 4),
            "direction": (
                "INCREASES delay risk"
                if shap_val > 0
                else "DECREASES delay risk"
            ),
            "impact": (
                "HIGH" if abs(shap_val) > 0.3
                else "MEDIUM" if abs(shap_val) > 0.1
                else "LOW"
            ),
            "explanation": FEATURE_EXPLAIN.get(feat, feat)
        })

    nidhi_meta = {
        "risk_flag": risk_flag,
        "threshold_used": 0.4,
        "evidence_points": evidence_points,
        "model_type": "XGBoost",
        "training_records": 180519,
        "accuracy": "70%",
        "auc_roc": "0.74"
    }
    return p_delay, shap_vals, nidhi_meta