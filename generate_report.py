import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import pickle

# Re-use the data generation logic to test the model
def generate_synthetic_data(num_samples=2000):
    data = []
    for _ in range(num_samples):
        lms_drop = np.random.randint(0, 100)
        attendance = np.random.randint(0, 50)
        delay = np.random.randint(0, 80)
        sentiment = np.random.randint(0, 60)
        
        tab_switches = np.random.randint(0, 30)
        idle_time = np.random.randint(0, 300)
        entropy = np.random.randint(0, 100)
        csi = np.random.randint(10, 100)
        
        # Risk heuristic to assign ground truth labels for testing
        macro_base = (lms_drop * 0.4) + (attendance * 0.3) + (delay * 0.2) + (sentiment * 0.1)
        
        micro_penalty = 0
        if tab_switches > 15 and csi < 60:
            micro_penalty += 20
        if idle_time > 300:
            micro_penalty += 15
            
        raw_risk = macro_base + micro_penalty
        
        if raw_risk < 25: stage = 0
        elif raw_risk < 50: stage = 1
        elif raw_risk < 75: stage = 2
        elif raw_risk < 90: stage = 3
        else: stage = 4
            
        data.append([lms_drop, attendance, delay, sentiment, tab_switches, idle_time, entropy, csi, stage])
        
    cols = ['lms_drop_score', 'attendance_decline', 'assignment_delay', 'negative_sentiment', 'tab_switches', 'idle_time_seconds', 'mouse_entropy', 'csi_score', 'target_burnout_stage']
    return pd.DataFrame(data, columns=cols)

def generate_report():
    print("Generating synthetic test set (2000 samples)...")
    df = generate_synthetic_data(2000)
    
    X = df.drop('target_burnout_stage', axis=1)
    y = df['target_burnout_stage']
    
    # We will split but we only care about evaluating a model on the test set.
    # To be extremely accurate to the live system, let's load the actual model if it exists
    model_path = os.path.join(os.path.dirname(__file__), 'burnout_model.pkl')
    
    if os.path.exists(model_path):
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
            print("Loaded existing model for evaluation.")
    else:
        print("Model not found. Training a fresh one for evaluation.")
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        X = X_test
        y = y_test
        
    y_pred = model.predict(X)
    
    accuracy = accuracy_score(y, y_pred)
    report = classification_report(y, y_pred, output_dict=True)
    
    # Feature Importance
    importances = model.feature_importances_
    features = X.columns
    importance_df = pd.DataFrame({'Feature': features, 'Importance': importances}).sort_values(by='Importance', ascending=False)
    
    # Build Markdown string
    md_content = f"""# Behavioral AI - Model Evaluation Report

**Model Architecture:** Random Forest Classifier (Supervised Learning)
**Target Variable:** Burnout Stage (0: Healthy -> 4: Critical Disengagement)
**Test Target Volume:** {len(y)} active sessions

## Overall Performance
**Accuracy Score:** {accuracy * 100:.2f}%
_The model correctly categorizes the student's burnout stage in {accuracy * 100:.2f}% of validation cases._

## Classification Metrics

| Class | Precision | Recall | F1-Score | Support |
|-------|-----------|--------|----------|---------|
| Stage 0 (Healthy) | {report.get('0', dict()).get('precision', 0):.2f} | {report.get('0', dict()).get('recall', 0):.2f} | {report.get('0', dict()).get('f1-score', 0):.2f} | {report.get('0', dict()).get('support', 0)} |
| Stage 1 (Mild) | {report.get('1', dict()).get('precision', 0):.2f} | {report.get('1', dict()).get('recall', 0):.2f} | {report.get('1', dict()).get('f1-score', 0):.2f} | {report.get('1', dict()).get('support', 0)} |
| Stage 2 (Dropping) | {report.get('2', dict()).get('precision', 0):.2f} | {report.get('2', dict()).get('recall', 0):.2f} | {report.get('2', dict()).get('f1-score', 0):.2f} | {report.get('2', dict()).get('support', 0)} |
| Stage 3 (High Risk)| {report.get('3', dict()).get('precision', 0):.2f} | {report.get('3', dict()).get('recall', 0):.2f} | {report.get('3', dict()).get('f1-score', 0):.2f} | {report.get('3', dict()).get('support', 0)} |
| Stage 4 (Critical) | {report.get('4', dict()).get('precision', 0):.2f} | {report.get('4', dict()).get('recall', 0):.2f} | {report.get('4', dict()).get('f1-score', 0):.2f} | {report.get('4', dict()).get('support', 0)} |
| **Weighted Average**| **{report.get('weighted avg', dict()).get('precision', 0):.2f}** | **{report.get('weighted avg', dict()).get('recall', 0):.2f}** | **{report.get('weighted avg', dict()).get('f1-score', 0):.2f}** | **{report.get('weighted avg', dict()).get('support', 0)}** |

## Feature Importance
_Which behavioral signals carry the highest weight when determining burnout probability?_

"""
    for index, row in importance_df.iterrows():
        md_content += f"- **{row['Feature']}**: {row['Importance'] * 100:.1f}%\n"

    md_content += "\n\n_Generated automatically by the Behavioral Intelligence Engine Validation Framework._"
    
    # Save to local directory
    report_path = "model_evaluation_report.md"
    with open(report_path, 'w') as f:
        f.write(md_content)
        
    print(f"✅ Generated report successfully at {report_path}")

if __name__ == "__main__":
    generate_report()
