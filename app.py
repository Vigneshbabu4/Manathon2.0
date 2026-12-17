from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.graph_objects as go
from threadpoolctl import threadpool_limits

st.set_page_config(page_title="HUB-B12 | Shiftwatch",layout="wide",page_icon="⚙")
root = Path(__file__).parent
from design import masthead, distribution
masthead()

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
    heading,calendar = st.columns([2,1])
    heading.subheader('Daily inspection queue' if page=='Daily queue' else 'Sensor simulator')
    day = calendar.selectbox('Decision day · UTC',sorted(q.utc.dt.date.unique()),format_func=lambda x:x.strftime('%a, %d %b %Y  ·  UTC'),label_visibility='collapsed')
    batch = q[q.utc.dt.date == day]
    cap = len(batch)//10
    selected = batch[batch.inspect]
    cards(('Eligible',f'{len(batch):,}'),('Inspections',f'{len(selected)} / {cap}'),
          ('Share selected',f'{len(selected)/len(batch):.2%}'),('Forecast downtime',f'{selected.expected.sum():,.0f} h'))
    st.caption('Total forecast hours across selected machines. Inspection does not guarantee recovery of those hours.')
    if page == 'Daily queue':
        distribution(batch)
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
        st.markdown(f'**{len(view):,} observations** &nbsp; / &nbsp; Ranked across all sites')
        if mode=='Check evidence':
            st.caption('Sensor gaps, unknown families or untrusted notes require a check.')
        show = view[['rank','asset','plant','risk','expected','inspect','image_status','family','group','uncertain','id']].copy()
        show.risk *= 100
        st.dataframe(show,hide_index=True,use_container_width=True,height=340,column_config={
            'rank':'Rank','asset':'Equipment','plant':'Plant','inspect':'Inspect','image_status':'Image','family':'Family','group':'Operating group','uncertain':'Check','id':'Record',
            'risk':st.column_config.ProgressColumn('Stop risk',min_value=0,max_value=100,format='%.1f%%'),
            'expected':st.column_config.NumberColumn('Hours',format='%.2f')})
        st.download_button('Download current list',show.rename(columns={'risk':'risk_pct'}).to_csv(index=False),'inspections.csv')
        if view.empty:
            st.info('No matching observations.')
            st.stop()
    else:
        view = batch
    st.subheader('Observation detail')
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
            val = c.number_input(dict(zip(b['sensors'],['Temperature (°C)','Vibration (mm/s)','Pressure (bar)','Load (%)','Operating hours']))[key],value=None if pd.isna(row[key]) else float(row[key]),min_value=0.,max_value=100. if key=='load_pct' else 999998.,format='%.3f',key=rid+key)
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
    st.subheader('Data quality and operating patterns')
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
    fig = go.Figure(go.Bar(x=g.index.astype(str),y=g.stop_rate,marker_color=['#e59346']+['#12968c']*(len(g)-1),texttemplate='%{y:.1%}',textposition='outside',textfont=dict(color='#102f3c',size=14),cliponaxis=False))
    fig.update_layout(height=310,margin=dict(t=34,b=10),yaxis_tickformat='.0%')
    fig.update_layout(template='plotly_white',font=dict(color='#102f3c',size=14),
                         paper_bgcolor='white',plot_bgcolor='white')
    st.plotly_chart(fig,use_container_width=True,theme=None)
    st.write(f"Among usable outcomes, {g.index[0]} had the highest stop rate ({g.stop_rate.iloc[0]:.1%}). Differences describe associations in simulated data.")
    st.dataframe(g,use_container_width=True)
    st.caption(f"Upper vibration starts at {b['cut']:.3f} mm/s. Remaining loads of at least 75% are high. Missing load or vibration leaves the record unassigned.")
    st.subheader('Evidence gaps')
    st.bar_chart(q[b['sensors']+['brightness']].isna().mean()*100,color='#12968c')
    st.caption(f"Percent missing in the test period. Brightness represents patch availability. {(~q.known).sum():,} outcomes were withheld from error calculations.")
else:
    st.subheader('Model performance')
    known=q[q.known]
    cards(('Selected model',b['winner']),('Missed stops',f"{(q.result=='Missed stop').sum():,}"),('False alerts',f"{(q.result=='False alert').sum():,}"),('Mean absolute error',f"{(known.hours-known.expected).abs().mean():.2f} h"))
    st.info('Shadow mode only. Validate with planners before assigning work.')
    with st.expander('Read the sponsor report'):
        st.markdown((root/'Sponsor.md').read_text(encoding='utf8'))
    st.subheader('Validation • 6–13 February')
    comparison=pd.read_csv(root/'validation.csv',index_col=0)
    delta=comparison.cost-comparison.loc['Sensors','cost']
    chart=go.Figure(go.Bar(y=delta.index,x=delta,orientation='h',marker_color=['#008879' if v<0 else '#d97839' for v in delta],text=[f'{v:+,.0f}' for v in delta],textposition='outside',cliponaxis=False))
    chart.update_layout(height=280,margin=dict(t=8,b=5,r=52,l=5),xaxis_title='Cost difference from sensors alone (units)',yaxis_autorange='reversed',xaxis_range=[delta.min()-1200,delta.max()+1200])
    chart.update_layout(template='plotly_white',font=dict(color='#102f3c',size=14),
                         paper_bgcolor='white',plot_bgcolor='white')
    st.plotly_chart(chart,use_container_width=True,theme=None)
    st.dataframe(comparison.round(4),use_container_width=True)
    st.caption('Higher average precision (AP) is better. Lower Brier error and cost are better. Scoring time covers the full validation batch in milliseconds.')
    st.subheader('Held-out calibration')
    a = q[q.known]
    st.dataframe(a.groupby(pd.cut(a.risk,10),observed=True).agg(rows=('id','size'),forecast=('risk','mean'),actual=('stop','mean')).reset_index(drop=True),use_container_width=True)
    st.write('Use Daily queue to review missed stops and false alerts by record.')
