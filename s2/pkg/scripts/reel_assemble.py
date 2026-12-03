# Assemble the labelled Stage 2 review reel, the continuous performance test and the contact sheet from rendered frames.
import json, subprocess, os, glob
from PIL import Image, ImageDraw, ImageFont
B = '/home/claude/work/s2'; R = f'{B}/reel'; OUT = f'{B}/pkg'
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
PR = json.load(open(f'{B}/stage2_presets.json'))
clips = [c for c in json.load(open(f'{B}/build/stage2_clips.json'))['clips'] if not c['name'].startswith('_REF_')]
fam_order = ['A_SARCASTIC', 'B_CONFUSION', 'C_CONVERSATION', 'D_FRUSTRATION', 'E_SURPRISE', 'F_TIMING', 'COMBO', 'WALK']
pos = {c['name']: i for i, c in enumerate(clips)}; clips.sort(key=lambda c: (fam_order.index(c['family']), pos[c['name']]))
def intent(n):
    if n in PR['presets']: return PR['presets'][n].get('intent') or PR['presets'][PR['presets'][n]['mirror_of']]['intent'].replace('left', 'right')
    if n in PR['combos']: return 'combo: ' + ' + '.join(p for p, _ in PR['combos'][n]['place'])
    w = PR['walk'][n]; return f"walking ({w['segment']}): " + ' + '.join(p for p, _ in w['place'])
def run(a): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.makedirs(f'{B}/seg', exist_ok=True); lst = []
fb, fr = ImageFont.truetype(F, 30), ImageFont.truetype(FR, 19)
for i, c in enumerate(clips):
    n = c['name']; fam = c['family'].split('_', 1)[-1]
    card = Image.new('RGB', (540, 960), (38, 40, 44)); d = ImageDraw.Draw(card)
    d.text((270, 430), n, font=fb, fill='white', anchor='mm'); d.text((270, 478), f'{fam}  ·  {i + 1}/{len(clips)}', font=fr, fill=(190, 190, 195), anchor='mm')
    card.save(f'{B}/seg/card.png')
    run(['ffmpeg', '-y', '-loop', '1', '-framerate', '30', '-i', f'{B}/seg/card.png', '-frames:v', '12', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', f'{B}/seg/{i:02d}a.mp4'])
    first = sorted(glob.glob(f'{R}/{n}_*.png'))[0]; start = int(first.rsplit('_', 1)[1][:-4])
    open(f'{B}/seg/t1.txt', 'w').write(n); open(f'{B}/seg/t2.txt', 'w').write(intent(n))
    vf = (f"drawbox=y=0:w=iw:h=84:color=black@0.55:t=fill,"
          f"drawtext=fontfile={F}:textfile={B}/seg/t1.txt:x=(w-tw)/2:y=14:fontsize=26:fontcolor=white,"
          f"drawtext=fontfile={FR}:textfile={B}/seg/t2.txt:x=(w-tw)/2:y=50:fontsize={min(15, int(15 * 56 / max(len(intent(n)), 1)))}:fontcolor=white@0.9,"
          f"drawtext=fontfile={FR}:text='MC_01 v3  ·  UB Stage 2':x=14:y=h-30:fontsize=14:fontcolor=black@0.55")
    run(['ffmpeg', '-y', '-framerate', '30', '-start_number', str(start), '-i', f'{R}/{n}_%04d.png', '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast',
         '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30', f'{B}/seg/{i:02d}b.mp4'])
    lst += [f"file '{B}/seg/{i:02d}a.mp4'", f"file '{B}/seg/{i:02d}b.mp4'"]
open(f'{B}/seg/list.txt', 'w').write('\n'.join(lst) + '\n')
run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', f'{B}/seg/list.txt', '-c', 'copy', f'{OUT}/MC01_v3_UB_stage2_review_reel.mp4'])
# continuous performance test (its own file, captions follow the active gesture)
n = 'PERF2_CONTINUOUS'; first = sorted(glob.glob(f'{R}/{n}_*.png'))[0]; start = int(first.rsplit('_', 1)[1][:-4])
caps = []
for p, t in PR['combos'][n]['place']:
    L = PR['presets'][p]['length'] if 'length' in PR['presets'][p] else PR['presets'][PR['presets'][p]['mirror_of']]['length']
    caps.append(f"drawtext=fontfile={F}:text='{p}':x=(w-tw)/2:y=44:fontsize=22:fontcolor=white:enable='between(t,{t},{t + L - 0.25})'")
vf = (f"drawbox=y=0:w=iw:h=84:color=black@0.55:t=fill,drawtext=fontfile={FR}:text='Continuous performance test (idle breathing underneath)':x=(w-tw)/2:y=14:fontsize=15:fontcolor=white@0.9,"
      + ','.join(caps))
run(['ffmpeg', '-y', '-framerate', '30', '-start_number', str(start), '-i', f'{R}/{n}_%04d.png', '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
     '-pix_fmt', 'yuv420p', '-r', '30', f'{OUT}/MC01_v3_UB_stage2_performance_test.mp4'])
# contact sheet: the key pose (45 % into the clip) of every preset, 6 per row
pres = [c for c in clips if c['name'] in PR['presets']]
W, H = 180, 320; cols = 6; rows = (len(pres) + cols - 1) // cols
S = Image.new('RGB', (W * cols, (H + 24) * rows), 'white'); d = ImageDraw.Draw(S); fs = ImageFont.truetype(FR, 11)
for k, c in enumerate(pres):
    fs_ = sorted(glob.glob(f"{R}/{c['name']}_*.png")); im = Image.open(fs_[int(len(fs_) * 0.45)]).resize((W, H))
    x, y = (k % cols) * W, (k // cols) * (H + 24); S.paste(im, (x, y + 24)); d.text((x + 4, y + 6), c['name'], font=fs, fill='black')
S.save(f'{OUT}/MC01_v3_UB_stage2_contact_sheet.png'); print('ASSEMBLED', len(clips), 'clips')
