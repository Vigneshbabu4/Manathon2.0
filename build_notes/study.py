# %% ## One decision per machine and timestamp
# Quarantine every version of a conflicting ID. F01 through F08 are the recurring sites. Keep other sites visible but hold them for routing checks. Future outcomes never decide who enters the queue.
# %%
repeat = raw.duplicated()
conflicts = raw.loc[~repeat,'id']
bad_ids = conflicts[conflicts.duplicated(False)]
raw['utc'] = pd.to_datetime(raw.time, utc=True, errors='coerce')
status = np.select([raw.id.isin(bad_ids),repeat,raw.utc.isna(),
                    ~raw.plant.str.fullmatch('F0[1-8]')],
                   ['conflict','repeat','invalid time','check plant'], default='eligible')
events = raw.loc[status == 'eligible']
collision = events.duplicated(['asset','utc'],keep=False)
status[events.index[collision]] = 'ambiguous event'
raw['status'] = status
print(raw.status.value_counts())
raw[['id','asset','time','plant','status']].to_parquet('audit.parquet')
d = raw[raw.status == 'eligible'].sort_values(['asset','utc']).copy()
d.family = d.family.str.strip().str.lower()
d[sensors] = d[sensors].replace(999999,np.nan)
d.loc[d.vibration_mm_s < 0,'vibration_mm_s'] = np.nan
d.loc[d.load_pct > 100,'load_pct'] = np.nan
d['known'] = d.stop.isin([0,1]) & d.hours.between(0,24) & (d.stop == (d.hours > 0))
print('Unresolved labels:', (~d.known).sum())
print(d[sensors].isna().mean())
# %% ## What would a planner know at midnight?
# Compare each reading with yesterday only. Never bridge a missing day. Encode the six routine phrases by exact match. Everything else stays outside the note vocabulary.
# %%
notes = ['Audio observation pending verification','Load change noted','Routine reading logged',
         'Reading repeated after restart','No manual inspection this shift','Inspect housing during planned stop']
text_features = []
for i, phrase in enumerate(notes):
    key = f'note_{i}'
    d[key] = d.note.eq(phrase).astype(int)
    text_features.append(key)

lag = ['prev_'+s for s in sensors[:4]]
previous = d.groupby('asset')[sensors[:4]].shift()
d[lag] = previous.where(d.groupby('asset').utc.diff() == pd.Timedelta(days=1))
image = ['brightness','contrast']
d['uncertain'] = d[sensors].isna().any(axis=1) | d.family.eq('unknown') | ~d.note.isin(notes)
train = d.utc.lt('2026-02-06') & d.known
valid = d.utc.between('2026-02-06','2026-02-13')
test = d.utc.ge('2026-02-14')
cut = d.loc[train,'vibration_mm_s'].quantile(.75)
d['group'] = np.select([d[['load_pct','vibration_mm_s']].isna().any(axis=1),
                       d.vibration_mm_s.ge(cut),d.load_pct.ge(75)],
                      ['Unassigned','Upper vibration','High load'],default='Typical')
print('Training vibration cutoff',cut)
print(d[train].groupby('group').agg(n=('id','size'),risk=('stop','mean'),hours=('hours','mean')))
d[train].groupby('group').stop.mean().plot.barh(title='Training stop fraction',color='#08877e')
# %% ## How many stops can we catch with one slot in ten?
# Rank across all sites each day. A slot has positive expected value when 100p exceeds 1 + 5(1-p). Unknown outcomes consume slots but cannot contribute to measured cost.
# %%
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, brier_score_loss, mean_absolute_error
from threadpoolctl import threadpool_limits
from time import perf_counter
import joblib

limits = threadpool_limits(2)
def evaluate(rows, risk):
    ranked = rows.assign(risk=risk).sort_values(['utc','risk','id'],ascending=[True,False,True])
    day = ranked.groupby('utc')
    ranked['inspect'] = (day.cumcount() < day.id.transform('size') // 10) & (ranked.risk > 6/105)
    scored = ranked[ranked.known]
    alert = scored.inspect
    missed = (scored.stop.eq(1) & ~alert).sum()
    false = (scored.stop.eq(0) & alert).sum()
    metrics = dict(AP=average_precision_score(scored.stop,scored.risk),
                   Brier=brier_score_loss(scored.stop,scored.risk),
                   missed=missed,false_alerts=false,slots=ranked.inspect.sum(),
                   cost=100*missed+5*false+ranked.inspect.sum())
    return ranked, metrics

# %% ## Give each source the same validation days
# Test one addition at a time against the sensor model. The dense network has three hidden layers. Use validation cost to pick the risk model before opening the last three weeks.
# %%
sets = {'Sensors':sensors,'History':sensors+lag,'Patch':sensors+image,
        'Notes':sensors+text_features,'Combined':sensors+lag+image+text_features,'Deep':sensors}
models, results = {}, {}
for name, cols in sets.items():
    clf = HistGradientBoostingClassifier(max_iter=65,max_leaf_nodes=15,random_state=17)
    if name == 'Deep':
        clf = make_pipeline(SimpleImputer(add_indicator=True),StandardScaler(),
              MLPClassifier(hidden_layer_sizes=(32,16,8),batch_size=1024,
                            early_stopping=True,max_iter=35,random_state=17))
    start = perf_counter()
    clf.fit(d.loc[train,cols],d.loc[train,'stop'])
    fitted = perf_counter()
    prob = clf.predict_proba(d.loc[valid,cols])[:,1]
    elapsed = perf_counter()-fitted
    _, scores = evaluate(d[valid],prob)
    results[name] = dict(**scores,fit_seconds=fitted-start,score_ms=1000*elapsed)
    models[name] = clf
    print(name,scores)
table = pd.DataFrame(results).T.sort_values('cost')
table.to_csv('validation.csv')
winner = table.index[0]
features = sets[winner]
model = models[winner]
print(table.round(4))
# %% ## How much time could we lose?
# Fit the conditional mean including zero hours. Reserve validation residuals for a nominal 90% error band. Changes over time and repeated assets can break coverage, so measure it again.
# %%
reg = HistGradientBoostingRegressor(max_iter=75,max_leaf_nodes=15,random_state=17)
reg.fit(d.loc[train,features],d.loc[train,'hours'])
def forecast(rows):
    return reg.predict(rows[features]).clip(0,24)

v = d[valid & d.known]
radius = np.quantile(abs(v.hours-forecast(v)),.90,method='higher')
q, metrics = evaluate(d[test],model.predict_proba(d.loc[test,features])[:,1])
q['expected'] = forecast(q)
q['low'] = (q.expected-radius).clip(lower=0)
q['high'] = (q.expected+radius).clip(upper=24)
q['result'] = np.select([~q.known,q.inspect & q.stop.eq(0),~q.inspect & q.stop.eq(1)],
                        ['Unknown','False alert','Missed stop'],default='Correct')
a = q[q.known]
_, baseline = evaluate(d[test],np.full(test.sum(),d.loc[train,'stop'].mean()))
print(metrics,baseline)
print(a.groupby('result')[sensors+['risk','hours','expected']].mean())
print(a.groupby(pd.cut(a.risk,10),observed=True).agg(n=('id','size'),predicted=('risk','mean'),actual=('stop','mean')))
# %% ## Handover and release decision
# Keep all held-out predictions, including unresolved outcomes. Inspect errors by ID before considering a trial.
# %%
mae = mean_absolute_error(a.hours,a.expected)
naive = mean_absolute_error(a.hours,np.full(len(a),d.loc[train,'hours'].mean()))
coverage = a.hours.between(a.low,a.high).mean()
q.to_parquet('decisions.parquet')
d.to_parquet('analytical.parquet')
joblib.dump(dict(model=model,reg=reg,features=features,sensors=sensors,notes=notes,
                 radius=radius,cut=cut,winner=winner), 'models.joblib')
report = f"""# Defer live deployment · {winner}
The simulation supplied {len(raw):,} deliveries. We retained {len(d):,} observations. The final window covers {len(q):,} decisions from 14 February through 5 March, including {(~q.known).sum():,} unresolved outcomes.
 
We selected {q.inspect.sum():,} inspections and missed {metrics['missed']:,} known stops. There were {metrics['false_alerts']:,} false alerts. Measured cost was {metrics['cost']:,} units versus {baseline['cost']:,} for constant training risk with ID tie breaks. All slots cost one unit. Unresolved outcomes could add up to {100*((~q.known)&~q.inspect).sum()+5*((~q.known)&q.inspect).sum():,} units to model cost.

Average precision was {metrics['AP']:.3f} and Brier error was {metrics['Brier']:.3f}. Expected downtime missed by {mae:.2f} hours on average versus {naive:.2f} for the training mean. The nominal 90% band covered {coverage:.1%} of usable outcomes.

Validation cost changes versus sensors in units (negative is better) were {dict((k,int(x-table.loc['Sensors','cost'])) for k,x in table.cost.items())}. See validation.csv for batch timings. Small differences may be sampling noise. Patch summaries discard spatial detail and yesterday's readings cover only one lag.

Run in shadow mode first. Verify site codes, unresolved labels and daily workload with planners. The same assets can recur across periods. These simulated results cannot establish real plant accuracy or stops prevented."""
Path('Sponsor.md').write_text(report,encoding='utf8')
print(report)
