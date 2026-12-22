#!/usr/bin/env python3
"""The evidence record: why each design value is accepted, checked against the live study.

    python3 evidence/evidence.py check evidence/<study>.json            every value, its verdict and what is missing
    python3 evidence/evidence.py walk  evidence/<study>.json --step 1   one design step with its arguments, for the review
    python3 evidence/evidence.py walk  evidence/<study>.json --out F    the whole walkthrough as a document

`check` ends with 0 only when every value is accepted. The rules (.claude/skills/golden-rules/SKILL.md says why):
  * five kinds of evidence count, plus measurement: norm, reference_design, standard, calculation, field, measurement;
  * ACCEPTED needs two different kinds that support the value, all the kinds the item `needs`, and nothing against it;
  * CONFLICT when any evidence speaks against the value. Only a named engineer can resolve it, in `resolved`;
  * evidence from memory (`recalled`) or from a template or placeholder never supports a value, but still counts against it;
  * numbers from our own tools are read from the study or the result file each time, never typed in, so they cannot go stale.
Accepted is about the evidence. It is not sign-off: `confirmed_by` stays empty until the owner fills it in.
"""
import argparse, json, math, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = {'norm': 'Industry norm', 'reference_design': 'Reference design', 'standard': 'Standard or datasheet', 'calculation': 'Our calculation',
         'field': 'Field solver (FEM, FEMM, OpenMagnetics)', 'measurement': 'Measurement'}
LIVE = {'calculation', 'field', 'measurement'}
BASIS = {'read', 'ran', 'recalled', 'template'}
RELATIONS = {'equals', 'at_least', 'at_most'}


class RecordError(Exception):
    pass


def live(study, om=None):
    """Runs the workbench engine on the study and returns inputs, results, checks and the OpenMagnetics comparison."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'e.json'
        cmd = ['node', str(ROOT / 'workbench/tests/harness.js'), str(ROOT / study), '--evidence', str(out)] + (['--om', str(ROOT / om)] if om else [])
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode:
            raise RecordError('the workbench engine failed on ' + study + ':\n' + p.stderr[-800:])
        return json.loads(out.read_text(encoding='utf-8'))


def dig(tree, path, where):
    for k in path.split('.'):
        try:
            tree = tree[int(k)] if isinstance(tree, list) else tree[k]
        except (KeyError, IndexError, ValueError, TypeError):
            raise RecordError(f'{where}: nothing at "{path}" (stopped at "{k}")')
    return tree


def value(ref, ctx, where):
    """A number: {"from": "in.pfc.fsw"}, {"from": "file:path.json#a.b"}, optionally times `scale`; or {"is": 5} for a figure from a source.
    Returns (number, True if it came from a template)."""
    if 'from' not in ref:
        if not isinstance(ref.get('is'), (int, float)):
            raise RecordError(f'{where}: needs "from" or a number in "is"')
        return float(ref['is']), False
    src = ref['from']; template = False
    if src.startswith('file:'):
        f, _, path = src[5:].partition('#'); p = ROOT / f
        if not p.exists():
            return None, False
        tree = json.loads(p.read_text(encoding='utf-8')); template = str(tree.get('coil_status', '')).startswith('TEMPLATE') if isinstance(tree, dict) else False
    else:
        tree, path = ctx, src
    x = dig(tree, path, where)
    if x is None:
        return None, template
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise RecordError(f'{where}: "{src}" is not a number')
    return x * ref.get('scale', 1), template


def num(x):
    if x is None:
        return '?'
    return f'{x:.0f}' if abs(x) >= 1000 else f'{x:.4g}'


def judge(e, val, ctx, where):
    """One piece of evidence -> (support | against | no weight, what it says)."""
    kind, basis = e.get('kind'), e.get('basis')
    if kind not in KINDS or basis not in BASIS:
        raise RecordError(f'{where}: unknown kind "{kind}" or basis "{basis}"')
    if not e.get('says'):
        raise RecordError(f'{where}: "says" is empty: write what this evidence shows')
    if kind in LIVE and 'check' not in e and 'from' not in e.get('value', {}):
        raise RecordError(f'{where}: {kind} must be read from the study or a result file, not typed in')
    if kind not in LIVE and basis == 'read' and not (e.get('source') and e.get('where')):
        raise RecordError(f'{where}: "read" needs the source and where in it (page, table, clause)')
    weight = None
    if 'check' in e:
        c = ctx['checks'].get(e['check'])
        if not c:
            return 'none', f'the workbench has no check "{e["check"]}" for this study'
        verdict, text = {'ok': 'support', 'bad': 'against'}.get(c['level'], 'none'), c['msg']
    else:
        rel = e.get('relation')
        if rel not in RELATIONS:
            raise RecordError(f'{where}: relation must be one of {sorted(RELATIONS)}')
        v = val
        if 'tests' in e:                         # this evidence tests a consequence of the value, not the value itself
            v, t = value(e['tests'], ctx, where)
            weight = 'template' if t else None
        w, t = value(e['value'], ctx, where)
        if t:
            weight = 'template'
        if w is None or v is None:
            return 'none', 'no result yet'
        unit = e.get('unit', '')
        if rel == 'equals':
            if 'tol_pct' not in e:
                raise RecordError(f'{where}: "equals" needs tol_pct')
            d = 100 * (v - w) / w if w else math.inf
            verdict, text = ('support' if abs(d) <= e['tol_pct'] else 'against'), f'{num(v)} against {num(w)} {unit} ({d:+.1f}%, allowed ±{e["tol_pct"]:g}%)'
        else:
            eps = 1e-6 * abs(w); ok = v >= w - eps if rel == 'at_least' else v <= w + eps
            verdict, text = ('support' if ok else 'against'), f'{num(v)} against a {"minimum" if rel == "at_least" else "maximum"} of {num(w)} {unit}'
    if weight == 'template' or basis == 'template':
        return 'none', text + ' [template or placeholder, not our part]'
    if basis == 'recalled' and verdict == 'support':
        return 'none', text + ' [from memory: find the source]'
    return verdict, text


def assess(item, ctx):
    where = item.get('id', '?')
    for k in ('id', 'step', 'title', 'argument', 'owner', 'evidence', 'needs'):
        if k not in item:
            raise RecordError(f'{where}: "{k}" is missing')
    if set(item['needs']) - set(KINDS):
        raise RecordError(f'{where}: unknown kind in "needs"')
    val, template = value(item['value'], ctx, where)
    rows = [(e, *judge(e, val, ctx, f'{where}, evidence {i + 1}')) for i, e in enumerate(item['evidence'])]
    support = {e['kind'] for e, v, _ in rows if v == 'support'}; against = [e for e, v, _ in rows if v == 'against']
    missing = []
    if item.get('placeholder') or template:
        missing.append('the value itself is a placeholder: ' + (item.get('placeholder') or 'it comes from a template'))
    missing += [f'{KINDS[k]} evidence' for k in item['needs'] if k not in support]
    if len(support) < 2:
        missing.append(f'two different kinds of evidence (has {len(support)})')
    res = item.get('resolved') or {}
    if against and not (res.get('by') and res.get('why')):
        verdict = 'CONFLICT'
    else:
        verdict = 'OPEN' if missing else 'ACCEPTED'
    return dict(item=item, value=val, rows=rows, support=support, against=against, missing=missing, verdict=verdict)


def load(path):
    rec = json.loads(Path(path).read_text(encoding='utf-8')); ctx = live(rec['study'], rec.get('openmagnetics'))
    ids = [i.get('id') for i in rec['items']]
    if len(set(ids)) != len(ids):
        raise RecordError('two items share an id')
    om = ctx.get('om')
    if om and (om['flyback'].get('stale') or (om.get('pfc') or {}).get('stale')):
        raise RecordError('the OpenMagnetics result was made for different study values: make the job and run it again')
    unknown = {i['step'] for i in rec['items']} - set(rec['steps'])
    if unknown:
        raise RecordError(f'steps not listed in "steps": {sorted(unknown)}')
    return rec, [assess(i, ctx) for i in rec['items']]


MARK = {'support': 'supports', 'against': 'AGAINST', 'none': 'no weight'}


def step_text(rec, res, n):
    name = rec['steps'][n - 1]; rows = [r for r in res if r['item']['step'] == name]
    out = [f'## Step {n} of {len(rec["steps"])}: {name}', '']
    for r in rows:
        i = r['item']
        out += [f'### {i["title"]}: {num(r["value"])} {i.get("unit", "")}'.rstrip() + f' ({r["verdict"]})', '', i['argument'], '', '| Evidence | What it shows | Result | Weight |', '|---|---|---|---|']
        for e, v, t in r['rows']:
            src = f' ([{e["source"]}]({e["url"]}), {e["where"]})' if e.get('url') and e.get('source') and e.get('where') else (f' ({e["source"]}' + (f', {e["where"]}' if e.get('where') else '') + ')' if e.get('source') else '')
            out.append('| ' + ' | '.join(x.replace('|', '/') for x in (KINDS[e['kind']], e['says'] + src, t, MARK[v])) + ' |')
        out.append('')
        if r['verdict'] == 'CONFLICT':
            out += [f'**Conflict, for {i["owner"]} to decide.** {i.get("to_accept", "")}'.rstrip(), '']
        elif r['missing']:
            out += [f'**Missing:** {"; ".join(r["missing"])}. {i.get("to_accept", "")}'.rstrip(), '']
        if (i.get('resolved') or {}).get('by'):
            out += [f'**Resolved by {i["resolved"]["by"]}:** {i["resolved"]["why"]}', '']
        out += [f'Owner: {i["owner"]}. Confirmed by: {i.get("confirmed_by") or "not yet"}.', '']
    return '\n'.join(out)


def summary(res):
    c = {v: sum(r['verdict'] == v for r in res) for v in ('ACCEPTED', 'OPEN', 'CONFLICT')}
    return f'{c["ACCEPTED"]} of {len(res)} accepted, {c["OPEN"]} open, {c["CONFLICT"]} in conflict'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest='cmd', required=True)
    c = sp.add_parser('check'); c.add_argument('record')
    w = sp.add_parser('walk'); w.add_argument('record'); w.add_argument('--step', type=int); w.add_argument('--out')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    try:
        rec, res = load(a.record)
    except RecordError as e:
        print('Record error:', e, file=sys.stderr); return 2
    ready = all(r['verdict'] == 'ACCEPTED' for r in res)
    if a.cmd == 'check':
        for r in res:
            i = r['item']; print(f'{r["verdict"]:9s} {i["id"]:18s} {i["title"]}: {num(r["value"])} {i.get("unit", "")}'.rstrip())
            for e in r['against']:
                print(f'            against: {KINDS[e["kind"]]}: {next(t for x, v, t in r["rows"] if x is e)}')
            if r['missing']:
                print('            missing: ' + '; '.join(r['missing']))
        print(summary(res)); return 0 if ready else 1
    if a.step is not None and not 1 <= a.step <= len(rec['steps']):
        print(f'There are {len(rec["steps"])} steps.', file=sys.stderr); return 2
    state = '' if ready else '**Not ready for the final review:** some values are open or in conflict. This is a progress walkthrough.\n\n'
    steps = [a.step] if a.step else range(1, len(rec['steps']) + 1)
    text = f'# Design walkthrough: {rec["name"]}\n\nStudy: `{rec["study"]}`. {summary(res)}. Accepted means the evidence agrees; it is not sign-off.\n\n{state}' + '\n'.join(step_text(rec, res, n) for n in steps)
    if a.out:
        Path(a.out).write_text(text, encoding='utf-8', newline='\n'); print('wrote', a.out, '-', summary(res))
    else:
        print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
