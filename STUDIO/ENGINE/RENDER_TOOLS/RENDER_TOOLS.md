# Render Tools

| Tool | Location | Use |
|---|---|---|
| Stage 6 render manager | `s6/engine/stage6_render_manager.py` | episode renders: tiers A/B, content-keyed per-frame cache, 50-frame chunks (bounds memory growth), single-process lock, ffmpeg assembly with burned captions, converted to and labelled BT.709 so phones and platforms show the rendered colours |
| Stage 5.1 renderer | `releases/ENV_WARM_STUDIO_v1.0/code/stage5_1_render.py` (locked copy) | resumable per-frame EEVEE render of one scene (approved GymDay workflow) |
| Stage 5 Workbench renderer | `s5/stage5_render.py` (frozen) | fast technical previews (non-final look) |
| ffmpeg / ffprobe | system | encoding (H.264 yuv420p, AAC), probing, loudness (`loudnorm`, `ebur128`), media QC |

## Measured costs (cloud CPU, 2 cores, Mesa llvmpipe)
| Configuration | Seconds per frame | 45 s episode | 87.43 s (EP001) |
|---|---|---|---|
| Tier A: EEVEE 540×960, 1 sample | 5.3–8 | ≈ 2.3 h | ≈ 4–5 h |
| Approved Stage 5.1 look: 540×960, 6 samples | 17–21 | ≈ 7 h | ≈ 14 h |
| Tier B: native 1080×1920, 6 samples | ≈ 42 | ≈ 16 h | ≈ 30 h |

## Measured on the GTX 1660 Super desktop (EP001 v15, 2026-12-21)
| Configuration | Seconds per frame | Whole EP001 reel (87 s) |
|---|---|---|
| Preview 540×960 | 0.9–1.05 | ≈ 70 min |
| **Final 720×1280** (owner decision, from EP002) | ≈ 1.3–1.6 | ≈ 1 h 45 min |

## Operating rules
- **Memory:** Blender memory grows about 30 MB per frame; one long process was OOM-killed at 6.1 GB. Keep the chunked mode.
- **Never upscale a preview and call it final.**
- **Tier B scales the painterly radius with resolution** (`painterly_scale_with_resolution`). This was flagged for your confirmation at the first native final.
- **Where renders run:** in the cloud or on the GTX 1660 Super desktop when it is connected. Save every finished MP4 to `C:\Users\Godwin\Videos\RENDERS` on the GTX 1660 Super desktop when it is connected (owner decision 2026-12-15; never the RTX 3050 laptop).
