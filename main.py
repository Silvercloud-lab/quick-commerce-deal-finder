from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
from typing import Optional
import sqlite3, os

DB = os.getenv('QCDF_DB', 'qcdf.sqlite3')
app = FastAPI(title='QCDF API', version='0.1.0')

class ProductIn(BaseModel):
    pin_code: str = Field(pattern=r'^\d{6}$')
    platform: str
    external_id: str
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    mrp: float = Field(gt=0)
    selling_price: float = Field(ge=0)
    in_stock: bool = True
    product_url: Optional[str] = None


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

@app.on_event('startup')
def init_db():
    with db() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS price_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pin_code TEXT NOT NULL, platform TEXT NOT NULL, external_id TEXT NOT NULL,
            name TEXT NOT NULL, brand TEXT, category TEXT, mrp REAL NOT NULL,
            selling_price REAL NOT NULL, in_stock INTEGER NOT NULL DEFAULT 1,
            product_url TEXT, captured_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )''')
        con.execute('CREATE INDEX IF NOT EXISTS idx_pin_capture ON price_snapshots(pin_code, captured_at)')

@app.get('/', response_class=HTMLResponse)
def home():
    return HTMLResponse(open('static/index.html', encoding='utf-8').read())

@app.get('/manifest.webmanifest')
def manifest():
    return FileResponse('static/manifest.webmanifest', media_type='application/manifest+json')

@app.get('/sw.js')
def service_worker():
    return FileResponse('static/sw.js', media_type='application/javascript', headers={'Cache-Control':'no-cache'})

@app.get('/icons/{name}')
def app_icon(name: str):
    if name not in {'icon-192.png','icon-512.png','icon-maskable-512.png'}:
        return {'error':'not found'}
    return FileResponse(f'static/icons/{name}')

@app.get('/api/health')
def health():
    return {'status': 'ok', 'data_mode': 'manual/demo until authorised platform feeds are configured'}

@app.post('/api/products')
def add_product(p: ProductIn):
    if p.platform.lower() not in {'blinkit', 'zepto'}:
        return {'error': 'platform must be Blinkit or Zepto'}
    if p.selling_price > p.mrp:
        return {'error': 'selling_price cannot exceed MRP in this MVP'}
    with db() as con:
        con.execute('''INSERT INTO price_snapshots
        (pin_code,platform,external_id,name,brand,category,mrp,selling_price,in_stock,product_url)
        VALUES (?,?,?,?,?,?,?,?,?,?)''', (p.pin_code,p.platform,p.external_id,p.name,p.brand,p.category,p.mrp,p.selling_price,int(p.in_stock),p.product_url))
    return {'saved': True}

@app.get('/api/deals')
def deals(pin: str = Query('226011', pattern=r'^\d{6}$'), min_discount: float = 50,
          platform: str = 'Both', category: str = 'All', sort: str = 'discount', q: str = ''):
    sql = '''SELECT *, ROUND((mrp-selling_price)*100.0/mrp, 2) AS discount_pct,
             ROUND(mrp-selling_price, 2) AS savings
             FROM price_snapshots WHERE pin_code=? AND in_stock=1'''
    args = [pin]
    if platform != 'Both': sql += ' AND lower(platform)=lower(?)'; args.append(platform)
    if category != 'All': sql += ' AND lower(category)=lower(?)'; args.append(category)
    if q: sql += ' AND (lower(name) LIKE ? OR lower(brand) LIKE ?)'; args += [f'%{q.lower()}%', f'%{q.lower()}%']
    sql += ' HAVING discount_pct >= ?'; args.append(min_discount)
    order = {'discount':'discount_pct DESC, savings DESC','savings':'savings DESC','price':'selling_price ASC'}.get(sort, 'discount_pct DESC')
    sql += f' ORDER BY {order} LIMIT 500'
    with db() as con: rows = [dict(r) for r in con.execute(sql, args).fetchall()]
    return {'pin_code': pin, 'count': len(rows), 'deals': rows, 'live_feed_connected': False}

@app.get('/api/locations')
def locations():
    return [{'pin_code':'226011','label':'Lucknow, Uttar Pradesh','status':'configured'},
            {'pin_code':'390001','label':'Vadodara, Gujarat','status':'example'}]
