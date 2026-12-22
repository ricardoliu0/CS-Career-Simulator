"""Resolve original seats only for the annual reference comparison."""
import csv
from pathlib import Path
with Path(__file__).with_name('top_aliases_v13.csv').open(encoding='utf8') as f:
    seats={(int(r['roster_year']),r['roster_key'],r['nickname']):r['pid'] for r in csv.DictReader(f)}

def replaced_id(row):
    pid=str(row['replaced_id'])
    if pid.isdigit():return pid
    return seats.get((int(row['roster_year']),row['roster_key'],row['replaced_name'].casefold()))

def exclude_id(row,annual_ids):
    """annual_ids contains (year, string ID) pairs. Never exclude by nickname."""
    pid=replaced_id(row)
    return pid if pid and (int(row['year']),pid) in annual_ids else None
