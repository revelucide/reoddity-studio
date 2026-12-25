# MC_01 Stage 6 — render manager. Per-scene, per-frame EEVEE rendering with dependency-keyed caching, checkpoint after every frame,
# one render process at a time (file lock), resume after interruption, re-render only invalidated frames. The compiled scene .blend is
# opened read-only: tier settings are applied in memory and never saved. Tier A preview (540x960) and Tier B final (native 1080x1920)
# are separate caches; a preview is never upscaled into a final.
# usage: python3 -I stage6_render_manager.py render SCENE_BLEND OUT_DIR TIER_JSON [start end]
import os, sys, json, time, hashlib, fcntl, subprocess
def tier_key(blend_sha, tier): return hashlib.sha256((blend_sha + json.dumps(tier, sort_keys=True)).encode()).hexdigest()[:20]
def valid_png(p, w, h):
    try:
        from PIL import Image
        im = Image.open(p); im.load(); return im.size == (w, h)
    except Exception: return False
def status(scene_blend, out_dir, tier, nframes, content_key=None):
    bsha = content_key or hashlib.sha256(open(scene_blend, 'rb').read()).hexdigest(); k = tier_key(bsha, tier); ck = {}
    if os.path.exists(f'{out_dir}/cache_key.json'): ck = json.load(open(f'{out_dir}/cache_key.json'))
    done = [f for f in range(nframes) if ck.get(str(f)) == k and os.path.exists(f'{out_dir}/f{f:04d}.png')]
    return dict(key=k, done=len(done), missing=nframes - len(done))
def render(scene_blend, out_dir, tier, f0=None, f1=None, lock_path=None, frames=None, content_key=None):
    import bpy
    os.makedirs(out_dir, exist_ok=True); lock_path = lock_path or '/home/claude/work/s6/.render.lock'
    lk = open(lock_path, 'w')
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: print('RENDER BUSY: another render process holds the lock'); sys.exit(3)
    bsha = content_key or hashlib.sha256(open(scene_blend, 'rb').read()).hexdigest(); k = tier_key(bsha, tier)   # content key: survives byte-different recompiles
    kf = f'{out_dir}/cache_key.json'; ck = json.load(open(kf)) if os.path.exists(kf) else {}
    bpy.ops.wm.open_mainfile(filepath=scene_blend); sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = tier['width'], tier['height']; sc.render.resolution_percentage = 100
    sc.render.engine = tier['engine']; sc.eevee.taa_render_samples = tier['samples']
    if not tier.get('compositor', True): sc.compositing_node_group = None
    elif tier.get('painterly_scale_with_resolution') and sc.compositing_node_group:
        for n in sc.compositing_node_group.nodes:
            if n.bl_idname == 'CompositorNodeKuwahara':
                s = tier['width'] / 540.0
                try: n.inputs['Size'].default_value = round(n.inputs['Size'].default_value * s)
                except Exception: n.size = round(n.size * s)
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    a = sc.frame_start if f0 is None else f0; b = sc.frame_end if f1 is None else f1; times = []
    for f in (frames if frames is not None else range(a, b + 1)):
        p = f'{out_dir}/f{f:04d}.png'
        if ck.get(str(f)) == k and os.path.exists(p) and valid_png(p, tier['width'], tier['height']): continue
        sc.frame_set(f); sc.render.filepath = p; t = time.time(); bpy.ops.render.render(write_still=True); times.append(time.time() - t)
        ck[str(f)] = k; tmp = kf + '.tmp'; json.dump(ck, open(tmp, 'w')); os.replace(tmp, kf)          # atomic checkpoint per frame
        print('FRAME', f, round(times[-1], 2), flush=True)
    rep = dict(blend=scene_blend, blend_sha256=bsha, tier=tier, key=k, rendered=len(times), mean_s=round(sum(times) / len(times), 2) if times else None,
               frames=[a, b]); json.dump(rep, open(f'{out_dir}/render_report.json', 'w'), indent=1); print('RENDER DONE', json.dumps(rep)); return rep
CHUNK = 50                                                               # EEVEE (llvmpipe) memory grows per frame: one Blender process per chunk
def run_scene(scene_blend, out_dir, tier, nframes, log, timeout_s=None, content_key=None, chunk=CHUNK):
    """subprocess wrapper used by the runner: Blender restarted every `chunk` frames (bounded memory), resumable per frame."""
    for a in range(0, nframes, chunk):
        b = min(nframes - 1, a + chunk - 1)
        if status(scene_blend, out_dir, tier, nframes, content_key)['missing'] == 0: break
        cmd = ['python3', '-I', os.path.abspath(__file__), 'render', scene_blend, out_dir, json.dumps(tier), str(a), str(b)] + ([f'key={content_key}'] if content_key else [])
        with open(log, 'a') as lg: r = subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT, timeout=timeout_s)
        if r.returncode == 3: raise RuntimeError('render lock busy')
        if r.returncode != 0: raise RuntimeError(f'render failed rc={r.returncode} in frames {a}-{b} (see {log}; rc -9 = killed, e.g. out of memory)')
    st = status(scene_blend, out_dir, tier, nframes, content_key)
    if st['missing']: raise RuntimeError(f'{st["missing"]} frames missing after render')
    return st
LOOKS = {   # owner O13: colour looks over a frame range, applied before the burned captions
    'night': "curves=all='0/0 0.5/0.30 1/0.80',colorchannelmixer=rr=0.70:gg=0.82:bb=1.08,eq=saturation=0.8,colorbalance=bs=0.08:bm=0.06,vignette=angle=PI/3.5",
}


def look_filters(grades):
    """[(f0, f1, look)] global frames, inclusive -> ffmpeg filters, each enabled only on its frames."""
    out = []
    for f0, f1, look in grades:
        en = f":enable='between(n,{int(f0)},{int(f1)})'"
        out += [f + en for f in LOOKS[look].split(',')]
    return out


# The PNG frames are sRGB. ffmpeg's default RGB->YUV conversion uses the old BT.601 matrix and leaves the file unlabelled, so phones and
# YouTube (which assume BT.709 for tall video) decode it with the wrong matrix and shift the colours. Convert with BT.709 and say so.
TO_BT709 = 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p'
TAG_BT709 = ('-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv')


def assemble(timeline, frame_dirs, audio, ass, out_mp4, w, h, fontsdir='/usr/share/fonts/opentype/inter', crf=18, grades=()):
    """global frame sequence (symlinks to the cached scene frames) -> H.264 + burned captions + AAC stereo."""
    seq = os.path.join(os.path.dirname(out_mp4), '_seq'); os.makedirs(seq, exist_ok=True)
    for f in os.listdir(seq): os.remove(f'{seq}/{f}')
    for s in timeline['scenes']:
        for g in range(s['frames'][0], s['frames'][1] + 1):
            src = f"{frame_dirs[s['id']]}/f{g - s['frames'][0]:04d}.png"
            if not os.path.exists(src): raise FileNotFoundError(src)
            os.symlink(os.path.abspath(src), f'{seq}/f{g:05d}.png')
    vf = ','.join(look_filters(grades) + ([f"subtitles={ass}:fontsdir={fontsdir}"] if ass else []) + [TO_BT709])
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', f'{seq}/f%05d.png', '-i', audio, '-map', '0:v', '-map', '1:a', '-vf', vf,
           '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p', *TAG_BT709, '-profile:v', 'high', '-r', '30', '-frames:v', str(timeline['frames']),
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-af', 'apad', '-shortest', '-movflags', '+faststart', out_mp4]
    subprocess.run(cmd, check=True); return out_mp4
if __name__ == '__main__':
    if sys.argv[1] == 'render':
        a = sys.argv[2:]; ck_ = next((x[4:] for x in a if x.startswith('key=')), None); a = [x for x in a if not x.startswith('key=')]
        if ck_:
            fr_ = [int(x) for x in a[3][7:].split(',')] if len(a) > 3 and a[3].startswith('frames=') else None
            rng = [int(x) for x in a[3:5]] if not fr_ and len(a) > 4 else []
            render(a[0], a[1], json.loads(a[2]), *rng, content_key=ck_, frames=fr_)
        elif len(a) > 3 and a[3].startswith('frames='): render(a[0], a[1], json.loads(a[2]), frames=[int(x) for x in a[3][7:].split(',')])
        else: render(a[0], a[1], json.loads(a[2]), *(int(x) for x in a[3:5]))
