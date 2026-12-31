"""Makes tripbill/cities.json.gz: every city above 15,000 people, the other names of those above 100,000, and the regions of every country.
python3 tools/make_cities.py cities15000.txt admin1CodesASCII.txt        Source: GeoNames, CC BY 4.0, https://download.geonames.org/export/dump/"""
import gzip, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from tripbill.world import plain
region = {f[0]: f[1] for f in (l.rstrip('\n').split('\t') for l in open(sys.argv[2], encoding='utf-8'))}
out = []
for l in open(sys.argv[1], encoding='utf-8'):
    f = l.rstrip('\n').split('\t')
    if f[7] == 'PPLX': continue  # a part of a city
    names, people = {plain(f[1]), plain(f[2])}, int(f[14])
    other = sorted({plain(a) for a in f[3].split(',') if a.isascii() and len(a) > 3 and not a.isupper()} - names - {''}) if people >= 100000 else []
    out.append([f[1], f[8], region.get(f'{f[8]}.{f[10]}', ''), round(float(f[4]), 3), round(float(f[5]), 3), people, f[7], other])
file = Path(__file__).parent.parent / 'tripbill' / 'cities.json.gz'
file.write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
print(len(out), 'cities', file.stat().st_size, 'bytes')
