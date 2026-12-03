# MC_01 asset hash comparison: v2 (approved master) vs v3 (candidate)

## File SHA-256
| File | v2 (unchanged, verified) | v3 candidate |
|---|---|---|
| GLB | `9d956f0984cb46feddd387422ae2cd888fd4c1ac2729048083b543176f73bd51` | `51fba7adb697c30d59b220871552285ff96e97b9972855dcb3a05f816bf001de` |
| Blender source | `210b44d964707dacef1652b9ecd5e1a4daa08673a1d7f2699a862a1726f4fd7a` | `9075078f90279dfd34b6fb310410c8a194e4a7751a4dd732e53cb558ffe3e5c7` |
| FBX | `cd7b0edd39ed87554572cbb9b1d64d293e6fa22dc1ec78b6ab1f06110f4bc22d` | `a26756b0ca5c123aa55375b0b7d02732a3b6660cc8fc0a49bbffddc5621febcf` |

v2 frozen-hash verification (frozen at v2 approval):
```
out3/Joe_rigged.glb: OK
out3/Joe_rigged.fbx: OK
out3/Joe_rigged.blend: OK
ik.py: OK
ik_checks.py: OK
transfer2.py: OK
anim.py: OK
checks.py: OK
```

## Content comparison (per mesh, v2 -> v3)
| Mesh | Topology | Positions | UVs | Material assignment | Materials | Skin weights |
|---|---|---|---|---|---|---|
| Arms | same | same | same | same | same | same |
| Eyes | same | same | same | same | same | same |
| Face | same | same | same | same | same | same |
| Hair | same | same | same | same | same | same |
| Legs | same | same | same | same | same | same |
| Mouth | same | same | same | same | same | same |
| Shoes | same | same | same | same | same | same |
| Shorts | same | same | same | same | same | same |
| TShirt | same | same | same | same | same | **changed** |

Armature rest pose: same · Texture images: same

TShirt: 144 of 1085 vertices re-weighted, all 0.0-8.94 cm above the hem bottom (limit 9 cm).

GLB note: in the exported GLB the re-weighted TShirt vertices differ in position by <= 0.19 micrometres (glTF float encoding of skinned vertices). Topology, UVs and materials are identical; the source .blend positions are bit-identical.
