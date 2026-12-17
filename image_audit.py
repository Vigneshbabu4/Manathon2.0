from pathlib import Path
import json
import pandas as pd

def image_status(p):
    if p is None:
        return 'Missing'
    if isinstance(p,list) and len(p)==8 and all(
        isinstance(row,list) and len(row)==8 and
        all(type(x) in (int,float) and 0<=x<=255 for x in row) for row in p):
        return 'Valid'
    return 'Malformed'

if __name__ == '__main__':
    source = Path(__file__).with_name('UC03_Manufacturing_Unclean_500k.json')
    with source.open(encoding='utf-8-sig') as file:
        records = (json.loads(line.strip().rstrip(',')) for line in file if line.lstrip().startswith('{'))
        data = pd.DataFrame(((r['record_id'],image_status(r.get('inspection_patch'))) for r in records),columns=['id','image_status'])
    assert len(data)==500000
    print(data.image_status.value_counts())
    data.to_parquet(source.with_name('images.parquet'))
