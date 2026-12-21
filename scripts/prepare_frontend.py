"""Build deterministic, explicitly synthetic demo data and a map from the bundled GeoJSON."""
from pathlib import Path
from datetime import date, timedelta
import json, math
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'frontend' / 'assets'
OUT.mkdir(parents=True, exist_ok=True)
geo = json.loads((ROOT / 'data/geo/brazil_states.geojson').read_text())

def distance(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy))) if dx or dy else 0
    return math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)

def simplify(points, tolerance=.045):
    if len(points) <= 2: return points
    index = max(range(1, len(points)-1), key=lambda i: distance(points[i], points[0], points[-1]))
    if distance(points[index], points[0], points[-1]) <= tolerance: return [points[0], points[-1]]
    return simplify(points[:index+1], tolerance)[:-1] + simplify(points[index:], tolerance)

paths = []
for feature in geo['features']:
    geometry=feature['geometry']
    polys = geometry['coordinates'] if geometry['type']=='MultiPolygon' else [geometry['coordinates']]
    pieces=[]
    for poly in polys:
        for ring in poly:
            reduced=simplify(ring)
            pieces.append('M'+'L'.join(f'{(p[0]+74)*13:.1f},{(6-p[1])*13:.1f}' for p in reduced)+'Z')
    paths.append({'uf':feature['properties']['sigla'], 'name':feature['properties']['name'], 'd':''.join(pieces)})
(OUT/'map.json').write_text(json.dumps(paths, ensure_ascii=False, separators=(',', ':')))

regions={
'Norte':'AC AP AM PA RO RR TO', 'Nordeste':'AL BA CE MA PB PE PI RN SE',
'Centro-Oeste':'DF GO MT MS', 'Sudeste':'ES MG RJ SP', 'Sul':'PR RS SC'}
cities={'AC': 'Rio Branco', 'AL': 'Maceió', 'AP': 'Macapá', 'AM': 'Manaus', 'BA': 'Salvador', 'CE': 'Fortaleza', 'DF': 'Brasília', 'ES': 'Vitória', 'GO': 'Goiânia', 'MA': 'São Luís', 'MT': 'Cuiabá', 'MS': 'Campo Grande', 'MG': 'Belo Horizonte', 'PA': 'Belém', 'PB': 'João Pessoa', 'PR': 'Curitiba', 'PE': 'Recife', 'PI': 'Teresina', 'RJ': 'Rio de Janeiro', 'RN': 'Natal', 'RS': 'Porto Alegre', 'RO': 'Porto Velho', 'RR': 'Boa Vista', 'SC': 'Florianópolis', 'SP': 'São Paulo', 'SE': 'Aracaju', 'TO': 'Palmas'}
products=[('Gasolina comum',6.29),('Etanol hidratado',4.39),('Diesel S10',6.15),('Gasolina aditivada',6.49)]
rows=[]
for i, feature in enumerate(sorted(geo['features'], key=lambda f:f['properties']['sigla'])):
    uf=feature['properties']['sigla']; region=next(r for r,ufs in regions.items() if uf in ufs.split())
    for week in range(12):
        day=(date(2026,7,13)+timedelta(weeks=week)).isoformat()
        for pi,(product,base) in enumerate(products):
            for station in range(4):
                price=base + ((i*7)%19-9)*.025 + (week-8)*.012 + (station-1.5)*.06 + math.sin(week+i+pi)*.025
                rows.append([day,uf,region,cities.get(uf,feature['properties']['name']),pi,f'{uf}-{station}',round(price,3),['Ipiranga','Shell','Bandeira branca','Vibra'][station]])
(OUT/'demo.json').write_text(json.dumps({'simulated':True,'products':[{'nome':p,'unidade':'R$/litro'} for p,_ in products], 'rows':rows},ensure_ascii=False,separators=(',',':')))
print(f'Demo: {len(rows)} synthetic observations. Map: {len(paths)} states.')

