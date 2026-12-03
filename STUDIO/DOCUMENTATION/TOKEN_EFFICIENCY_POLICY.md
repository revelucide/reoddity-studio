# Token Efficiency Policy

**Rule zero:** efficiency never lowers visual quality, accuracy or QC standards.

## Claude should
1. **Read `STUDIO/MASTER_CONTEXT.md` first.** Then load only the documents the task needs.
2. **Check `APPROVED_ASSETS/ASSET_REGISTRY.md`** (and `asset_inventory.json` for hashes) before searching the disk or recreating anything.
3. **Reuse approved assets:** Joe, the clip libraries, Warm Studio, engine modules. Prefer reuse over new animation.
4. **Don't repeat discovery.** The inventory is current as of its date. Re-verify with the manifests (`sha256sum -c`), not by re-exploring.
5. **Use scripts for deterministic work:** validation, timing maths, hashing, QC, encoding. Claude's judgement goes to story, directing, ambiguous failures and visual review.
6. **Cache and checkpoint:**
   - Stage 6 stage keys
   - per-scene compile keys
   - take cache
   - content-keyed render cache (survives byte-different recompiles)
   - per-frame render checkpoints
7. **Resume, don't restart.** Re-render only invalidated frames. Never full-episode re-renders for isolated fixes.
8. **Don't rebuild unrelated systems.** Stage 6 orchestrates Stages 4–5.1; it doesn't rewrite them.
9. **Summarise logs programmatically.** Don't inspect unchanged frames again. Use contact sheets for visual review.
10. **Keep reports concise but complete:** results, evidence paths, open decisions.

## Practical patterns
- **Verify everything quickly:** `cd /home/claude/work/<base> && sha256sum -c --quiet ../frozen/<name>.sha256`. The bases are in `s6/engine/stage6_dependency_manager.py` (`FROZEN`).
- **Episode status:** `python3 -I s6/engine/stage6_episode_runner.py status s6/episodes/<EPID>`.
- **Visual review:** one frame per shot plus every cut and punchline, from the actual MP4.
