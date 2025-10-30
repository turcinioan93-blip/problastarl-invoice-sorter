import os, json, re, pandas as pd
def ensure_dirs():
    os.makedirs('data', exist_ok=True); os.makedirs('uploads', exist_ok=True); os.makedirs('exports', exist_ok=True)
def load_mappings():
    p='mappings.json'
    if not os.path.exists(p):
        with open(p,'w',encoding='utf-8') as f:
            json.dump({'rules':[{'name':'BRICO','match':['brico','maxeda']},{'name':'PROXIMUS','match':['proximus','skynet.be']}]}, f, ensure_ascii=False, indent=2)
    with open(p,'r',encoding='utf-8') as f: return json.load(f)
def save_mappings(o):
    with open('mappings.json','w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False,indent=2)
def normalize_supplier(raw,m):
    if not raw: return 'INCONNU'
    r=str(raw).lower()
    for rule in m.get('rules',[]):
        for mk in rule.get('match',[]):
            if mk and mk.lower() in r: return rule.get('name',raw).upper()
    cleaned=re.sub(r'[^a-zA-Z0-9 \-_.@]',' ',raw).strip(); return cleaned.upper()[:120]
def compute_ht_tva_ttc(row):
    ttc=row.get('total_amount'); tva=row.get('vat_amount'); ht=None
    if ttc is not None and tva is not None: ht=ttc-tva
    return ht,tva,ttc
def add_period_cols(df):
    df['invoice_date']=pd.to_datetime(df['invoice_date'], errors='coerce'); df['period']=df['invoice_date'].dt.to_period('M').astype(str); return df
