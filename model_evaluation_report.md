# Behavioral AI - Model Evaluation Report

**Model Architecture:** Random Forest Classifier (Supervised Learning)
**Target Variable:** Burnout Stage (0: Healthy -> 4: Critical Disengagement)
**Test Target Volume:** 2000 active sessions

## Overall Performance
**Accuracy Score:** 79.40%
_The model correctly categorizes the student's burnout stage in 79.40% of validation cases._

## Classification Metrics

| Class | Precision | Recall | F1-Score | Support |
|-------|-----------|--------|----------|---------|
| Stage 0 (Healthy) | 1.00 | 0.24 | 0.38 | 251.0 |
| Stage 1 (Mild) | 0.81 | 0.85 | 0.83 | 1081.0 |
| Stage 2 (Dropping) | 0.75 | 0.96 | 0.84 | 601.0 |
| Stage 3 (High Risk)| 0.86 | 0.55 | 0.67 | 66.0 |
| Stage 4 (Critical) | 0.00 | 0.00 | 0.00 | 1.0 |
| **Weighted Average**| **0.82** | **0.79** | **0.77** | **2000.0** |

## Feature Importance
_Which behavioral signals carry the highest weight when determining burnout probability?_

- **lms_drop_score**: 24.8%
- **attendance_decline**: 17.4%
- **idle_time_seconds**: 12.6%
- **csi_score**: 12.0%
- **assignment_delay**: 11.2%
- **tab_switches**: 9.9%
- **negative_sentiment**: 6.7%
- **mouse_entropy**: 5.4%


_Generated automatically by the Behavioral Intelligence Engine Validation Framework._