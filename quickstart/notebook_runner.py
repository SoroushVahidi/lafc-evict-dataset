import json
from pathlib import Path
n=json.loads(Path('quickstart.ipynb').read_text());scope={'__name__':'__main__'}
for cell in n['cells']:
 if cell['cell_type']=='code':exec(compile(''.join(cell['source']),'quickstart.ipynb','exec'),scope)
