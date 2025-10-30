import os, sys
from pathlib import Path
from streamlit.web import bootstrap
b=Path(getattr(sys,'_MEIPASS', Path(__file__).parent)); a=b/'invoice_sorter_pro'
os.chdir(a)
for d in ['data','uploads','exports']:
    os.makedirs(d, exist_ok=True)
bootstrap.run(str(a/'app.py'), '', [], flag_options={})
