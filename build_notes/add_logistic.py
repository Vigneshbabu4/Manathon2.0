from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
import copy, tempfile
path=Path('KLU&Path3_HUB-B12.ipynb')
original=path.read_bytes()
book=nb.read(path,4)
cells=book.cells
assert 'sets = ' in cells[22].source
md=nb.v4.new_markdown_cell
code=nb.v4.new_code_cell
cells[21].source="""## 11. Compare machine learning and deep learning

### 11a. Start with Logistic Regression
Can five current sensor readings improve the inspection order? The constant baseline gives every machine the same risk. Logistic Regression learns a separate weight for each reading and predicts the probability of a stop within 24 hours.

Fit the median and scale on training rows only. Missing-value indicators let the model distinguish a gap from a real reading at the median. Keep the same daily limit and cost rule for every model."""
cells[22].source=cells[22].source.replace('models, results = {}, {}','').replace('table = pd.DataFrame',"""sets['Logistic Regression'] = sensors
table = pd.DataFrame""")
cells[22:22]=[code("""from sklearn.linear_model import LogisticRegression

logistic = make_pipeline(
    SimpleImputer(strategy='median', add_indicator=True),
    StandardScaler(),
    LogisticRegression(max_iter=1000, random_state=17)
)

start = perf_counter()
logistic.fit(d.loc[train, sensors], d.loc[train, 'stop'])
fitted = perf_counter()
valid_risk = logistic.predict_proba(d.loc[valid, sensors])[:, 1]
elapsed = perf_counter() - fitted

log_queue, log_scores = evaluate(d[valid], valid_risk)
assert log_queue.groupby('utc').inspect.mean().max() <= 0.10
models = {'Logistic Regression': logistic}
results = {'Logistic Regression': dict(**log_scores, fit_seconds=fitted-start,
                                       score_ms=1000*elapsed)}
display(pd.Series(log_scores, name='Validation').to_frame().round(4))"""),
md("""### 11b. Which readings shift the estimate?
A positive coefficient raises the predicted log odds as the reading increases, holding other inputs fixed. The bars show a one-standard-deviation change. These are associations, not causes. The chart focuses on the five readings and leaves out the missing-value indicators."""),
code("""weights = pd.Series(logistic[-1].coef_[0][:len(sensors)], index=sensors).sort_values()
ax = weights.plot.barh(color=np.where(weights > 0, '#00786e', '#bc5826'),
                       title='Logistic Regression | Sensor coefficients')
ax.axvline(0, color='black', linewidth=0.8)
ax.set_xlabel('Change in log odds per standard deviation')
display(weights.round(4).to_frame('Coefficient'))"""),
md("""### 11c. Compare all seven candidates
Use the same validation dates for Logistic Regression, five boosted tree variants and a neural network with 32, 16 and 8 hidden units. Choose the lowest inspection cost before evaluating later dates. Higher average precision (AP) and lower Brier error are preferable.""")]
cells[31:31]=[md("""### 13a. Check the simple model on later dates
Compare the same test observations under three approaches. The selected model was chosen on validation cost. This table does not change that choice."""),
code("""test_risk = logistic.predict_proba(d.loc[test, sensors])[:, 1]
log_test, log_metrics = evaluate(d[test], test_risk)
assert log_test.groupby('utc').inspect.mean().max() <= 0.10
comparison = pd.DataFrame({
    'Constant training risk': baseline,
    'Logistic Regression': log_metrics,
    f'Selected model ({winner})': metrics
}).T
display(comparison.round(4))
difference = log_metrics['cost'] - metrics['cost']
print(f'Logistic Regression cost minus selected model cost: {difference:+,} units')""")]
# Reuse the existing cleaned rows, then rerun the model sections in isolation.
with tempfile.TemporaryDirectory() as temp:
    setup=code(f"""import pandas as pd
import numpy as np
from pathlib import Path
sensors = ['temperature_c','vibration_mm_s','pressure_bar','load_pct','operating_hours']
d = pd.read_parquet({str(Path('analytical.parquet').resolve())!r})
raw = range(500000)
""")
    run=nb.v4.new_notebook(cells=[setup]+copy.deepcopy(cells[11:]))
    NotebookClient(run,kernel_name='python3',timeout=600,resources={'metadata':{'path':temp}}).execute()
    n=0
    for i,c in enumerate(cells):
        if c.cell_type=='code':
            n+=1
            if i>=20:
                c.outputs=run.cells[i-10].outputs
                c.metadata.pop('execution',None)
            c.execution_count=n
    print(Path(temp,'validation.csv').read_text())
    print(cells[32].outputs[-1]['text'])
    nb.validate(book)
    assert path.read_bytes()==original
    nb.write(book,path)
