import shap
import pickle
import os
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'burnout_model.pkl')
ML_MODEL = None
EXPLAINER = None

if os.path.exists(MODEL_PATH):
    with open(MODEL_PATH, 'rb') as f:
        ML_MODEL = pickle.load(f)
        try:
            # TreeExplainer is ideal for Random Forest Model
            EXPLAINER = shap.TreeExplainer(ML_MODEL)
            print("SHAP TreeExplainer initialized successfully.")
        except Exception as e:
            print(f"SHAP Explainer initialization failed: {e}")

FEATURE_NAMES = [
    "LMS Drop Score",
    "Attendance Decline",
    "Assignment Delay",
    "Negative Sentiment",
    "Tab Switches",
    "Idle Time (s)",
    "Mouse Entropy",
    "CSI Score"
]

def explain_prediction(features_array):
    """
    Returns an explanation of WHY the model made its prediction
    by extracting the SHAP values for the predicted class.
    """
    if EXPLAINER is None or ML_MODEL is None:
        return {"error": "SHAP Explainer or ML Model not initialized"}
        
    try:
        predicted_class = ML_MODEL.predict(features_array)[0]
        
        # shap_values is a list of arrays for classification (one per class)
        shap_values = EXPLAINER.shap_values(features_array)
        
        # Get the SHAP values specific to the class that was actually predicted
        if isinstance(shap_values, list):
            class_shap_values = shap_values[predicted_class][0]
        else:
            class_shap_values = shap_values[:, :, predicted_class][0]
            
        explanation = []
        for i, name in enumerate(FEATURE_NAMES):
            impact_val = class_shap_values[i]
            explanation.append({
                "feature": name,
                "impact": float(impact_val),
                "actual_value": float(features_array[0][i])
            })
            
        # Sort factors by their absolute impact on pushing the score to this class
        explanation.sort(key=lambda x: abs(x["impact"]), reverse=True)
        
        # Map logic to human-readable strings
        top_factors = explanation[:3]
        reason_strings = []
        for f in top_factors:
            direction = "increased" if f["impact"] > 0 else "decreased"
            reason_strings.append(f"{f['feature']} ({f['actual_value']:.1f}) {direction} the risk probability.")
            
        return {
            "predicted_class": int(predicted_class),
            "top_factors_raw": top_factors,
            "human_readable_reasons": reason_strings
        }
    except Exception as e:
        return {"error": f"Error generating explanation: {str(e)}"}
