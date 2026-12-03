# ENV_WARM_STUDIO_v1.0 — Texture Manifest

**41 texture files are packaged; 39 are referenced** by the two approved scenes (verified 2026-12-02 by opening both scenes read-only).
The 2 unreferenced files are Stage 5 poster paintings superseded by the Stage 5.1 repaint. They are kept because they are part of the locked release.
Character textures are **not** in this package: they belong to MC_01 v3 (`MC01_v3/textures/`, see the Joe PROTECTED_FILES).

## Texture paths and relinking (read before assuming anything is missing)
- The approved `.blend` files are stored byte-for-byte, so they still point at the original working folders (`s5/assets/textures`, `s51/assets/textures`, `MC01_v3/textures`).
- Every environment texture they use is in the release `textures/` folder with an identical filename and hash. See `releases/ENV_WARM_STUDIO_v1.0/RELINK_TEXTURES.md`.
- Stage 6 already does this automatically: an episode-local staging copy, relinked by filename, every image verified to resolve. It never saves into the release.
- **Never recreate or replace a texture.** If one looks missing, relink to the packaged copy first.

| Packaged path | SHA-256 | Referenced by approved scenes |
|---|---|---|
| `textures/stage5/belt_767d43872f0d3fc8.png` | `1563655f1e5ded1a3deecf410e5b80701095a5cf1b0a38cbe519e2f88fa6616f` | yes |
| `textures/stage5/flat_137073ee596cf95a.png` | `fe09e036616f42e1ab31a5cacc595114e54588ba80e9c6cc2074e40b0ee161ec` | yes |
| `textures/stage5/flat_19fc45996d8991c8.png` | `58ef058a630fac319a7673415083deeb07bac0191474c24f0dd388b9e18d6e29` | yes |
| `textures/stage5/flat_2e9804050d9e070a.png` | `550de3c4dfb90dc057cb0e7399155240a58c030b6e43b5e91465e94795632823` | yes |
| `textures/stage5/flat_44e7a377617b1993.png` | `1579adea16558317b70a05882e81d1f9fc919bb0cff114ce643611314fb24536` | yes |
| `textures/stage5/flat_69a224a242c60f61.png` | `c184ccd3983b4befc8f282f6009c673922228bfdc0a7a24579ed64b5fa626721` | yes |
| `textures/stage5/flat_7d37398d13eb71cf.png` | `9abc687d744cf64766fca9341b4086d1c166138498664cdba6f3f83fa8ca5e0e` | yes |
| `textures/stage5/flat_82af2a3e668a8ea2.png` | `47c4e7da18b6054342f6a375c74a60d5972676e905c2622d2c69e347aee28265` | yes |
| `textures/stage5/flat_84799af856f2ebad.png` | `fc700afab3ca7a2abc20fb033bc134fe0cee13e70686659a27ba332cd976d24f` | yes |
| `textures/stage5/flat_9671d25f63db8c08.png` | `8109dc3b844b0b6c36d7b49f13fb8151afe8a9a5819ab3c1847ce8cddd45061f` | yes |
| `textures/stage5/flat_9ef0f09095352c99.png` | `8b3631a10f915464e67986516f41dbfae8ebbaf386d7f3db698b26f579df41c3` | yes |
| `textures/stage5/flat_b1514846b2b7d884.png` | `e7f9d8eabf55fb5484405dd385486eb95690d8ba4f0b69c77c56cc63539634a7` | yes |
| `textures/stage5/flat_ca69c263856f0aa9.png` | `09aa2e67aba0926d17811e982e7d2f416745eca8a1bfa9082f66d8141f75fe04` | yes |
| `textures/stage5/flat_d501cfd7fb600160.png` | `8e424be6b68f69fa3532aafb5c9e0d8a70443845d26ca582472a35cd4283327a` | yes |
| `textures/stage5/flat_e2e486415e29f419.png` | `2925c6932464bfc1f67df2edf19bfd68892da044ff28fd2cd89ebbb90209b84f` | yes |
| `textures/stage5/flat_e7b52f6f8811bd83.png` | `aed1910b96bc1c335b8c863068700e9b248819a8bc085a2d43a2e5e801c762ca` | yes |
| `textures/stage5/flat_ee189bccb0a82bc4.png` | `0eee42d937bc81b578c48d540916dc68bb8fbfa245ae671aaa1f81b2de6ba98e` | yes |
| `textures/stage5/flat_faf32bd09301e830.png` | `9dcb367625ec3a39060a8ebcef247dd326413aeb157f13738f86b09f697b3c07` | yes |
| `textures/stage5/flat_ff51a43cbc55d389.png` | `151fcc56fba4d5a281d3b570b8979d3e4ab6f65abc62b4b1aeee434eeb8c64b5` | yes |
| `textures/stage5/floor_tiles_27bc375466f3d89c.png` | `47bedd3cb4144e8f8f8551d2bd62725d09c84b7f5bde0cb751f8c4abc539e144` | yes |
| `textures/stage5/floor_tiles_8c3e1d6df542c9c9.png` | `7f24d421ef489f3bc7b2e06984cd36cc6b892287c7ff0fb557e4c5b3ad0fe94e` | yes |
| `textures/stage5/mirror_9e21e05abb7c4ef0.png` | `3e80825f39245865bbc18923475f247fa533ac31547d5cfd3d354c2d0e31704e` | yes |
| `textures/stage5/poster_08c56f7a70c4551e.png` | `7f5d06a406ac74c2ef5525d37d556180b979cf67e785cda62bab505079dddb0a` | yes |
| `textures/stage5/poster_10c995ff38afe604.png` | `cac89f5278ec7c0efd149cc9752652d213eceaadf9967631175bbdaab578afaa` | yes |
| `textures/stage5/poster_c737e192c55110df.png` | `ba8f1a9b959453c3e66c2edf1aff1f96430778b1543a8af2398c5589c7ee5144` | yes |
| `textures/stage5/sign_3e0453e6e8b8c109.png` | `9e2bffa56a66e1c711e50b614e4a53a9f06ba9c5efddce50fc3ed78fa31be9a5` | yes |
| `textures/stage5/sign_cb89017e4f34d51f.png` | `c90597c41f0150c003c377c4b97c89d28db6186cf6f0dc7852ed6d43ca5440aa` | yes |
| `textures/stage5/sky_city_61eea352a81419c6.png` | `fed034a05b65e70a161ecd218924bf8a98caf1b6a30fe0b224e317faab41ba62` | yes |
| `textures/stage5/wall_2822b7c2a25ae42c.png` | `adf0d990eb3130ec2c747118cbcec60f0516c1d78aa68cadaa8ec1fef30c6632` | yes |
| `textures/stage5/wall_9cb8f909ebe3ea27.png` | `bdd568120b9c1f64445e3e5a9d4963d2586e9292bc1a5c8964f0410b63d6c8ca` | yes |
| `textures/stage5/wall_bda6718db712bfad.png` | `a96039519168bd1e59f575e748b2f62c5a82de1a8c7a25fad2bcd4f0a754e395` | yes |
| `textures/stage5/wall_f4a6ba62de1e62a0.png` | `f52029a2468b4db23946927001f1709b98ab875566cb030f932fcc2eafe3b1d7` | yes |
| `textures/stage5/wood_02c09dc862f001b0.png` | `8633e4e2a9f1d4fdb01e9b42a82bea1f2b4877a7d8fbdcf0742a8f4f40a8980d` | yes |
| `textures/stage5/wood_3f033aa832fbce52.png` | `ebb62f0780f3df7be5770276947f50c353eab55c34cb954e44f3a0e9c110c542` | yes |
| `textures/stage5/wood_5f470299a825bdec.png` | `2349c1bd693300c5169400ae0a8cccab07513c40e84763b26e6d10887601e6a9` | yes |
| `textures/stage5_1/poster_0fbe2e876ba80045.png` | `afb35b6e55b5d78c481424f9de6190589305888c0346a4aaa29b097f8fc4706c` | yes |
| `textures/stage5_1/poster_5d5e7322120d5329.png` | `71466018be2310e3c477799d57382715a3e6220091ebe4e836bd793adecaf40e` | yes |
| `textures/stage5_1/poster_62e3b9ef5443ff86.png` | `8c03bd460a21ff05dd981b92ebbd317666909621283b5ed105f927bb1578ddb0` | no (superseded poster) |
| `textures/stage5_1/poster_6639b9c33b45df45.png` | `635694e4b7e0e8a238cf37c73e52779bd2e0ff2cc8f1f971daa90a7a71c8e97a` | yes |
| `textures/stage5_1/poster_922f2d177ccdf1a5.png` | `3ceec3161a02d5d2bd7fcb4475e316108c9a0b8a4ef2d96a79b9c02f805a500c` | no (superseded poster) |
| `textures/stage5_1/sign_33bc731527adba2c.png` | `e8e460a6caa2b99d583fb2caee78fa5be049f8b462256d7e2050de26ccb290be` | yes |
