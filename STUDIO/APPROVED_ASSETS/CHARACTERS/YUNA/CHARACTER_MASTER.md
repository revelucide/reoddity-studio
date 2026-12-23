# YUNA V4.1: Character Master

| Field | Value |
|---|---|
| Asset ID | `YUNA-MASTER` |
| Status | **Approved, immutable** by owner decision of 2026-12-23. In force in this library once the owner merges this record |
| Production state | Modeling complete. Static model: no rig, shape keys or animation |
| Role | Canonical design and visual reference for Yuna |
| Rollback | V4, kept separately and unchanged (hashes in [PROTECTED_FILES.md](PROTECTED_FILES.md)) |
| MC number | Not assigned by the owner |

## Locked by the owner
Facial identity, facial proportions, facial geometry, hairstyle and silhouette, hair coloration, skin complexion, body proportions, character height, corporate outfit, accessories, footwear, overall visual aesthetic.

## Model facts (measured on the approved GLB)
- 14 mesh objects, 1,068,102 triangles, height 1.6279 m.
- 39 textures in use, packed in the .blend files. 17 older V4 images are packed as well.
- The .blend files are self-contained. The GLB uses a lighter garment subdivision and carries no subsurface scattering or lights.

## Rules for future work
1. Never open and re-save an approved file. Copy `Yuna_V4_1_MASTER.blend` into a new, separately named working folder and record its hash there.
2. Topology optimization, facial components, rigging and animation must keep the approved visual identity. Each result is a new candidate until the owner approves it.
3. No further cosmetic revisions.
4. **Rigging and animation are not authorised yet.**

## Not usable in episodes yet
Yuna is deliberately not in `library/characters/library_characters.json`. Stage 6 loads approved entries from that file as rigged cast members, and Yuna has no rig. She joins it after an approved rig, following [NEW_CHARACTER_PLAYBOOK.md](../../../DOCUMENTATION/NEW_CHARACTER_PLAYBOOK.md).

## Source
The head, hair base and face texture derive from an owner upload (sha256 `0a2a28a1ae131a810f078638344084b446b85074adcf002158e390e11e9858a8`). Origin and licence: **UNKNOWN** (Q19). The body derives from the MakeHuman base mesh and targets (CC0).
