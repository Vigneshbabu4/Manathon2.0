import nbformat as nb
from pathlib import Path
from nbclient import NotebookClient
book = nb.v4.new_notebook()
book.metadata.kernelspec = dict(name="python3",display_name="Python 3",language="python")
for name in ['first','study']:
    for chunk in Path(name+'.py').read_text(encoding='utf-8-sig').split('# %%'):
        chunk = chunk.strip()
        if chunk.startswith('#'):
            book.cells.append(nb.v4.new_markdown_cell(chunk.replace('\n# ','\n')))
        elif chunk:
            book.cells.append(nb.v4.new_code_cell(chunk))
nb.write(book,'Reliability.ipynb')
try:
    NotebookClient(book,timeout=900).execute()
finally:
    nb.write(book,'Reliability.ipynb')
