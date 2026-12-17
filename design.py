import base64
from html import escape
import streamlit as st

def masthead():
    rings = ''.join(f'<circle r="{r}" stroke-width="{w}" stroke-dasharray="{dash}"/>' for r,w,dash in [(148,1,'4 4'),(133,11,'2 5'),(117,2,'none'),(111,1,'none'),(85,1,'none'),(58,2,'none'),(48,7,'1 3'),(34,1,'none')])
    spokes = ''.join(f'<g transform="rotate({i*30})"><circle cy="-84" r="19"/><circle cy="-84" r="13" fill="#184858"/><path d="M0 -147v18 M-5 -84h10 M0 -89v10"/></g>' for i in range(12))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="540" height="208" viewBox="0 0 540 208"><g fill="none" stroke="#70cfcc" stroke-opacity=".64" transform="translate(314 108)">{rings}{spokes}<path d="M-255 0H212 M0 -130v250" stroke-dasharray="6 5"/><path d="M-85 -40l-42 -31h-88 M91 41l37 32h63"/><g stroke="#c3fa61" stroke-width="3"><path d="M-114 36A120 120 0 0 1 -95 -73 M103 -62A120 120 0 0 1 120 0"/><circle r="4" cx="-85" cy="-40"/><circle r="4" cx="91" cy="41"/></g></g></svg>"""
    art=base64.b64encode(svg.encode()).decode()
    st.html("""<style>
    .block-container{max-width:1440px;padding:3.4rem 4.4% 4rem}
    [data-testid="stHeader"]{background:transparent;height:2.8rem}
    .hero{position:relative;isolation:isolate;overflow:hidden;border-radius:20px;color:#fff;padding:26px 34px;background:linear-gradient(109deg,#0a1e2e 34%,#104554)}
    .hero:after{content:"";position:absolute;inset:0;z-index:-2;background-image:linear-gradient(#99ffff0b 1px,transparent 1px),linear-gradient(90deg,#99ffff0b 1px,transparent 1px);background-size:22px 22px}
    .hero img{position:absolute;right:0;top:50%;transform:translateY(-50%);z-index:-1;width:540px}
    .brand{font:900 clamp(48px,6vw,86px)/1 Arial,sans-serif;letter-spacing:-.065em;margin:6px 0 10px;color:#c3fa61}
    .eyebrow,.tag{font:700 12px/1.4 Consolas,monospace;letter-spacing:.15em;text-transform:uppercase}
    .eyebrow{color:#a2dedb}.tag{color:#06756b}
    .roster{display:flex;flex-wrap:wrap;gap:8px 22px;background:#0a2435ed;border-top:1px solid #40707b;padding:14px 34px;margin:20px -34px -26px;align-items:center}
    .roster b{font:700 12px Consolas,monospace;letter-spacing:.11em;color:#c3fa61}
    .roster span{font-size:15px;color:#fff;font-weight:600}
    @media(max-width:650px){.roster{margin:16px -20px -20px;padding:14px 20px;display:grid;gap:5px}.roster span{font-size:14px}}
    .subtitle{font-size:16px;color:#e0efef}
    [data-testid=stRadio] [role=radiogroup]{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;background:white;border:1px solid #dce5e8;padding:5px;border-radius:14px}
    [data-testid=stRadio] label[data-baseweb=radio]{justify-content:center;padding:10px 2px;margin:0;border-radius:10px}
    [data-testid=stRadio] label[data-baseweb=radio]>div:first-child{position:absolute;opacity:0}
    [data-testid=stRadio] label:hover{background:#eef7f5}
    [data-testid=stRadio] label:has(input:checked){background:#103544}
    [data-testid=stRadio] label:has(input:checked) p{color:#fff}
    [data-testid=stRadio] label:focus-within{outline:2px solid #008d84}
    [data-testid=stRadio] p{font-weight:600}
    h2,h3{letter-spacing:-.04em;padding-top:.2rem!important}
    [data-testid=stMetric]{background:#fff;border:1px solid #dce5e8;border-radius:15px;padding:15px 18px;box-shadow:0 3px 7px #12353b04}
    [data-testid=stMetricLabel] p{font-size:14px;color:#506572;font-weight:600}
    [data-testid=stMetricValue]{font-weight:700;letter-spacing:-.045em;font-size:clamp(21px,2.3vw,34px)}
    [data-testid=stHorizontalBlock]>div:first-child [data-testid=stMetric]{background:#103544;border-color:#103544}
    [data-testid=stHorizontalBlock]>div:first-child [data-testid=stMetric] *{color:#fff}
    [data-testid=stHorizontalBlock]>div:first-child [data-testid=stMetricValue] div{color:#c3fa61}
    .sitelist{display:grid;grid-template-columns:repeat(8,1fr);gap:18px;margin-top:12px}
    .sitebar{font-size:13px;color:#566e78}.sitebar b{float:right;color:#102f3c}
    .track{height:7px;background:#e4eeef;border-radius:5px;margin-top:7px;overflow:hidden}
    .track div{height:100%;background:#078880;border-radius:5px}
    .panel{background:white;padding:18px 22px;border:1px solid #dce5e8;border-radius:15px}
    .panel strong{font-size:17px}.panel small{color:#4d6672}
    [data-testid=stDownloadButton] button{background:#103544;color:white;border-radius:10px}
    /* Custom surfaces stay light even when Streamlit switches to dark mode. */
    .panel,.panel strong,[data-testid=stRadio] label[data-baseweb=radio] p,
    [data-testid=stMetricValue],[data-testid=stMetricValue] div{color:#102f3c}
    [data-testid=stRadio] label[data-baseweb=radio]:has(input:checked) p{color:#fff}
    [data-testid=stMetricLabel] p,.sitebar,.panel small{color:#354f5b}
    [data-testid=stCaptionContainer],[data-testid=stCaptionContainer] p{
        color:var(--text-color);opacity:1;font-size:14px;line-height:1.55}
    [data-testid=stDownloadButton] button p{color:white}
    [data-testid=stDownloadButton] button:hover{background:#075c59}
    [data-testid=stDownloadButton] button:focus-visible{outline:3px solid #108c82}
    @media(max-width:900px){.hero img{right:-125px;opacity:.28}.sitelist{grid-template-columns:repeat(4,1fr)}}
    @media(max-width:650px){.hero{padding:20px}.hero img{opacity:.2}.subtitle{font-size:13px}.eyebrow{font-size:10px}
    [data-testid=stRadio] [role=radiogroup]{grid-template-columns:1fr 1fr}
    [data-testid=stHorizontalBlock]:has([data-testid=stMetric]){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
    [data-testid=stHorizontalBlock]:has([data-testid=stMetric])>div{width:100%;min-width:0}
    [data-testid=stMetric]{padding:12px 9px}.sitebar b{float:none;display:block}}
    </style><div class="hero"><img alt="" src="data:image/svg+xml;base64,"""+art+""""><div class="eyebrow">Team &nbsp; / &nbsp; Manufacturing reliability</div><div class="brand">HUB-B12</div><div class="subtitle">Shiftwatch &nbsp; / &nbsp; 24-hour inspection planning &nbsp; / &nbsp; Simulation</div><div class="roster"><b>TEAM MEMBERS</b><span>Bandi Ashok</span><span>Goriparthi Pavithra Durga</span><span>Sanapalli Vikas</span><span>Guthi Vignesh Babu</span></div></div>""")

def distribution(batch):
    counts=batch.groupby('plant').inspect.sum().sort_index()
    bars=''.join(f'<div class="sitebar">{escape(site)} <b>{int(n)}</b><div class="track"><div style="width:{100*n/max(counts.max(),1):.2f}%"></div></div></div>' for site,n in counts.items())
    st.html(f'<div class="panel"><strong>Inspections by plant</strong> &nbsp; <small>All sites, before filters</small><div class="sitelist">{bars}</div></div>')
