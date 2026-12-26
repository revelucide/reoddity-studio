"""Reoddity shot engine: the EP003 production method as commands. An episode folder holds shots.json, shots/shot_<ID>.py, sets/, tex/, captions.json, audio/mix.wav.
  python3 runner.py status   FOLDER
  python3 runner.py draw     FOLDER [--shots a,b] [--width 540] [--samples 5] [--jobs 3]     every frame, in parallel, resumes; a changed shot is redrawn
  python3 runner.py check    FOLDER [--shots a,b] [--step 10]                                anatomy and consistency checks on the real scene
  python3 runner.py sheets   FOLDER                                                          close-ups of every visible hand + every flagged frame, to be looked at
  python3 runner.py reviewed FOLDER SHOT "what was seen"                                     records that the sheets of a shot were looked at
  python3 runner.py preview  FOLDER OUT.mp4 | final FOLDER OUT.mp4 [--width 720]             joins frames, captions and sound after the gate
Gate: every frame drawn from the current code, every shot checked with the current code and checker, no open FAIL, sheets reviewed, captions valid, length inside the
owner's window. A preview may be joined with open items, and lists them; a final may not. Nothing here approves or publishes anything."""
import sys, os, json, hashlib, subprocess, glob, time, re, ast, argparse
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); PY = sys.executable
WINDOW, CEILING = (35.0, 65.0), 120.0
J = lambda p, d=None: json.load(open(p)) if os.path.exists(p) else d
def W(o, p): os.makedirs(os.path.dirname(p) or '.', exist_ok=True); json.dump(o, open(p + '.tmp', 'w'), indent=1); os.replace(p + '.tmp', p)
sha = lambda b: hashlib.sha256(b).hexdigest()[:16]
class Ep:
    def __init__(s, d): s.d = os.path.abspath(d); s.P = J(f'{s.d}/shots.json'); s.S = s.P['shots']; s.fps = s.P.get('fps', 30); s._h = {}
    def frames(s, r): return round(r['end'] * s.fps) - round(r['start'] * s.fps)
    def total(s): return round(s.S[-1]['end'] * s.fps)
    def sources(s, sid):
        """the shot file and every episode or engine module it imports, followed through"""
        seen = {}; todo = [f'{s.d}/shots/shot_{sid}.py', f'{HERE}/kit.py']
        while todo:
            p = todo.pop()
            if p in seen or not os.path.exists(p): continue
            b = open(p, 'rb').read(); seen[p] = b
            for n in ast.walk(ast.parse(b)):
                names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] + [f'{n.module}.{a.name}' for a in n.names] if isinstance(n, ast.ImportFrom) and n.module else []
                for m in names:
                    m = m.replace('.', '/'); todo += [q for q in (f'{s.d}/{m}.py', f'{s.d}/sets/{m}.py', f'{s.d}/shots/{m}.py', f'{HERE}/{m}.py') if os.path.exists(q)]
        return seen
    def key(s, r, extra=''):
        if r['id'] not in s._h: s._h[r['id']] = sha(b''.join(hashlib.sha256(b).digest() for _, b in sorted(s.sources(r['id']).items())))
        return sha(f"{s._h[r['id']]}|{r['start']}|{r['end']}|{extra}".encode())
def problems(plan, fps=30):
    """shots.json: ids unique, back to back, none under 0.6 s, waivers with a reason"""
    P = []; S = plan.get('shots') or []
    if not S: return ['no shots']
    if len({r['id'] for r in S}) != len(S): P.append('two shots share an id')
    if S[0]['start'] != 0: P.append('the first shot does not start at 0')
    for a, b in zip(S, S[1:]):
        if abs(a['end'] - b['start']) > 1e-6: P.append(f"gap or overlap between {a['id']} and {b['id']}")
    for r in S:
        if r['end'] - r['start'] < .6 - 1e-9: P.append(f"{r['id']} is shorter than 0.6 s")
        for w in r.get('waive', []):
            if len(w) != 3 or len(str(w[2]).split()) < 4: P.append(f"{r['id']}: a waiver needs [finding, who, a real reason]")
    return P
def window(d, eid):
    """length limits; only the owner's own approvals/duration_exception.json raises the maximum (same rule as the Stage 6 runner)"""
    X = J(f'{d}/approvals/duration_exception.json')
    if X is None: return WINDOW
    mx = X.get('max_duration_s')
    if X.get('episode_id') != eid or X.get('approved_by') != 'user' or isinstance(mx, bool) or not isinstance(mx, (int, float)) or not WINDOW[1] < mx <= CEILING: raise SystemExit('approvals/duration_exception.json is not a valid owner record')
    return WINDOW[0], float(mx)
def pool(jobs, L, fn):
    with ThreadPoolExecutor(jobs) as ex: return list(ex.map(fn, L))
def pick(E, a): return [r for r in E.S if not a.shots or r['id'] in a.shots.split(',')]
def fdir(E, w): return f'{E.d}/frames_{w}'
def draw(E, a):
    def one(r):
        o = f"{fdir(E, a.width)}/{r['id']}"; k = E.key(r, f'{a.width}|{a.samples}'); st = J(f'{o}/stamp.json', {})
        if st.get('key') != k:
            for p in glob.glob(f'{o}/f*.png'): os.remove(p)
            W(dict(key=k), f'{o}/stamp.json')
        if len(glob.glob(f'{o}/f*.png')) == E.frames(r): return 0
        t = time.time(); q = subprocess.run([PY, '-W', 'ignore', f'{HERE}/worker.py', 'draw', E.d, r['id'], o, str(a.width), str(a.samples), '2'], capture_output=True, text=True); W(dict(key=k), f'{o}/stamp.json'); open(f'{o}/log.txt', 'w').write(q.stdout + q.stderr)
        print(r['id'], 'drawn' if not q.returncode else 'FAILED ' + q.stderr[-300:], round(time.time() - t), 's', flush=True); return q.returncode
    return max(pool(a.jobs, pick(E, a), one) or [0])
def ckey(E, r): return E.key(r, sha(open(f'{HERE}/anatomy.py', 'rb').read()) + json.dumps(r.get('waive', [])) + sha(open(f'{E.d}/captions.json', 'rb').read() if os.path.exists(f'{E.d}/captions.json') else b''))
def check(E, a):
    def one(r):
        o = f"{E.d}/qc/check/{r['id']}.json"; k = ckey(E, r)
        if J(o, {}).get('key') == k: return 0
        q = subprocess.run([PY, '-W', 'ignore', f'{HERE}/worker.py', 'check', E.d, r['id'], o + '.new', str(a.step)], capture_output=True, text=True)
        if q.returncode or not os.path.exists(o + '.new'): print(r['id'], 'CHECK FAILED TO RUN', q.stderr[-400:], flush=True); return 1
        x = J(o + '.new'); x['key'] = k; W(x, o); os.remove(o + '.new'); F = [y for y in x['findings'] if y['level'] == 'FAIL']; print(r['id'], f"{len(F)} FAIL, {sum(y['level'] == 'LOOK' for y in x['findings'])} LOOK", *[f"\n   {y['kind']} | {y['who']} | frames {y['frames'][0]}-{y['frames'][1]} | {y['text']}" for y in F], flush=True); return 0
    return max(pool(a.jobs, pick(E, a), one) or [0])
def sheets(E, a):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 15); made = []
    for r in pick(E, a):
        x = J(f"{E.d}/qc/check/{r['id']}.json")
        if not x: continue
        T = []; G = {}
        for c in x['crops']: G.setdefault((c['kind'], c['who']), []).append(c)
        shots = []
        for (k, w), L in G.items():
            L.sort(key=lambda c: -c['px']); p = [L[0]]
            for c in L[1:]:
                if len(p) < 3 and all(abs(c['frame'] - q['frame']) >= max(12, x['frames'] // 4) for q in p): p.append(c)
            shots += [(c['frame'], c['box'], f'{w} f{c["frame"]}') for c in sorted(p, key=lambda c: c['frame'])]
        shots += [(y['worst_frame'], None, f"{y['level']} {y['kind']} f{y['worst_frame']}") for y in x['findings'] if y['level'] != 'WAIVED']
        for n, b, t in shots:
            p = f"{fdir(E, a.width)}/{r['id']}/f{n:04d}.png"
            if not os.path.exists(p): continue
            im = Image.open(p).convert('RGB'); iw, ih = im.size
            if b:
                cx, cy = (b[0] + b[2]) / 2 * iw, (b[1] + b[3]) / 2 * ih; q = min(max((b[2] - b[0]) * iw, (b[3] - b[1]) * ih) * .75 + 22, iw / 2); cx = min(max(cx, q), iw - q); cy = min(max(cy, q), ih - q); im = im.crop((int(cx - q), int(cy - q), int(cx + q), int(cy + q))).resize((320, 320), Image.LANCZOS)
            else: im.thumbnail((320, 320)); z = Image.new('RGB', (320, 320), '#222'); z.paste(im, ((320 - im.width) // 2, 0)); im = z
            g = ImageDraw.Draw(im); g.rectangle((0, 300, 320, 320), fill='#111'); g.text((4, 301), t[:44], font=f, fill='#fff'); T.append(im)
        if not T: continue
        n = min(6, len(T)); S = Image.new('RGB', (n * 324, -(-len(T) // n) * 324)); [S.paste(q, (i % n * 324, i // n * 324)) for i, q in enumerate(T)]; o = f"{E.d}/qc/sheets/{r['id']}.jpg"; os.makedirs(os.path.dirname(o), exist_ok=True); S.save(o, quality=90); made.append(o)
    print(len(made), 'sheets in', f'{E.d}/qc/sheets'); return 0
def reviewed(E, a):
    if len((a.note or '').split()) < 3: raise SystemExit('say what was seen')
    r = next(r for r in E.S if r['id'] == a.shot); R = J(f'{E.d}/qc/review.json', {}); R[a.shot] = dict(key=ckey(E, r), seen=a.note, at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), by='Claude, on stills'); W(R, f'{E.d}/qc/review.json'); return 0
def gate(E, w, samples):
    """everything that is still open, as text. Empty = clear"""
    O = [f'plan: {x}' for x in problems(E.P, E.fps)]; R = J(f'{E.d}/qc/review.json', {})
    for r in E.S:
        i = r['id']; o = f'{fdir(E, w)}/{i}'; n = len(glob.glob(f'{o}/f*.png')); st = J(f'{o}/stamp.json', {})
        if n != E.frames(r): O.append(f'{i}: {n} of {E.frames(r)} frames drawn')
        elif st.get('key') != E.key(r, f'{w}|{samples}'): O.append(f'{i}: frames are older than the code')
        x = J(f'{E.d}/qc/check/{i}.json'); k = ckey(E, r)
        if not x or x.get('key') != k: O.append(f'{i}: not checked with the current code'); continue
        O += [f"{i}: {y['kind']}, {y['who']}, frames {y['frames'][0]}-{y['frames'][1]} ({y['text']})" for y in x['findings'] if y['level'] == 'FAIL']
        if R.get(i, {}).get('key') != k: O.append(f'{i}: close-ups not looked at')
    import captions as CP; C = J(f'{E.d}/captions.json')
    O += ['captions.json is missing'] if C is None else [f'captions: {x}' for x in CP.problems(C)]
    lo, hi = window(E.d, E.P.get('episode')); T = E.total() / E.fps
    if not lo <= T <= hi: O.append(f'length {T:.1f} s is outside {lo:g} to {hi:g} s (only the owner can raise it: approvals/duration_exception.json)')
    if not os.path.exists(f'{E.d}/audio/mix.wav'): O.append('audio/mix.wav is missing')
    return O
def picture_faults(files, fps=30):
    """black frames, and single frames that differ from both neighbours while those two agree (flicker)"""
    from PIL import Image; import numpy as np
    out = []; a = b = None; pa = None
    for k, p in enumerate(files):
        c = np.asarray(Image.open(p).convert('L').resize((90, 160), Image.BILINEAR)).astype(np.float32)
        if c.max() < 6: out.append((k, 'black frame'))
        if a is not None and os.path.dirname(files[k - 2]) == os.path.dirname(p):
            d1, d2, d0 = abs(b - a).mean(), abs(c - b).mean(), abs(c - a).mean()
            if min(d1, d2) > 2.5 and d0 < .35 * min(d1, d2): out.append((k - 1, 'single-frame flicker'))
        a, b = b, c
    return out
def join(E, a, final):
    O = gate(E, a.width, a.samples)
    if O: print(('NOT CLEAR, final refused' if final else 'Open items (preview only)') + ':'); [print('  -', x) for x in O]
    if final and O: return 2
    from PIL import Image; import captions as CP
    w, h = a.width, a.width * 16 // 9; files = [f"{fdir(E, w)}/{r['id']}/f{i:04d}.png" for r in E.S for i in range(E.frames(r))]; miss = [p for p in files if not os.path.exists(p)]
    if miss: print(len(miss), 'frames missing, first', miss[0]); return 2
    bad = picture_faults(files); [print('  -', f'frame {k}: {x}') for k, x in bad]
    if final and bad: return 2
    B = CP.Burn(J(f'{E.d}/captions.json', []), w, h); os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(E.fps), '-i', '-', '-i', f'{E.d}/audio/mix.wav', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-t', f'{len(files) / E.fps:.4f}', a.out], stdin=subprocess.PIPE)
    for k, f in enumerate(files): p.stdin.write(B.on(Image.open(f).convert('RGB'), k / E.fps).tobytes())
    p.stdin.close(); rc = p.wait(); print('joined', len(files), 'frames', a.out, 'rc', rc); return rc
def status(E, a):
    O = gate(E, a.width, a.samples); print(E.P.get('episode'), len(E.S), 'shots', E.total(), 'frames', f'{E.total() / E.fps:.2f} s'); [print('  -', x) for x in O]; print('CLEAR' if not O else f'{len(O)} open'); return 0
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('cmd', choices=['status', 'draw', 'check', 'sheets', 'reviewed', 'preview', 'final']); p.add_argument('folder'); p.add_argument('out', nargs='?'); p.add_argument('note', nargs='?'); p.add_argument('--shots'); p.add_argument('--width', type=int); p.add_argument('--samples', type=int, default=5); p.add_argument('--jobs', type=int, default=max(1, min(3, (os.cpu_count() or 2) - 1))); p.add_argument('--step', type=int, default=10); a = p.parse_args(argv); a.width = a.width or (720 if a.cmd == 'final' else 540); a.shot = a.out; E = Ep(a.folder)
    if a.cmd in ('preview', 'final'): return join(E, a, a.cmd == 'final')
    return dict(status=status, draw=draw, check=check, sheets=sheets, reviewed=reviewed)[a.cmd](E, a)
if __name__ == '__main__': sys.exit(main())
