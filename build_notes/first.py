# %% # Which machines deserve the next inspection?
# Each row is a decision at a particular time. Start with the delivery trail so a correction never silently becomes a second inspection.
# %%
from pathlib import Path
import json
import numpy as np
import pandas as pd

source = Path('UC03_Manufacturing_Unclean_500k.json')
if not source.exists():
    source = Path.home() / 'Downloads' / '21836364-UC03_Manufacturing' / source

sensors = ['temperature_c','vibration_mm_s','pressure_bar','load_pct','operating_hours']

def read_rows():
    # The supplied array has one object per line. Keep only patch summaries in memory.
    with source.open(encoding='utf-8-sig') as file:
        for line in file:
            if not line.lstrip().startswith('{'):
                continue
            r = json.loads(line.strip().rstrip(','))
            m = r.get('measurements') or {}
            y = r.get('outcome') or {}
            patch = r.get('inspection_patch')
            mean = spread = np.nan
            if patch:
                try:
                    pixels = np.asarray(patch, dtype=float)
                    if pixels.shape == (8,8) and pixels.min() >= 0 and pixels.max() <= 255:
                        mean, spread = pixels.mean(), pixels.std()
                except (TypeError, ValueError):
                    pass
            yield (r.get('record_id'), r.get('equipment_id'), r.get('plant_id'),
                   r.get('observed_at'), r.get('equipment_family'),
                   *(m.get(k) for k in sensors), mean, spread, r.get('operator_note'),
                   y.get('unplanned_stop_next_24h'), y.get('downtime_hours_next_24h'))

columns = ['id','asset','plant','time','family',*sensors,'brightness','contrast','note','stop','hours']
raw = pd.DataFrame.from_records(read_rows(), columns=columns)
assert len(raw) == 500_000
for col in sensors + ['stop','hours']:
    raw[col] = pd.to_numeric(raw[col], errors='coerce')
raw.to_parquet('deliveries.parquet')
print(raw.describe(include='all').T.to_string())
print(raw.note.value_counts().head(20))
print(raw.duplicated().sum(),raw.id.duplicated().sum(),raw.duplicated(['asset','time']).sum())
print(raw.tail().to_string())

