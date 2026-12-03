# GPU render benchmark

**Purpose:** decide whether a machine can render one reel per day at the approved look. One command measures speed at the
final tier (1080×1920, 6 samples, painterly compositor) and compares 8 frames against the approved CPU reference.

The benchmark is read-only on protected assets. It writes only to `s6/episodes/EP_BENCH/` and `bench_out/`, and it never
approves anything: a GPU look is a candidate until the owner signs it off.

## Run it

Requirements: Ubuntu 24.04 (native, a cloud GPU instance, or WSL2), an NVIDIA driver, about 2 GB free, and GitHub access to this repo.

```bash
sudo mkdir -p /home/claude && sudo chown "$USER" /home/claude
gh auth login
git clone https://github.com/revelucide/reoddity-studio /home/claude/work
cd /home/claude/work && bash tools/restore.sh      # must end with VERIFY PASS
export PYTHONDONTWRITEBYTECODE=1
python3 tools/gpu_bench.py
```

It takes about 3 minutes to build the fixture, plus the render time.

## Read the result

`bench_out/BENCH_REPORT.md` shows:

- **Renderer:** the GPU Blender actually used. If it says `llvmpipe`, the GPU was not used. Fix the driver/EGL setup and re-run.
- **s/frame and speed-up** against the reference.
- **Projected hours** for EP001 (87.4 s), a 45 s reel and a 30 s reel. Daily output needs one reel inside an overnight budget of about 8 hours.
- **Look verdict** per frame (PSNR, SSIM, % of pixels off). `bench_out/compare/` holds reference | this machine | difference ×8 for each frame.
  - IDENTICAL: same pixels.
  - CLOSE: small differences. The owner reviews the side-by-sides before approving the machine.
  - DIFFERENT: not usable for production until the owner decides.

## Reference

`tools/bench_reference/` holds the 8 approved-look CPU frames and `reference.json` (device, s/frame, run-to-run noise floor),
rendered on the cloud workspace (2 CPU cores, Mesa llvmpipe). Regenerate only with the owner's approval:
`python3 tools/gpu_bench.py --reference`.
