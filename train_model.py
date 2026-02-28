import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
import os

print("Generating synthetic historical learning data...")

# Generate 5,000 synthetic sessions
n_samples = 5000

# Features
# Macro Academic
lms_drop_score = np.random.randint(0, 100, n_samples)
attendance_decline = np.random.randint(0, 100, n_samples)
assignment_delay = np.random.randint(0, 100, n_samples)
negative_sentiment = np.random.randint(0, 100, n_samples)

# Micro Real-Time 
tab_switches = np.random.randint(0, 50, n_samples)
idle_time_seconds = np.random.randint(0, 600, n_samples)
mouse_entropy = np.random.uniform(0, 500, n_samples)
csi_score = np.random.randint(20, 100, n_samples)

# Define logic to generate labels (0 to 4 burnout stages)
# We use a noisy hidden function so the ML model has something to "learn"
labels = []
for i in range(n_samples):
    macro_base = (lms_drop_score[i] * 0.4) + (attendance_decline[i] * 0.3) + (assignment_delay[i] * 0.2) + (negative_sentiment[i] * 0.1)
    
    # High tab switches + low CSI = high cognitive load/distraction penalty
    micro_penalty = 0
    if tab_switches[i] > 15 and csi_score[i] < 60:
        micro_penalty += 20
    if idle_time_seconds[i] > 300:
        micro_penalty += 15
        
    raw_risk = macro_base + micro_penalty # Strict deterministic mapping without noise
    
    # Categorize into 0-4 stages
    if raw_risk < 25:
        labels.append(0) # Stage 0: Healthy
    elif raw_risk < 50:
        labels.append(1) # Stage 1: Mild Stress
    elif raw_risk < 75:
        labels.append(2) # Stage 2: Engagement Dropping
    elif raw_risk < 90:
        labels.append(3) # Stage 3: High Burnout Risk
    else:
        labels.append(4) # Stage 4: Critical Disengagement

df = pd.DataFrame({
    'lms_drop_score': lms_drop_score,
    'attendance_decline': attendance_decline,
    'assignment_delay': assignment_delay,
    'negative_sentiment': negative_sentiment,
    'tab_switches': tab_switches,
    'idle_time_seconds': idle_time_seconds,
    'mouse_entropy': mouse_entropy,
    'csi_score': csi_score,
    'target_burnout_stage': labels
})

X = df.drop('target_burnout_stage', axis=1)
y = df['target_burnout_stage']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

print("Training Random Forest Classifier on 8 features...")
model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
model.fit(X_train, y_train)

# Validation
y_pred = model.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"Model Accuracy: {acc * 100:.2f}%")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# Save the model
model_path = os.path.join(os.path.dirname(__file__), 'burnout_model.pkl')
with open(model_path, 'wb') as f:
    pickle.dump(model, f)
    
print(f"Model exported successfully to {model_path}")
