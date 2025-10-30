import io, re
from dateutil.parser import parse as date_parse
import pdfplumber
from PIL import Image
import pytesseract
CURRENCY_RE=r'(EUR|EURO|€|RON|USD|GBP)'
AMOUNT_RE=r'(?P<sym>€|EUR|EURO|RON|USD|GBP)?\s*(?P<num>\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)'
VAT_RE=r'(TVA|VAT|BTW)\s*(?P<vat>\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)'
def extract_text(b,f):
    name=f.lower(); txt=''
    if name.endswith('.pdf'):
        try:
            with pdfplumber.open(io.BytesIO(b)) as pdf:
                for p in pdf.pages: txt+=p.extract_text() or ''
        except Exception: txt=''
    if not txt:
        try:
            im=Image.open(io.BytesIO(b)); txt=pytesseract.image_to_string(im, lang='eng+fra+ron+deu+nld')
        except Exception: txt=''
    return txt
def _to_float(s):
    if s is None: return None
    s=str(s).strip()
    if s.count(',')>0 and s.count('.')>0:
        if s.rfind(',')>s.rfind('.'): s=s.replace('.','').replace(',', '.')
        else: s=s.replace(',', '')
    else: s=s.replace(',', '.')
    try: return float(s)
    except: return None
def guess_supplier(text):
    head='\n'.join(text.splitlines()[:30]).strip()
    for L in head.splitlines():
        l=L.strip()
        if len(l)>2 and not re.search(r'\d{2}/\d{2}/\d{4}', l):
            if re.search(r'(srl|s\.a\.|sa|bv|gmbh|spa|sprl|srl-d|sas|sasu|société|company|entreprise)', l, re.I):
                return l[:120]
    m=re.search(r'(BE|FR|RO|DE|NL)\s*0?\d{8,12}', head, re.I)
    if m: return 'Fournisseur '+m.group(0)
    return 'Inconnu'
def guess_amounts(text):
    import re; vat=None; m=re.search(VAT_RE, text, re.I)
    if m: vat=_to_float(m.group('vat'))
    total=None
    for lab in ['TOTAL TTC','TTC','TOTAL À PAYER','TOTAL A PAYER','TOTAL','AMOUNT DUE','NET A PAYER','NET À PAYER']:
        patt=r'%s[^0-9]{0,15}%s'%(lab, AMOUNT_RE); m=re.search(patt, text, re.I)
        if m: total=_to_float(m.group('num')); break
    if total is None:
        amounts=re.findall(AMOUNT_RE, text)
        if amounts: total=_to_float(amounts[-1][1])
    cur=None; m=re.search(CURRENCY_RE, text, re.I)
    if m: cur=m.group(1).upper().replace('EURO','EUR').replace('€','EUR')
    return cur or 'EUR', total, vat
def guess_date(text):
    head='\n'.join(text.splitlines()[:60])
    c=re.findall(r'\b(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})\b', head); c+=re.findall(r'\b(20\d{2}-\d{2}-\d{2})\b', head)
    parsed=[]
    for d in c:
        try: from dateutil.parser import parse as P; parsed.append(P(d, dayfirst=True))
        except: pass
    if parsed:
        parsed.sort(); return parsed[0].date().isoformat()
    for line in head.splitlines():
        if 'date' in line.lower():
            try:
                from dateutil.parser import parse as P; return P(line, dayfirst=True).date().isoformat()
            except: continue
    return None
def parse_invoice(b, name):
    text=extract_text(b, name)
    cur,total,vat=guess_amounts(text if text else '')
    inv_date=guess_date(text if text else '')
    supplier=guess_supplier(text) if text else 'Inconnu'
    return {'supplier':supplier,'invoice_date':inv_date,'currency':cur,'total_amount':total,'vat_amount':vat,'raw_text':text}
