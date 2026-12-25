#!/usr/bin/env python3
"""Story and pacing report (STUDIO/DOCUMENTATION/STORY_PACING.md). Report only: notes never fail an episode and are not QC thresholds.
  python3 tools/pacing_report.py map   <beat_map.json>   # the plan: open questions, something new, picture sizes
  python3 tools/pacing_report.py shots <episode.json>    # the directed shots that will be built
  python3 tools/pacing_report.py video <file.mp4>        # cuts found in a finished picture (ffmpeg scdet; soft cuts can be missed)
Add --json for machine-readable output. Exit code: 0 = report made (with or without notes), 2 = the input can't be read or is malformed."""
import argparse, json, re, statistics, subprocess, sys

HOOK_S, NEW_S, MIN_SHOT_S, SAME_KIND = 3.0, 4.0, 0.6, 3
KINDS = ('wide', 'medium', 'close', 'insert', 'graphic')
EPS = 1e-3


class BadInput(Exception):
    pass


def _num(d, key, where):
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise BadInput(f'{where}: "{key}" must be a number of seconds (got {v!r})')
    return float(v)


def _stats(spans):
    lens = [b - a for a, b in spans]
    return dict(shots=len(lens), duration=round(spans[-1][1], 2), first_cut=round(spans[0][1], 2), median=round(statistics.median(lens), 2),
                average=round(sum(lens) / len(lens), 2), longest=round(max(lens), 2), over_4s=sum(x > NEW_S + EPS for x in lens))


def check_map(m):
    """-> (stats, notes) for a beat map."""
    dur = _num(m, 'duration', 'beat map')
    looks, qs = m.get('looks') or [], m.get('questions') or []
    if not looks:
        raise BadInput('beat map: "looks" is empty')
    if not qs:
        raise BadInput('beat map: "questions" is empty')
    notes, spans, news, t = [], [], [], 0.0
    for i, k in enumerate(looks):
        where = str(k.get('id') or f'look {i + 1}')
        a, b = _num(k, 'start', where), _num(k, 'end', where)
        if abs(a - t) > EPS:
            raise BadInput(f'{where}: starts at {a:g} s but the previous look ends at {t:g} s')
        if b <= a:
            raise BadInput(f'{where}: ends before it starts')
        if k.get('kind') not in KINDS:
            raise BadInput(f'{where}: "kind" must be one of {", ".join(KINDS)}')
        t = b
        spans.append((a, b))
        if b - a < MIN_SHOT_S - EPS:
            notes.append(f'{where}: {b - a:.2f} s is shorter than the engine\'s shortest shot ({MIN_SHOT_S} s)')
        own = [a] if k.get('new') else []
        if not own:
            notes.append(f'{where}: nothing new for the viewer. Cut it, or say what it shows')
        for x in k.get('also') or []:
            at = _num(x, 'at', where)
            if not a <= at <= b:
                raise BadInput(f'{where}: "also" at {at:g} s is outside the look')
            own.append(at)
        news += [(at, where, k.get('hold')) for at in sorted(own)]
    if abs(t - dur) > 1 / 30 + EPS:
        raise BadInput(f'the looks end at {t:g} s but the duration is {dur:g} s')
    for i, (at, where, hold) in enumerate(news):
        nxt = news[i + 1][0] if i + 1 < len(news) else dur
        if nxt - at > NEW_S + EPS and not hold:
            notes.append(f'{where}: nothing new from {at:.1f} to {nxt:.1f} s ({nxt - at:.1f} s). Add a change, or give the "hold" reason')
    run = 1
    for i in range(1, len(looks) + 1):
        if i < len(looks) and looks[i]['kind'] == looks[i - 1]['kind']:
            run += 1
            continue
        if run >= SAME_KIND:
            notes.append(f'{looks[i - run].get("id")} to {looks[i - 1].get("id")}: {run} "{looks[i - 1]["kind"]}" pictures in a row')
        run = 1
    iv = []
    for i, q in enumerate(qs):
        where = str(q.get('id') or f'question {i + 1}')
        o, c = _num(q, 'opens', where), _num(q, 'answered', where)
        if not 0 <= o < c <= dur + EPS:
            raise BadInput(f'{where}: must open before it is answered, inside the reel')
        iv.append((o, c))
    iv.sort()
    if iv[0][0] > HOOK_S + EPS:
        notes.append(f'hook: the first question opens at {iv[0][0]:.1f} s (aim for {HOOK_S:g} s or earlier)')
    end = iv[0][1]
    for o, c in iv[1:]:
        if o > end + EPS:
            notes.append(f'no open question from {end:.1f} to {o:.1f} s: the viewer has no reason to stay')
        end = max(end, c)
    st = _stats(spans)
    st.update(questions=len(qs), first_question=round(iv[0][0], 2), last_answer=round(end, 2), after_last_answer=round(dur - end, 2))
    return st, notes


def _length_notes(spans, names):
    return [f'{n}: {b - a:.1f} s in one shot ({a:.1f} to {b:.1f} s). Check that something new happens inside it'
            for (a, b), n in zip(spans, names) if b - a > NEW_S + EPS]


def check_shots(ep):
    """-> (stats, notes) for the directed shots of an episode.json. Directed shots tile each scene from 0, so scenes simply add up."""
    spans, names, missing, t = [], [], [], 0.0
    for sc in ep.get('scenes') or []:
        shots = (sc.get('directed') or {}).get('shots') or []
        if not shots:
            missing.append(str(sc.get('id')))
            continue
        for i, s in enumerate(shots):
            where = f'{sc.get("id")} {s.get("id") or i + 1}'
            a, b = _num(s, 'start', where), _num(s, 'end', where)
            spans.append((t + a, t + b))
            names.append(where)
        t = spans[-1][1]
    if missing or not spans:
        raise BadInput('no directed shots in: ' + (', '.join(missing) or 'any scene') + '. Without them the reel times are unknown; use "video" on the preview')
    return _stats(spans), _length_notes(spans, names)


def spans_from_cuts(cuts, dur):
    pts = [0.0] + sorted(c for c in cuts if 0 < c < dur) + [dur]
    return list(zip(pts, pts[1:]))


def check_video(path, threshold=8.0):
    p = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True)
    try:
        dur = float(p.stdout.strip())
    except ValueError:
        raise BadInput(f'{path}: not a readable video. {p.stderr.strip()}')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-i', path, '-an', '-vf', f'scale=180:-2,scdet=t={threshold:g}', '-f', 'null', '-'], capture_output=True, text=True)
    if r.returncode:
        raise BadInput(f'{path}: {r.stderr.strip().splitlines()[-1]}')
    spans = spans_from_cuts([float(x) for x in re.findall(r'lavfi\.scd\.time: ([\d.]+)', r.stderr)], dur)
    return _stats(spans), _length_notes(spans, [f'shot {i + 1}' for i in range(len(spans))])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('map', 'shots', 'video'))
    ap.add_argument('file')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    try:
        if a.mode == 'video':
            st, notes = check_video(a.file)
        else:
            with open(a.file, encoding='utf-8') as f:
                st, notes = (check_map if a.mode == 'map' else check_shots)(json.load(f))
    except (BadInput, OSError, ValueError) as e:
        print(f'CANNOT REPORT: {e}', file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(dict(mode=a.mode, stats=st, notes=notes), indent=1))
    else:
        print('  '.join(f'{k}={v}' for k, v in st.items()))
        print('\n'.join('NOTE ' + n for n in notes) or 'No notes.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
