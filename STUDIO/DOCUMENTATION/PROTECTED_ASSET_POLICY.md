# Protected Asset Policy

## What is protected
Everything listed as approved, released or frozen in [`../APPROVED_ASSETS/ASSET_REGISTRY.md`](../APPROVED_ASSETS/ASSET_REGISTRY.md):
- **MC_01 v3 master:** geometry, skin weights, 22-bone skeleton, materials, 20 textures, the T2 shirt-hem correction
- accepted locomotion and IK scripts
- Stage 1, Stage 2 and Stage 3B libraries (incl. the 34 face shape keys in the face candidate files)
- Stage 4, 4.1 and 5 engines (frozen manifests)
- the whole ENV_WARM_STUDIO_v1.0 release
- the GymDay Stage 5.1 final video

## Never
- Modify, overwrite, re-save, rename, move or delete a protected file. Re-saving a `.blend` changes its hash even when nothing visible changes.
- Change Joe's mesh, rig, weights, proportions, clothing, materials or textures.
- Rewrite approved motion clips; change accepted facial limits; add facial bones or unapproved shape keys; create MC_01 v4 or v4-Face without approval.
- Recreate, regenerate or "replace" a texture. Relink to the packaged copy instead.
- Merge Joe and Warm Studio into one package.
- Use a protected file to hide a defect.
- Trust a filename over the registry.
- Invent paths, versions, checksums or approval dates.

## Always
- **Verify before work:** check the frozen manifests (`frozen/*.sha256`) and the ENV release manifest. Stage 6 does this at ASSET_RESOLUTION.
- **Work on copies:** episode-local or versioned working copies. Stage 6 stages relinked copies of the release scenes under `s6/episodes/<EPID>/scenes/staging/` and never saves back.
- **Changes are new versions:** a needed change to a protected asset becomes a new candidate version, approved separately.
- **Record uncertainty:** write it in the registry (UNKNOWN / NOT VERIFIED) instead of resolving it with an unauthorised change.

## How protection is enforced
- Frozen SHA-256 manifests (9 files under `frozen/`), all verified OK on 2026-12-02.
- The ENV release manifest (983 files) and its zip hash.
- Package hash files: `s2/pkg/STAGE2_ASSET_HASHES.json`, `s3b/pkg/STAGE3B_ASSET_HASHES.json`.
- Read-only permissions on `MC01_v3/` and the release folder. The cloud workspace runs as an admin account that can override them, so **the hashes are the real lock.**
- The character fingerprint check in Stage 5.1/6 compiles (mesh, materials and real texture paths must be unchanged).

## Known gaps
- **Stage 2 has no frozen manifest.** Its own hash file verifies.
- **Joe's 20 textures are not in any frozen manifest.** Their hashes were computed on 2026-12-02 and match the original upload byte for byte.

Freezing these into manifests would be a documentation-only action, but it adds files under `frozen/`, so it waits for your OK.
