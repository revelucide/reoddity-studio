# Stage 6 multi-environment tests (sandbox only)

These tests never run against the production studio. They use a git worktree with assets restored
(`tools/fetch_assets.py --from-dir`), bind-mounted over `/home/claude/work` in a private mount namespace.

| File | Purpose |
|---|---|
| `build_fixture_package.py` | Builds `ENV_HOMEKIT_TESTFIXTURE` from the quarantined Home Kit (one room per `.blend`, env JSON + `marks`). Test only. |
| `overlay_registry.py` | Adds the four home rooms and negative-test entries to the **sandbox copy** of the registry, with a `TEST HARNESS` approval. Refuses to run outside a sandbox. |
| `EP_HOMEFIX/` | Four home rooms, one walk each. |
| `EP_MIX/` | Warm Studio office → fixture home living → Warm Studio gym. |
| `run_negative.py` | Refusal cases: unregistered, bad name, quarantined kit, wrong pinned hash, missing scene, incomplete record, script mismatch, tampered file, env JSON without marks. |
| `results/` | `test_results.json` and comparison sheets from the run on this branch. |

Run order (inside the sandbox): `build_fixture_package.py` → `overlay_registry.py` → runner `--until TECHNICAL_QC` on
`s6/fixtures/EP_BENCH`, `EP_HOMEFIX`, `EP_MIX` → `run_negative.py`.

The real Home Kit (`ENV_HOME_KIT_v0.1`, quarantined) is refused by Stage 6. It can only be used in production after it is
released as an approved package and the owner adds it to `s6/engine/stage6_environment_registry.json` in an approved PR.
