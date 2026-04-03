import urllib.request, json, traceback
try:
    r=urllib.request.urlopen('http://127.0.0.1:5000')
    print('root', r.status)
    r2=urllib.request.urlopen('http://127.0.0.1:5000/api/menu')
    print('menu', r2.status)
    d=json.loads(r2.read())
    print('items', len(d.get('items', [])))
    print('categories', d.get('categories'))
except Exception:
    traceback.print_exc()
