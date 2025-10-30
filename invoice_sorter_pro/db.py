import sqlite3, os
DB_PATH=os.path.join('data','invoices.db'); os.makedirs('data', exist_ok=True)
def get_conn():
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; return c
def init_db():
    c=get_conn(); cu=c.cursor(); cu.execute('''CREATE TABLE IF NOT EXISTS invoices (id INTEGER PRIMARY KEY AUTOINCREMENT,file_name TEXT,file_hash TEXT UNIQUE,supplier TEXT,normalized_supplier TEXT,invoice_date TEXT,currency TEXT,total_amount REAL,vat_amount REAL,notes TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)'''); c.commit(); c.close()
def ensure_migrations():
    c=get_conn(); cu=c.cursor(); cu.execute('PRAGMA table_info(invoices)'); cols=[r['name'] for r in cu.fetchall()];
    if 'normalized_supplier' not in cols: cu.execute('ALTER TABLE invoices ADD COLUMN normalized_supplier TEXT'); c.commit(); c.close()
def upsert_invoice(row):
    c=get_conn(); cu=c.cursor(); cu.execute('SELECT id FROM invoices WHERE file_hash=?',(row['file_hash'],)); e=cu.fetchone();
    if e:
        sets=', '.join([f"{k}=?" for k in row.keys() if k!='file_hash']); vals=[row[k] for k in row.keys() if k!='file_hash']; vals.append(row['file_hash']);
        cu.execute(f"UPDATE invoices SET {sets} WHERE file_hash=?", vals); c.commit(); c.close(); return e['id']
    keys=', '.join(row.keys()); qs=', '.join(['?']*len(row)); vals=[row[k] for k in row.keys()];
    cu.execute(f"INSERT INTO invoices ({keys}) VALUES ({qs})", vals); c.commit(); rid=cu.execute('SELECT last_insert_rowid() AS id').fetchone()['id']; c.close(); return rid
def list_invoices():
    c=get_conn(); rows=[dict(r) for r in c.execute('SELECT * FROM invoices ORDER BY normalized_supplier,supplier,invoice_date DESC,id DESC')]; c.close(); return rows
def update_invoice(id_,u):
    c=get_conn(); cu=c.cursor(); sets=', '.join([f"{k}=?" for k in u.keys()]); vals=[u[k] for k in u.keys()]; vals.append(id_);
    cu.execute(f"UPDATE invoices SET {sets} WHERE id=?", vals); c.commit(); c.close()
def delete_invoice(id_):
    c=get_conn(); cu=c.cursor(); cu.execute('DELETE FROM invoices WHERE id=?',(id_,)); c.commit(); c.close()
