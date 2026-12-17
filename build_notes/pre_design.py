from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.graph_objects as go
from threadpoolctl import threadpool_limits

st.set_page_config(page_title="HUB-B12 | Shiftwatch",layout="wide",page_icon="⚙")
root = Path(__file__).parent
st.markdown("""<style>
.block-container{padding-top:2rem;max-width:1450px}
[data-testid=stMetric]{border:1px solid #829ba84a;border-radius:14px;padding:14px}
[data-testid=stMetricValue]{font-weight:700}
h1,h2,h3{letter-spacing:-.04em}
</style><div style="background:linear-gradient(115deg,#102338,#095658);padding:26px 32px;color:white;border-radius:18px;margin-bottom:20px">
<div style="font:600 12px monospace;letter-spacing:3px;color:#80ead4">TEAM HUB-B12 &nbsp; / &nbsp; SHIFTWATCH &nbsp; / &nbsp; UC03 &nbsp; • &nbsp; SIMULATION</div>
<div style="font-size:34px;font-weight:700;letter-spacing:-1px">Inspection planning</div>
24-hour outlook &nbsp; · &nbsp; Eight plants &nbsp; · &nbsp; Shadow mode</div>""",unsafe_allow_html=True)

@st.cache_resource
def load(stamp):
    audit = pd.read_parquet(root/'audit.parquet',columns=['status'])
    images = pd.read_parquet(root/'images.parquet')
    decisions = pd.read_parquet(root/'decisions.parquet')
    assert decisions.id.equals(images.loc[decisions.index,'id'])
    decisions['image_status'] = images.image_status.reindex(decisions.index)
    assert decisions.image_status.eq('Valid').equals(decisions.brightness.notna())
    return joblib.load(root/'models.joblib'), decisions, audit.status.value_counts(), images.image_status.value_counts()

b,q,audit,images = load(((root/'models.joblib').stat().st_mtime,(root/'images.parquet').stat().st_mtime))
def cards(*pairs):
    for col,(name,value) in zip(st.columns(len(pairs)),pairs):
        col.metric(name,value)

page = st.radio('Workspace',['Daily queue','Explore data','Predict action','Model review'],horizontal=True,label_visibility='collapsed')
if page in ['Daily queue','Predict action']:
    day = st.selectbox('Decision day · UTC',sorted(q.utc.dt.date.unique()))
    batch = q[q.utc.dt.date == day]
    cap = len(batch)//10
    selected = batch[batch.inspect]
    cards(('Eligible',f'{len(batch):,}'),('Inspections',f'{len(selected)} / {cap}'),
          ('Capacity used',f'{len(selected)/len(batch):.2%}'),('Selected downtime',f'{selected.expected.sum():,.0f} h'))
    st.caption('Total forecast hours across selected machines. Inspection does not guarantee recovery of those hours.')
    if page == 'Daily queue':
        st.subheader('Inspection order')
        left,right = st.columns(2)
        mode = left.selectbox('Show',['Inspect','All decisions','Check evidence','Missed stop','False alert','Unknown'])
        plant = right.selectbox('Plant filter',['All sites']+sorted(batch.plant.unique()))
        view = batch.copy()
        view['rank'] = np.arange(1,len(view)+1)
        if mode == 'Inspect':
            view = view[view.inspect]
        elif mode == 'Check evidence':
            view = view[view.uncertain]
        elif mode != 'All decisions':
            view = view[view.result == mode]
        if plant != 'All sites':
            view = view[view.plant == plant]
        st.caption('Filtering retains the original cross-site rank. Check evidence flags sensor gaps, unknown families or untrusted notes.')
        show = view[['rank','id','asset','plant','family','group','risk','expected','image_status','inspect','uncertain']].copy()
        show.risk *= 100
        st.dataframe(show,hide_index=True,use_container_width=True,height=340,column_config={
            'risk':st.column_config.ProgressColumn('Stop risk',min_value=0,max_value=100,format='%.1f%%'),
            'expected':st.column_config.NumberColumn('Hours',format='%.2f')})
        st.download_button('Download current list',show.rename(columns={'risk':'risk_pct'}).to_csv(index=False),'inspections.csv')
        if view.empty:
            st.info('No matching observations.')
            st.stop()
    else:
        view = batch
    rid = st.selectbox('Review observation',view.id)
    row = view[view.id == rid].iloc[0]
    if row.image_status == 'Missing':
        st.warning('Missing image | The inspection patch is null. The model scored this observation without visual measurements.')
    elif row.image_status == 'Malformed':
        st.warning('Malformed image | The patch failed the 8 x 8 grayscale check. Its pixels were excluded from prediction.')
    else:
        st.success(f'Valid image | 8 x 8 grayscale | Brightness {row.brightness:.1f} | Contrast {row.contrast:.1f}')
    if row.uncertain:
        st.warning('Verify the evidence with an operator before acting.')
    st.caption(f"{row.asset}  /  {row.plant}  /  {row.family}  •  Note: {row.note if row.note in b['notes'] else 'Blocked or unavailable'}  •  Patch: {'usable' if pd.notna(row.brightness) else 'unavailable'}  •  Prior vibration: {row.prev_vibration_mm_s:.2f}")
    if page == 'Predict action':
        st.subheader('Replay a sensor change')
        st.write('Edit a reading to rescore this observation against its original peers. Blank readings stay missing. History, patch and note remain fixed.')
        x = view[view.id==rid].copy()
        for c,key in zip(st.columns(5),b['sensors']):
            val = c.number_input(key,value=None if pd.isna(row[key]) else float(row[key]),min_value=0.,max_value=100. if key=='load_pct' else 999998.,format='%.3f',key=rid+key)
            x[key] = np.nan if val is None else val
        with threadpool_limits(2):
            risk = b['model'].predict_proba(x[b['features']])[0,1]
            hours = np.clip(b['reg'].predict(x[b['features']])[0],0,24)
        peers = batch[batch.id!=rid]
        rank = 1+((peers.risk>risk)|((peers.risk==risk)&(peers.id<rid))).sum()
        if x[b['sensors']].isna().any(axis=None) or ((x[b['sensors']] < batch[b['sensors']].min()) | (x[b['sensors']] > batch[b['sensors']].max())).any(axis=None):
            st.warning('Missing or outside today’s observed range. Treat the estimate as uncertain.')
        cards(('Stop risk',f'{risk:.2%}'),('Downtime',f'{hours:.2f} h'),('Daily rank',str(rank)),('Suggested action','Inspect' if rank<=cap and risk>6/105 else 'Monitor'))
        st.caption(f"Nominal 90% downtime band {max(0,hours-b['radius']):.2f}–{min(24,hours+b['radius']):.2f} h · {b['winner']} model · Changes are hypothetical and do not alter the queue.")
    else:
        cards(('Risk',f'{row.risk:.1%}'),('Forecast',f'{row.expected:.2f} h'),('90% band',f'{row.low:.1f}–{row.high:.1f} h'),('Outcome review',row.result))
        st.dataframe(pd.DataFrame({'Reading':row[b['sensors']].astype(float),'Daily median':batch[b['sensors']].median()}),use_container_width=True)
    st.caption('Inspect only above 5.71% risk and within the top 10% by day. A miss costs 100 units, a false alert adds 5 and each inspection costs 1.')
elif page == 'Explore data':
    n = audit['eligible']
    cards(('Delivered',f'{audit.sum():,}'),('Eligible',f'{n:,}'),('Outside view',f'{audit.sum()-n:,}'),('Held out',f'{len(q):,}'))
    with st.expander('Delivery reconciliation'):
        st.dataframe(audit.to_frame('Deliveries'))
        st.write('Conflicting IDs are quarantined. Repeats, invalid dates, ambiguous events and unverified plant codes are excluded.')
    st.subheader('Inspection image quality')
    total = images.sum()
    st.caption(f'All {total:,} raw deliveries, including repeats and excluded records. Each valid patch contains 8 x 8 grayscale pixels with values from 0 to 255.')
    cards(*[(f'{label} ({images[label]/total:.2%})', f'{images[label]:,}') for label in ['Valid','Missing','Malformed']])
    missing = total-images['Valid']
    st.warning(f'{missing:,} deliveries ({missing/total:.2%}) have no usable image. Missing patches are null. Malformed patches fail the shape or pixel checks. Both leave brightness and contrast unavailable. The model still scores the remaining evidence.')
    st.subheader('Where does disruption concentrate?')
    key = st.selectbox('Compare held-out observations by',['group','plant','family','uncertain','image_status'])
    g = q[q.known].groupby(key).agg(observations=('id','size'),stop_rate=('stop','mean'),mean_hours=('hours','mean')).sort_values('stop_rate',ascending=False)
    fig = go.Figure(go.Bar(x=g.index.astype(str),y=g.stop_rate,marker_color=['#e59346']+['#12968c']*(len(g)-1),texttemplate='%{y:.1%}',textposition='auto'))
    fig.update_layout(height=290,margin=dict(t=10,b=10),yaxis_tickformat='.0%')
    st.plotly_chart(fig,use_container_width=True)
    st.write(f"Among usable outcomes, {g.index[0]} had the highest stop rate ({g.stop_rate.iloc[0]:.1%}). Differences describe associations in simulated data.")
    st.dataframe(g,use_container_width=True)
    st.caption(f"Upper vibration starts at {b['cut']:.3f} mm/s. Remaining loads of at least 75% are high. Missing load or vibration leaves the record unassigned.")
    st.subheader('Evidence gaps')
    st.bar_chart(q[b['sensors']+['brightness']].isna().mean()*100,color='#12968c')
    st.caption(f"Percent missing in the test period. Brightness represents patch availability. {(~q.known).sum():,} outcomes were withheld from error calculations.")
else:
    st.markdown((root/'Sponsor.md').read_text(encoding='utf8'))
    st.subheader('Validation • 6–13 February')
    st.dataframe(pd.read_csv(root/'validation.csv',index_col=0).round(4),use_container_width=True)
    st.caption('Higher average precision (AP) is better. Lower Brier error and cost are better. Scoring time covers the full validation batch in milliseconds.')
    st.subheader('Held-out calibration')
    a = q[q.known]
    st.dataframe(a.groupby(pd.cut(a.risk,10),observed=True).agg(rows=('id','size'),forecast=('risk','mean'),actual=('stop','mean')).reset_index(drop=True),use_container_width=True)
    st.write('Use Daily queue to review missed stops and false alerts by record.')
