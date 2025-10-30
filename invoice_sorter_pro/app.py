import streamlit as st, pandas as pd, os, json, hashlib
from db import init_db, ensure_migrations, upsert_invoice, list_invoices, update_invoice, delete_invoice
from parser_logic import parse_invoice
from utils import ensure_dirs, load_mappings, save_mappings, normalize_supplier, compute_ht_tva_ttc, add_period_cols
ensure_dirs(); init_db(); ensure_migrations()
st.set_page_config(page_title='ProBlast Invoice Sorter', layout='wide')
st.markdown('<h3>ProBlast — Tri factures par fournisseur</h3>', unsafe_allow_html=True)
tabs = st.tabs(['📥 Import','📚 Base factures','📊 Rapports','🧭 Mapping','⚙️ Utilitaires'])
with tabs[0]:
    uploads=st.file_uploader('PDF/JPG/PNG', type=['pdf','jpg','jpeg','png'], accept_multiple_files=True)
    m=load_mappings()
    if uploads:
        for uf in uploads:
            b=uf.read(); fhash=hashlib.sha1(b).hexdigest(); p=parse_invoice(b, uf.name); n=normalize_supplier(p['supplier'], m)
            row={'file_name':uf.name,'file_hash':fhash,'supplier':p['supplier'],'normalized_supplier':n,'invoice_date':p['invoice_date'],'currency':p['currency'],'total_amount':p['total_amount'],'vat_amount':p['vat_amount'],'notes':''}
            upsert_invoice(row); open(os.path.join('uploads', uf.name),'wb').write(b)
        st.success(f'{len(uploads)} fichier(s) importé(s).')
with tabs[1]:
    data=pd.DataFrame(list_invoices())
    if data.empty: st.info('Aucune facture.')
    else:
        sup=['(Tous)']+sorted([s for s in data['normalized_supplier'].dropna().unique().tolist()])
        ch=st.selectbox('Fournisseur', sup)
        df=data.copy();
        if ch!='(Tous)': df=df[df['normalized_supplier']==ch]
        st.dataframe(df[['id','file_name','supplier','normalized_supplier','invoice_date','currency','total_amount','vat_amount','created_at']], use_container_width=True)
        st.markdown('#### Export journal TVA')
        df['HT'],df['TVA'],df['TTC']=zip(*df.apply(lambda r: compute_ht_tva_ttc(r), axis=1))
        df['Date']=df['invoice_date']; df['Fournisseur']=df['normalized_supplier'].fillna(df['supplier']).str.upper(); df['Devise']=df['currency'].fillna('EUR'); df['Description']=df['file_name']
        cols=['Date','Fournisseur','Description','Devise','HT','TVA','TTC']; j=df[cols].sort_values(['Date','Fournisseur'])
        if st.button('Exporter CSV'):
            p=os.path.join('exports','journal_achats.csv'); j.to_csv(p, index=False, encoding='utf-8-sig'); st.download_button('Télécharger CSV', open(p,'rb'), file_name='journal_achats.csv')
with tabs[2]:
    data=pd.DataFrame(list_invoices())
    if data.empty: st.info('Aucune donnée.');
    else:
        data['normalized_supplier']=data['normalized_supplier'].fillna(data['supplier']); data=add_period_cols(data)
        data['HT'],data['TVA'],data['TTC']=zip(*data.apply(lambda r: compute_ht_tva_ttc(r), axis=1))
        bym=data.groupby(['period'])[['HT','TVA','TTC']].sum().reset_index(); st.dataframe(bym, use_container_width=True)
with tabs[3]:
    m=load_mappings(); txt=st.text_area('Règles JSON', value=json.dumps(m, ensure_ascii=False, indent=2), height=220)
    if st.button('Enregistrer'):
        try:
            obj=json.loads(txt); save_mappings(obj); st.success('OK')
        except Exception as e:
            st.error(f'JSON invalide: {e}')
with tabs[4]:
    st.markdown('- uploads/ : fichiers importés\n- exports/ : vos exports\n- data/invoices.db : base SQLite')
