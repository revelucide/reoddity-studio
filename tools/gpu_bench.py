#!/usr/bin/env python3
"""Render-speed and look-match benchmark: run on any machine (cloud GPU, WSL with a GPU, or CPU) to see whether it can render the
studio fast enough AND matches the approved look. Read-only on protected assets; writes only to s6/episodes/EP_BENCH and bench_out/.

  python3 tools/gpu_bench.py              # benchmark this machine against the committed CPU reference
  python3 tools/gpu_bench.py --reference  # (maintainers) regenerate the CPU reference in tools/bench_reference/

Output: bench_out/BENCH_REPORT.md (+ .json), side-by-side and difference images per frame, and a verdict for the owner to review.
It never approves anything: a GPU look still needs the owner's sign-off before production uses it.
"""
import os, sys, json, time, subprocess, shutil, platform
ROOT = '/home/claude/work'; S6 = f'{ROOT}/s6'; EP = f'{S6}/episodes/EP_BENCH'
REF = f'{ROOT}/tools/bench_reference'; OUT = f'{ROOT}/bench_out'
# frame numbers are local to each scene blend: office open, gym, office close
SAMPLE = {'SC1': [60, 200, 350], 'SC2': [100, 300, 480], 'SC3': [100, 300]}
REEL_FRAMES = {'EP001 (87.4 s)': round(87.43 * 30), '45 s reel': 45 * 30, '30 s reel': 30 * 30}
def sh(cmd, **kw): print('$', ' '.join(cmd), flush=True); return subprocess.run(cmd, check=True, **kw)
def build_fixture():
    if json.load(open(f'{EP}/state.json')).get('status', '') == 'DONE_TECHNICAL_QC' if os.path.exists(f'{EP}/state.json') else False: return
    shutil.rmtree(EP, ignore_errors=True); shutil.copytree(f'{S6}/fixtures/EP_BENCH', EP)
    sh(['python3', '-I', 'engine/stage6_episode_runner.py', 'run', 'episodes/EP_BENCH', '--until', 'TECHNICAL_QC'], cwd=S6)
RENDER = r'''
import sys, json, time; sys.path.insert(0, "/home/claude/work/s6/engine"); import stage6_render_manager as rm, bpy, gpu
blend, out, tier, frames = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), json.loads(sys.argv[4])
rm.render(blend, out, tier, frames=frames, lock_path=out + "/.lock")
info = dict(gpu_vendor=gpu.platform.vendor_get(), gpu_renderer=gpu.platform.renderer_get(), gpu_backend=gpu.platform.backend_type_get(), blender=bpy.app.version_string)
json.dump(info, open(out + "/device.json", "w"))
'''
def render_all(dest):
    tier = json.load(open(f'{EP}/episode.json'))['render']['final']; res = {}
    for sc, frames in SAMPLE.items():
        out = f'{dest}/{sc}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
        t = time.time(); sh(['python3', '-I', '-c', RENDER, f'{EP}/scenes/{sc}/{sc}.blend', out, json.dumps(tier), json.dumps(frames)], stdout=subprocess.DEVNULL)
        r = json.load(open(f'{out}/render_report.json')); res[sc] = dict(mean_s=r['mean_s'], wall_s=round(time.time() - t, 1))
    dev = json.load(open(f'{dest}/SC1/device.json'))
    per = sum(v['mean_s'] * len(SAMPLE[k]) for k, v in res.items()) / sum(map(len, SAMPLE.values()))
    return dict(tier=tier, device=dev, host=dict(machine=platform.machine(), cpus=os.cpu_count()), scenes=res, mean_s_per_frame=round(per, 2),
                projected_hours={k: round(n * per / 3600, 2) for k, n in REEL_FRAMES.items()})
def compare(a, b, outdir):
    import numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter
    x = np.asarray(Image.open(a).convert('RGB'), dtype=np.float64); y = np.asarray(Image.open(b).convert('RGB'), dtype=np.float64)
    mse = ((x - y) ** 2).mean(); psnr = 99.0 if mse == 0 else 10 * np.log10(255 ** 2 / mse)
    gx, gy = x.mean(2), y.mean(2); C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = gaussian_filter(gx, 1.5), gaussian_filter(gy, 1.5)
    sxx, syy, sxy = gaussian_filter(gx * gx, 1.5) - mx ** 2, gaussian_filter(gy * gy, 1.5) - my ** 2, gaussian_filter(gx * gy, 1.5) - mx * my
    ssim = float((((2 * mx * my + C1) * (2 * sxy + C2)) / ((mx ** 2 + my ** 2 + C1) * (sxx + syy + C2))).mean())
    d = np.abs(x - y).max(2); big = float((d > 24).mean() * 100)
    heat = Image.fromarray(np.clip(d * 8, 0, 255).astype('uint8')).convert('RGB')
    w, h = heat.size; sbs = Image.new('RGB', (w * 3, h)); [sbs.paste(im, (i * w, 0)) for i, im in enumerate([Image.open(a).convert('RGB'), Image.open(b).convert('RGB'), heat])]
    sbs.resize((w * 3 // 2, h // 2)).save(outdir)
    return dict(psnr_db=round(float(psnr), 2), ssim=round(ssim, 4), pct_pixels_off_gt24=round(big, 3))
def main():
    if subprocess.run(['python3', 'tools/verify.py'], cwd=ROOT, capture_output=True).returncode: sys.exit('verify.py failed: restore the studio first (bash tools/restore.sh)')
    build_fixture()
    if '--reference' in sys.argv:
        shutil.rmtree(REF, ignore_errors=True); rep = render_all(REF)
        for sc in SAMPLE:
            for f in os.listdir(f'{REF}/{sc}'):
                if not f.endswith('.png'): os.remove(f'{REF}/{sc}/{f}')
        json.dump(rep, open(f'{REF}/reference.json', 'w'), indent=1); print(json.dumps(rep, indent=1)); return
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(f'{OUT}/compare'); rep = render_all(f'{OUT}/frames'); ref = json.load(open(f'{REF}/reference.json'))
    rows = []
    for sc, frames in SAMPLE.items():
        for f in frames:
            m = compare(f'{REF}/{sc}/f{f:04d}.png', f'{OUT}/frames/{sc}/f{f:04d}.png', f'{OUT}/compare/{sc}_f{f:04d}.png'); rows.append(dict(scene=sc, frame=f, **m))
    worst = min(r['psnr_db'] for r in rows); floor = ref.get('noise_floor', {}).get('psnr_db')
    look = 'IDENTICAL' if worst >= 99 else 'CLOSE (review the side-by-sides)' if worst >= 35 else 'DIFFERENT (owner review required; do not use for production)'
    speed = rep['mean_s_per_frame'] / ref['mean_s_per_frame']
    rep.update(reference=dict(device=ref['device'], mean_s_per_frame=ref['mean_s_per_frame'], noise_floor=ref.get('noise_floor')), frames=rows,
               speedup_vs_reference=round(1 / speed, 2), look_verdict=look, daily_reel_feasible={k: v <= 8 for k, v in rep['projected_hours'].items()})
    json.dump(rep, open(f'{OUT}/BENCH_REPORT.json', 'w'), indent=1)
    md = [f"# Render benchmark: {rep['device']['gpu_renderer']}", '', f"- Tier: final {rep['tier']['width']}x{rep['tier']['height']}, {rep['tier']['samples']} samples, painterly compositor",
          f"- Mean: **{rep['mean_s_per_frame']} s/frame** (reference {ref['mean_s_per_frame']} s/frame on {ref['device']['gpu_renderer']}) = **{rep['speedup_vs_reference']}x**",
          '- Projected render time: ' + ', '.join(f'{k}: {v} h' for k, v in rep['projected_hours'].items()) + ' (8 h overnight budget)',
          f"- Look vs approved CPU reference: **{look}** (worst PSNR {worst} dB; reference run-to-run floor {floor} dB)", '',
          '| Scene | Frame | PSNR dB | SSIM | % pixels off >24/255 |', '|---|---|---|---|---|'] + \
         [f"| {r['scene']} | {r['frame']} | {r['psnr_db']} | {r['ssim']} | {r['pct_pixels_off_gt24']} |" for r in rows] + \
         ['', 'Side-by-sides (reference | this machine | difference x8) are in `bench_out/compare/`. A GPU look is a candidate until the owner approves it.']
    open(f'{OUT}/BENCH_REPORT.md', 'w').write('\n'.join(md)); print('\n'.join(md))
if __name__ == '__main__': main()
