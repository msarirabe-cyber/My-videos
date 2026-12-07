"""markdown table of the every-frame scans (../work/scan/scan_N.json)"""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
rows = ['| Shot | Frames checked | Failures | Failure types | Intended (logged) |', '|---|---|---|---|---|']
tot = 0
for s in '1234567':
    R = json.load(open(f'{H}/../work/scan/scan_{s}.json'))
    n = sum(R['summary'].values()); tot += n
    ft = ', '.join(f'{k} x{v}' for k, v in R['summary'].items()) or '-'
    it = '; '.join(f"{k} x{len(v['frames'] if isinstance(v, dict) else v[1] if isinstance(v[1], list) else [])}" for k, v in R['intended'].items()) or '-'
    rows.append(f"| {s} | {R['n'] if 'n' in R else len(R['frames'])} | {n} | {ft} | {it} |")
print('\n'.join(rows)); print(f'\nTOTAL failures: {tot}')
