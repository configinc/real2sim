"""Compare paired, unchanged-command replay summaries without dropping failures."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    scores = [json.loads(f.read_text()) for f in (a.baseline, a.candidate)]
    maps = [{r['id']: r for r in s['rows']} for s in scores]
    assert all(len(m) == 80 and s['completed'] == 80 and not s['errors'] and not s['diagnostic_runs'] for s, m in zip(scores, maps))
    assert maps[0].keys() == maps[1].keys(), 'Episode sets differ'
    rows = [{'id': rid, 'baseline': bool(maps[0][rid]['unlocked']), 'candidate': bool(maps[1][rid]['unlocked'])} for rid in sorted(maps[0])]
    totals = [sum(r[k] for r in rows) for k in ('baseline', 'candidate')]
    out = {'expected': 80, 'baseline_successes': totals[0], 'candidate_successes': totals[1],
           'aggregate_nonregression': totals[1] >= totals[0],
           'gained': [r['id'] for r in rows if r['candidate'] and not r['baseline']],
           'lost': [r['id'] for r in rows if r['baseline'] and not r['candidate']],
           'score_sha256': {k: hashlib.sha256(f.read_bytes()).hexdigest() for k, f in zip(('baseline', 'candidate'), (a.baseline, a.candidate))},
           'rows': rows}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
