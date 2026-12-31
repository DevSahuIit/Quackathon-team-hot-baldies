"""Makes tripbill/world.json: every airport with scheduled flights, and every country with its currency and capital.
python3 tools/make_world.py airports.csv countryInfo.txt PA.NUS.PPP.json PA.NUS.FCRF.json
Airports: OurAirports (public domain). Countries: GeoNames (CC BY 4.0). Price level: World Bank (CC BY 4.0), purchasing power rate divided by exchange rate, United States = 1."""
import csv, json, sys
from pathlib import Path
air = [[a['iata_code'], a['name'], a['municipality'], a['iso_country'], round(float(a['latitude_deg']), 3), round(float(a['longitude_deg']), 3), a['type'][0].upper(), a['keywords']]
       for a in csv.DictReader(open(sys.argv[1], encoding='utf-8')) if a['scheduled_service'] == 'yes' and len(a['iata_code']) == 3 and a['type'].endswith('airport')]
def bank(file):
    out = {}
    for x in json.load(open(file))[1]:
        if x['value']: out.setdefault(x['country']['id'], {})[x['date']] = x['value']
    return out


ppp, rate = bank(sys.argv[3]), bank(sys.argv[4])


def level(c):
    year = max(set(ppp.get(c, {})) & set(rate.get(c, {})), default=None)
    return [round(ppp[c][year] / rate[c][year], 3), int(year)] if year else [None, None]


land = {c[0]: [c[4], c[10], c[5], *level(c[0])] for c in (l.rstrip('\n').split('\t') for l in open(sys.argv[2], encoding='utf-8') if l[0] != '#')}
out = Path(__file__).parent.parent / 'tripbill' / 'world.json'
out.write_text(json.dumps(dict(airports=sorted(air), countries=land), ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(len(air), 'airports', len(land), 'countries', out.stat().st_size, 'bytes')
