from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
p=Path('app.py')
p.write_text(p.read_text(encoding='utf8').replace('Shiftwatch | Reliability','HUB-B12 | Shiftwatch').replace('>SHIFTWATCH &nbsp;', '>TEAM HUB-B12 &nbsp; / &nbsp; SHIFTWATCH &nbsp;'),encoding='utf8')
book=nb.read('Reliability.ipynb',4)
old=[c.source for c in book.cells]
cells=[]
def md(s): cells.append(nb.v4.new_markdown_cell(s))
def code(s): cells.append(nb.v4.new_code_cell(s.strip()))
md("""# HUB-B12 — Manufacturing equipment reliability
## 1. Understand the decision
Which machines should the planner inspect today? We predict a stop in the next 24 hours and the total downtime expected over that window. At most one in ten eligible observations can receive an inspection each day.

Run the cells in order from the project folder. The JSON contains simulated observations. The PDF defines the business rules. Keep future outcomes out of the inputs.""")
a=old[1]
code(a[:a.index('if not source')]+a[a.index('sensors ='):a.index('def read_rows')]+"""
with source.open(encoding='utf-8-sig') as file:
    first = json.loads(next(line for line in file if line.lstrip().startswith('{')).strip().rstrip(','))
print('Fields', list(first))
print('Measurements',first['measurements'])
print('Future labels',first['outcome'])""")
md("""## 2. Read the nested JSON
Read one object at a time. Keep the original row order for tracing deliveries. Reduce each usable grayscale patch to its mean and standard deviation. Record the patch status separately so that it cannot change the duplicate check.""")
s=a[a.index('def read_rows'):a.index('print(raw.describe')]
s=s[:s.index('            if patch:')]+"""            status = image_status(patch)
            patch_states.append(status)
            if status == 'Valid':
                pixels = np.asarray(patch, dtype=float)
                mean, spread = pixels.mean(), pixels.std()
"""+s[s.index('            yield'):]
code(Path('image_audit.py').read_text(encoding='utf-8-sig').split("if __name__")[0].split('import pandas as pd')[1]+'\npatch_states = []\n'+s.replace('def read_rows():','def read_rows():\n    patch_states.clear()')+"\nprint(raw.shape)\ndisplay(raw.head(3))")
md("""## 3. Profile missing and unusual evidence
A maximum of 999999 is a warning sign. Count missing values before cleaning and inspect the image audit. Never invent pixels to fill a missing inspection.""")
code("""display(raw[sensors].describe().T)
images = raw[['id']].assign(image_status=patch_states)
images.to_parquet('images.parquet')
counts = images.image_status.value_counts()
display(pd.DataFrame({'deliveries':counts,'percent':100*counts/len(raw)}))
counts.plot.barh(color='#08877e',title='Image availability across deliveries')""")
def split(i,marks,titles):
    s=old[i]
    idx=[0]+[s.index(x) for x in marks]+[len(s)]
    for j,t in enumerate(titles):
        md('## '+t)
        code(s[idx[j]:idx[j+1]])
split(3,["d = raw[raw.status"],["4. Reconcile deliveries\nA repeated asset can have a real history. Remove repeated parsed rows, quarantine all versions of conflicting IDs and check timestamps and site codes. F01 through F08 are the assumed routable sites.","5. Clean sensors and validate labels\nNormalize family names. Mark sentinel values, negative vibration and loads above 100% as missing. Keep questionable outcomes in the queue but exclude them from supervised training and error calculations."])
split(5,['lag = ','train = ','cut = '],["6. Treat notes as data\nOnly six exact phrases create indicators. Other text never controls a decision.","7. Build history without looking ahead\nUse yesterday’s measurements only when the gap is exactly one day. Preserve missing history.","8. Split the calendar\nTrain through 5 February, validate on 6–13 February and reserve 14 February onward for the final test. Assets can recur across dates.","9. Explore operating groups\nLearn the upper vibration cutoff on training data. Missing load or vibration means unassigned. High load starts at 75% after the vibration rule."])
md("Upper vibration has roughly twice the training stop rate of typical operation. High load alone looks similar to typical operation. These are descriptive associations.")
md("## 10. Define the inspection rule\nA miss costs 100 units. Inspection costs 1 plus 5 for a false alert. Solve 100p > 1 + 5(1 − p), then keep only the highest risks within each daily cap. Unknown outcomes still consume slots.")
code(old[7])
md("## 11. Compare machine learning and deep learning\nCompare boosted trees on different inputs with a sensor network of 32, 16 and 8 hidden units. Trees learn missing-value routing. The network uses training means, missing indicators and standardized inputs. Choose by validation cost. Higher average precision and lower Brier error are preferable.")
code(old[9])
split(11,['q, metrics = '],["12. Estimate downtime\nFit a separate boosted regressor including zero hours. Use the 90th percentile of absolute validation errors as a band around each forecast.","13. Test on later dates\nCompare with constant training risk, examine missed stops and false alerts, then compare predicted and observed risk by band."])
code("""assert (q.groupby('utc').inspect.mean() <= .10).all()
display(q.result.value_counts())
display(q.loc[q.result == 'Missed stop',['id','asset','utc','risk','hours']].nlargest(5,'hours'))""")
md("## 14. Save the planner’s outputs\nExport the model, predictions, audit tables and sponsor report. Restart Streamlit after retraining. Review the nominal interval coverage against the 90% target.")
code(old[13])
md("""## 15. Decide whether to deploy
The combined model earned a small validation cost advantage. Compare the timings above before paying for extra feeds. A daily batch allows more time than a real-time alert. The faster neural network had higher validation cost.

Keep the system in shadow mode. The daily cap leaves many stops unflagged, and the observed interval coverage falls short of 90%. Review errors with planners and test later periods and unfamiliar sites. This simulation cannot tell us how many stops an inspection would prevent.""")
book.cells=cells
nb.validate(book)
NotebookClient(book,timeout=900).execute()
nb.write(book,'Reliability.ipynb')
print(len(cells))
