# Shiftwatch | UC03

## HUB-B12 team members

| Team member | Work |
| --- | --- |
| Bandi Ashok | Prototype building |
| Goriparthi Pavithra Durga | EDA, Cleaning |
| Sanapalli Vikas | Model comparison and cost, Prototype building |
| Guthi Vignesh Babu | Cleaning, Model comparison and cost |

## Run the dashboard

Double-click Start.cmd. Keep the terminal open while using the dashboard. Ctrl+C stops the server. The app works from the saved model and evaluation files.

For a fresh setup use Python 3.11 and run python -m pip install -r requirements.txt. Open Reliability.ipynb in Jupyter or VS Code with that interpreter. Run all cells from this directory. The original JSON is read from Downloads/21836364-UC03_Manufacturing or from beside the notebook. Restart Streamlit after retraining. Only load trusted local joblib files.

- audit.parquet maps input row order to reconciliation status. deliveries.parquet contains parsed values and patch summaries. Exact repeats are assessed on these parsed fields.
- analytical.parquet holds eligible observations and features. Filter known before evaluating outcomes. Times are UTC.
- validation.csv compares the models. decisions.parquet includes the full held-out ranking by day with retrospective labels. Only inspect=True uses capacity.
- Predict action replaces one reading set in the historical batch. It never issues a work order. The risk threshold assumes the PDF costs and no additional constraints.
- Sponsor.md summarizes the simulated trial. The separate Business_Context.json was unavailable. Site routing and group cutoffs are assumptions.
