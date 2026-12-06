import csv, json

with open('validation/m2_sheet_blind.csv', encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))

print('n =', len(rows))
print('cols =', list(rows[0].keys()))
out = []
for r in rows:
    out.append({'id': r['id'], 'q': r['question'], 'r': r['reply']})
with open('validation/_coder3_rows.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print('ids:', [r['id'] for r in rows])
# check for empty replies / dup ids
print('empty replies:', [r['id'] for r in rows if not r['reply'].strip()])
