from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement as element
from docx.oxml.ns import qn
import csv
d=Document()
sec=d.sections[0]
sec.page_width=Inches(8.5)
sec.page_height=Inches(11)
sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Inches(1)
for name,size in [('Normal',12),('Title',19),('Heading 1',15),('Header',10),('Footer',10)]:
    s=d.styles[name]
    s.font.name='Times New Roman'
    s.font.size=Pt(size)
    s.font.color.rgb=RGBColor(0,0,0)
    for f in s.element.xpath('.//w:rFonts'):
        for key in list(f.attrib):
            if 'theme' in key.lower(): del f.attrib[key]
    for f in s.element.xpath('.//w:pBdr'): f.getparent().remove(f)
    s.paragraph_format.line_spacing=1.1
    s.paragraph_format.space_after=Pt(6)
    s.paragraph_format.space_before=Pt(12 if name=='Heading 1' else 0)
sec.header.paragraphs[0].text='HUB-B12     UC03     Manufacturing equipment reliability'
f=sec.footer.paragraphs[0]
f.alignment=1
field=element('w:fldSimple')
field.set(qn('w:instr'),'PAGE')
f._p.append(field)
def p(text):
    para=d.add_paragraph()
    for lead in ['Sensor-only benchmark.','Deep learning alternative.','Final stop-risk model.']:
        if text.startswith(lead):
            para.add_run(lead).bold=True
            text=text[len(lead):]
    para.add_run(text)
    return para
def h(t):d.add_heading(t,1)
def title(t):d.add_heading(t,0)
def table(rows,widths):
    t=d.add_table(rows=0,cols=len(widths))
    t.autofit=False
    for c,w in zip(t.columns,widths): c.width=Inches(w)
    borders=element('w:tblBorders')
    for name in ['top','bottom','left','right','insideH','insideV']:
        x=element('w:'+name)
        for k,v in [('val','single'),('sz','5'),('color','D9D9D9')]: x.set(qn('w:'+k),v)
        borders.append(x)
    t._tbl.tblPr.append(borders)
    for i,values in enumerate(rows):
        row=t.add_row()
        if not i: row._tr.get_or_add_trPr().append(element('w:tblHeader'))
        for j,(cell,val) in enumerate(zip(row.cells,values)):
            cell.width=Inches(widths[j])
            a=cell.paragraphs[0]
            a.paragraph_format.space_before=Pt(3)
            a.paragraph_format.space_after=Pt(3)
            a.alignment=2 if j else 0
            r=a.add_run(val)
            r.bold=i==0
            if not i:
                x=element('w:shd')
                x.set(qn('w:fill'),'E3EBEF')
                cell._tc.get_or_add_tcPr().append(x)
title('How we prioritized equipment inspections')
p('Team HUB-B12 built a daily inspection queue for a simulated manufacturer. We recommend testing it alongside planners before using it to assign work. The model reduced measured cost, but the daily inspection limit left many stops unflagged.')
h('1. Define the decision')
p('Each morning, the planner can inspect up to 10% of eligible observations across eight plants. For each machine we estimate the chance of an unplanned stop and the expected hours of downtime over the next 24 hours. Both outcomes become available only after the decision.')
h('2. Reconcile the deliveries')
p('We read the 500,000 JSON objects in order, flattened the measurements with pandas and retained the original IDs and timestamps. We compared parsed fields before cleaning. If an ID had conflicting versions, we set all versions aside. Each delivery received one status.')
table([['Delivery status','Count'],['Conflicting ID','5,084'],['Repeated delivery','6,773'],['Unusable timestamp','10,790'],['Plant needs verification','10,906'],['Eligible observation','466,447']],[4.8,1.7])
h('3. Clean measurements and outcomes')
p('We standardized equipment family names and treated nonnumeric entries, 999999 placeholders, negative vibration and loads above 100% as missing. We assumed F01 through F08 were valid sites because the separate business context file was unavailable.')
p('We kept 9,287 eligible observations with unresolved outcomes in the decision pool. We excluded them from fitting and error calculations. A usable label required a binary stop flag consistent with downtime between zero and 24 hours.')
d.add_page_break()
title('What the evidence tells us')
h('4. Check image availability')
p('We checked each inspection patch for eight rows of eight grayscale values between 0 and 255. The counts cover all raw deliveries, including repeats.')
table([['Image status','Deliveries','Share'],['Valid','97,803','19.56%'],['Missing (null)','391,378','78.28%'],['Malformed','10,819','2.16%']],[3,1.8,1.7])
p('NumPy calculated brightness as the mean pixel value and contrast as the standard deviation. For the 80.44% without usable images, we left both features missing. The boosted trees learned where to route missing values. We never created replacement images.')
h('5. Use only information available at decision time')
p('We added the previous temperature, vibration, pressure and load only when the same machine had a reading exactly one day earlier. We encoded six routine operator phrases as yes-or-no indicators. Unrecognized notes could never instruct the system to change its decision.')
h('6. Compare operating groups')
p('We used the top quarter of training vibration readings to define elevated vibration. Among the remaining records, loads of at least 75% counted as high. A missing load or vibration left the record unassigned.')
table([['Training group','Observations','Stop rate'],['Upper vibration','66,571','33.7%'],['High load','34,960','16.2%'],['Typical','164,897','16.3%'],['Unassigned','7,785','20.8%']],[3,1.8,1.7])
p('The elevated vibration group had about twice the typical stop rate. High load alone showed little difference. These associations help planners ask questions about a machine. They do not identify the cause of a stop.')
d.add_page_break()
title('Baseline models and final model selection')
h('7. Establish two simple baselines')
p('We trained through 5 February 2026. The stop-risk baseline assigned every observation the training stop rate and broke ties by record ID. The downtime baseline predicted the training mean hours for every observation.')
h('8. Compare six stop-risk models on 6–13 February')
p('Sensor-only benchmark. We trained a HistGradientBoostingClassifier on five current readings. Four more versions added history, image features, note indicators or all three.')
p('Deep learning alternative. The MLPClassifier used three hidden layers of 32, 16 and 8 units. We filled sensor gaps with training means, flagged missing values and standardized the inputs for this network.')
rows=[['Inputs and model','Cost (units)','Avg. precision','Batch (ms)']]
for r in csv.DictReader(open('validation.csv')):
    name={'Sensors':'Sensors (benchmark)','History':'Sensors + history','Patch':'Sensors + image','Notes':'Sensors + notes','Combined':'All inputs (final)','Deep':'Sensor neural network'}[r['']]
    rows.append([name,format(float(r['cost']),',.0f'),format(float(r['AP']),'.3f'),format(float(r['score_ms']),'.0f')])
table(rows,[2.35,1.4,1.55,1.2])
p('The first five rows use boosted trees. Lower cost and higher average precision are better. Batch time covers all validation observations on this computer.')
p('Final stop-risk model. The combined HistGradientBoostingClassifier had the lowest validation cost. It saved 3,970 units (0.26%) over the sensor-only benchmark. The neural network scored fastest but incurred the highest cost.')
h('9. Final downtime model')
p('We trained a HistGradientBoostingRegressor using the same combined inputs and included zero-hour outcomes. The 90th percentile of absolute validation errors set a prediction band around each forecast, bounded by 0 and 24 hours.')
d.add_page_break()
title('How the queue performed')
h('10. Turn estimates into actions')
p('A missed stop costs 100 units. An inspection costs one unit, with five more for a false alert. For stop probability p, inspection is cheaper when 100p exceeds 1 + 5(1 − p). We ranked observations above 5.71% by risk, broke ties by ID and rounded each day’s 10% limit down.')
h('11. Test results from 14 February to 5 March 2026')
table([['Measure','Result'],['Eligible observations in the final period','98,000'],['Selected for inspection','9,791'],['Known stops missed','17,783'],['Known false alerts','5,555'],['Measured cost versus constant-risk baseline','1,815,866 vs 2,010,446'],['Mean absolute downtime error versus baseline','1.45 h vs 1.53 h'],['Coverage of the nominal 90% band','88.9%']],[4.35,2.15])
p('The final queue cost 194,580 fewer units (9.7%) than the constant-risk baseline. Mean absolute error fell by 0.08 hours. All inspections count toward cost. The 1,996 unresolved test outcomes could add up to 178,225 units to the model’s measured cost.')
p('Average precision was 0.354. The Brier score, the mean squared difference between risk and the binary outcome, was 0.164. The interval missed its coverage target, so planners should allow for larger errors.')
h('12. Use the dashboard in a supervised trial')
p('Start the app with Start.cmd. In Explore data, check evidence gaps. In Daily queue, review a missed stop and a false alert. In Predict action, change one sensor and compare the new rank with the original. The saved queue stays unchanged.')
p('Before deployment, verify plant codes, investigate missing outcomes and compare recommendations with planner judgments on fresh dates. The simulation cannot establish how many failures inspection would prevent.')
d.save('HUB-B12_Process_Updated.docx')
