from pathlib import Path
s=Path('build_notes/report.py').read_text(encoding='utf-8-sig')
s=s[:s.index("title('How we chose")]+"""title('Baseline models and final model selection')
h('7. Establish two simple baselines')
p('We trained through 5 February 2026. The stop-risk baseline assigned every observation the training stop rate and broke ties by record ID. The downtime baseline predicted the training mean hours for every observation.')
h('8. Compare six stop-risk models on 6–13 February')
p('Sensor-only benchmark. We trained a HistGradientBoostingClassifier on five current readings. Four more versions added history, image features, note indicators or all three.')
p('Deep learning alternative. The MLPClassifier used three hidden layers of 32, 16 and 8 units. We filled sensor gaps with training means, flagged missing values and standardized the inputs for this network.')
"""+s[s.index("rows=[['Inputs"):]
s=s.replace("'Sensors':'Sensors only'","'Sensors':'Sensors (benchmark)'").replace("'Combined':'All inputs'","'Combined':'All inputs (final)'")
s=s[:s.index("p('Lower cost")]+"""p('The first five rows use boosted trees. Lower cost and higher average precision are better. Batch time covers all validation observations on this computer.')
p('Final stop-risk model. The combined HistGradientBoostingClassifier had the lowest validation cost. It saved 3,970 units (0.26%) over the sensor-only benchmark. The neural network scored fastest but incurred the highest cost.')
h('9. Final downtime model')
p('We trained a HistGradientBoostingRegressor using the same combined inputs and included zero-hour outcomes. The 90th percentile of absolute validation errors set a prediction band around each forecast, bounded by 0 and 24 hours.')
d.add_page_break()
"""+s[s.index("title('How the queue"):]
s=s.replace("h('11. Review the held-out results')","h('11. Test results from 14 February to 5 March 2026')").replace("The constant-risk baseline used the training stop rate and ID order for ties. The downtime baseline used training mean hours.","The final queue cost 194,580 fewer units (9.7%) than the constant-risk baseline. Mean absolute error fell by 0.08 hours.").replace('HUB-B12_Process.docx','HUB-B12_Process_Updated.docx')
s=s.replace("p=d.add_paragraph","""def p(text):
    para=d.add_paragraph()
    for lead in ['Sensor-only benchmark.','Deep learning alternative.','Final stop-risk model.']:
        if text.startswith(lead):
            para.add_run(lead).bold=True
            text=text[len(lead):]
    para.add_run(text)
    return para""")
Path('build_notes/models_report.py').write_text(s,encoding='utf8')
