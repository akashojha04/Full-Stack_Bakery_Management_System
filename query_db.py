import sqlite3, os
DB='bakery.db'
print('DB exists' if os.path.exists(DB) else 'DB missing')
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
for r in conn.execute('SELECT id,name,category,image FROM menu_items').fetchall():
    print(r['id'], r['name'], r['category'], r['image'])
conn.close()