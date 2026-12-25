# Training report

Generated: 2026-11-19T03:00:19+00:00

- Recordings used: 1440 (train 1080, test 360)
- Train actors: [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24]
- Test actors (never seen in training): [1, 2, 19, 20, 21, 22]
- Best model (highest macro-F1 on the test actors): **Logistic Regression**

| Model | Accuracy | Precision (macro) | Recall (macro) | F1 (macro) | Train time (s) |
|---|---|---|---|---|---|
| Logistic Regression | 0.533 | 0.544 | 0.531 | 0.531 | 0.124 |
| Support Vector Machine (RBF) | 0.519 | 0.547 | 0.518 | 0.517 | 1.067 |
| Random Forest | 0.464 | 0.475 | 0.448 | 0.438 | 1.187 |
