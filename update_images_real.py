import sqlite3
conn = sqlite3.connect('bakery.db')
cur = conn.cursor()
real_images={
    'Chocolate Cake':'https://images.unsplash.com/photo-1605460375648-278bcbd579a6?auto=format&fit=crop&w=400&q=80',
    'Strawberry Tart':'https://images.unsplash.com/photo-1499636136210-6f4ee915583e?auto=format&fit=crop&w=400&q=80',
    'Croissant':'https://images.unsplash.com/photo-1551277138-ba8074f52a65?auto=format&fit=crop&w=400&q=80',
    'Margherita Pizza':'https://images.unsplash.com/photo-1548365328-2d5e07eeed31?auto=format&fit=crop&w=400&q=80',
    'Grilled Chicken Salad':'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=400&q=80',
    'Latte':'https://images.unsplash.com/photo-1587574293341-2e2ae39d7a9a?auto=format&fit=crop&w=400&q=80',
    'Iced Tea':'https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=400&q=80'
}
for name,img in real_images.items():
    cur.execute('UPDATE menu_items SET image = ? WHERE name = ?', (img,name))
conn.commit()
cur.close()
conn.close()
print('done')