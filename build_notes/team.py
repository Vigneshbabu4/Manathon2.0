from pathlib import Path
from docx import Document
names=['Bandi Ashok','Goriparthi Pavithra Durga','Sanapalli Vikas','Guthi Vignesh Babu']
p=Path('design.py')
s=p.read_text(encoding='utf8')
if '.roster{' not in s:
    s=s.replace('    .subtitle{','''    .roster{display:flex;flex-wrap:wrap;gap:8px 22px;background:#0a2435ed;border-top:1px solid #40707b;padding:14px 34px;margin:20px -34px -26px;align-items:center}
    .roster b{font:700 12px Consolas,monospace;letter-spacing:.11em;color:#c3fa61}
    .roster span{font-size:15px;color:#fff;font-weight:600}
    @media(max-width:650px){.roster{margin:16px -20px -20px;padding:14px 20px;display:grid;gap:5px}.roster span{font-size:14px}}
    .subtitle{''')
    s=s.replace('Simulation</div></div>', 'Simulation</div><div class="roster"><b>TEAM MEMBERS</b>'+''.join('<span>'+n+'</span>' for n in names)+'</div></div>')
    assert all(n in s for n in names)
    p.write_text(s,encoding='utf8')
p=Path('README.md')
s=p.read_text(encoding='utf-8-sig')
if names[0] not in s:
    title,body=s.split('\n',1)
    p.write_text(title+'\n\n## HUB-B12 team members\n\n'+''.join('- '+n+'\n' for n in names)+'\n## Run the dashboard\n'+body,encoding='utf8')
book=Path('HUB-B12_Process_Updated.docx')
d=Document(book)
if names[0] not in '\n'.join(p.text for p in d.paragraphs):
    first=d.paragraphs[1]
    first.insert_paragraph_before('HUB-B12 team members',style='Heading 1')
    first.insert_paragraph_before(', '.join(names[:3])+' and '+names[3])
    d.save('build_notes/team.docx')
    Path('build_notes/team.docx').replace(book)
for source in (Path('README.md').read_text(), Path('design.py').read_text(encoding='utf8'),' '.join(p.text for p in Document(book).paragraphs)):
    assert all(n in source for n in names)
print('Verified all four names in all three files')
