"""Owner O13 scene looks: windows snap to cuts, stay inside their scene, and the night filter runs in ffmpeg."""
import os, sys, subprocess, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 's6', 'engine'))
import stage6_render_manager as RM, stage6_episode_runner as R
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name, info); ok or fails.append(name)
tl = dict(frames=300, scenes=[dict(id='A', frames=[0, 149]), dict(id='B', frames=[150, 299])],
          shots=[dict(start=0.0), dict(start=2.0), dict(start=3.5), dict(start=5.0), dict(start=7.0)])
ep = dict(scenes=[dict(id='A'), dict(id='B', looks=[dict(look='night', start=1.6, end=3.9)])])
w = R.look_windows(ep, tl)
check('start snaps to the cut at 7.0 s; an end far from any cut stays put', w == [(210, 266, 'night')], w)
ep2 = dict(scenes=[dict(id='A', looks=[dict(look='night', start=1.9, end=3.4)])])
check('window inside scene A snaps to 2.0-3.5 s', R.look_windows(ep2, tl) == [(60, 104, 'night')], R.look_windows(ep2, tl))
check('no looks, no filters', R.look_windows(dict(scenes=[dict(id='A')]), tl) == [] and RM.look_filters([]) == [])
check('every filter of a look is gated to its frames', all("between(n,60,104)" in f for f in RM.look_filters([(60, 104, 'night')])))
with tempfile.TemporaryDirectory() as d:
    src = f'{d}/in.png'; out = f'{d}/out.png'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=0xEEE6DA:s=64x64', '-frames:v', '1', src], check=True)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', ','.join(RM.look_filters([(0, 0, 'night')])), '-frames:v', '1', out])
    def mean(p):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        n = len(raw) // 3; return [sum(raw[i::3]) / n for i in range(3)]
    if r.returncode == 0:
        a, b = mean(src), mean(out)
        check('night darkens the frame and turns it blue', sum(b) < 0.75 * sum(a) and b[2] > b[0], (a, b))
    else: check('night filter runs in ffmpeg', False)
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)
