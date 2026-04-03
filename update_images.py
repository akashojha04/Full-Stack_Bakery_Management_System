import sqlite3
conn=sqlite3.connect('bakery.db')
cur=conn.cursor()
for category,image in [('Cakes','/static/images/cake.svg'),('Pastries','/static/images/pastry.svg'),('Meals','/static/images/meal.svg'),('Beverages','/static/images/drink.svg')]:
    cur.execute('UPDATE menu_items SET image = ? WHERE category=?', (image, category))
conn.commit()
cur.close()
conn.close()
print('update complete')