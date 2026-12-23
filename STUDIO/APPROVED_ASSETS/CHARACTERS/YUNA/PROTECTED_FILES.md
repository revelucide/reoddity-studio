# YUNA V4.1: Protected Files

**Do not edit, move, rename or re-save any file listed here.** The binaries are not in this repository. They are in the project's file storage, under `characters/yuna/`.

## Approved files
| File | SHA-256 |
|---|---|
| `Yuna_V4_1_MASTER.blend` | `24c90718244ea1082c979624ad777041bf66147dba5db3c432b2a2ccc4bb6f7c` |
| `Yuna_V4_1_FINAL.blend` | `ad5b73c1be7c62e8c556216495650f426d32f85045a823f7e5750af3644a6de3` |
| `Yuna_V4_1.glb` | `c9bf3505cee948d4e1930bae2b0e98a890f699ac5190a2867f6dbd32ad6738cd` |

All 278 archived files (textures, scripts, renders, boards, QA, approval record) are listed in [YUNA_V4_1_SHA256SUMS.txt](YUNA_V4_1_SHA256SUMS.txt), sha256 `2f99bda0224905ade79a0b34f0c22e5803f2f8db1f7ae0bd1d026b332cf22fb9`.

## Sealed archive: `characters/yuna/approved/`
| File | SHA-256 |
|---|---|
| `YUNA_V4_1_APPROVED_1of3_MASTER.zip` | `ddb2e306a15cf8b42c585de5fb26b69064cb435909655d92b8f1a6cdd28236b7` |
| `YUNA_V4_1_APPROVED_2of3_FINAL_GLB.zip` | `d0986fe64ca7016fcbdb1617c77debd47293906b1805f8900e912783c18c105a` |
| `YUNA_V4_1_APPROVED_3of3_TEXTURES_SCRIPTS_RENDERS_QA.zip` | `a1461761e0c5daa94b2ad329be07998eafa86feefd01bda4523fcee32203c7ef` |

To check it, unzip all three into the same folder and run `python3 verify_archive.py` inside `YUNA_V4_1_APPROVED/`. Checked this way from the stored copies on 2026-12-23: 278 files, PASS.

## Rollback: V4, `characters/yuna/v4_polished/`
| File | SHA-256 |
|---|---|
| `Yuna_V4_MASTER.blend` | `a1a84c2584c6c98151f434810db9ec1aa0707460d0413ee3dbdd99f26269f420` |
| `Yuna_V4_FINAL.blend` | `d4b04c34cfbcab14494592031a4f8293835efb49b097bc6458ff499d44cf8f52` |
| `Yuna_V4.glb` | `6a52355832cc37620dccbaf162f505573eee5af66b01a5a65a3b5cf63d95d0cd` |

## What enforces this
- The hashes are the lock. The file storage can't make files read-only.
- CI fails any pull request that changes this folder without the owner's `approved-change` label.
