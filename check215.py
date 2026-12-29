from pathlib import Path
files="""roles240.py feedback228.py changelog.json custom223.py tools223.js review203.py top_aliases_v13.csv web_v21.py play_v20.py cloud215.html top_identity_v13.py calendar_v4.csv invites_v4.csv event_rules_v4.csv top_lines_v17.csv
major_rates_v2.csv igl_awards.csv major_v1.sqlite major_final_v3.sqlite major_maps_v4.sqlite
transfer_market_v1.sqlite cs_data/country_weights.csv cs_data/annual_2016_2026/annual.sqlite
cs_data/annual_2016_2026/annual_pool.csv""".split()
missing=[]
for name in files:
    p=Path(name)
    if not p.is_file() or not p.stat().st_size:missing.append(name)
    elif name.endswith('.sqlite'):
        with p.open('rb') as f:
            if f.read(16)!=b'SQLite format 3\0':missing.append(name)
if missing:raise SystemExit('Missing or invalid files: '+', '.join(missing))
print('V24.0 data files OK')
