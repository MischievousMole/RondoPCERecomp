# Contributing

Thanks for helping. Two rules come first:

1. **No game data, ever.** Don't commit or attach disc images, System Card dumps, save files, screenshots of copyrighted
   art beyond what an issue needs, or anything from `harness/native/` (generated from your own disc).
2. **Build from your own disc.** See the README: `RONDO_DISC=... RONDO_SYSCARD=... harness/build_player.sh linux|windows`.

## Reporting bugs
Use the bug report form. Attach `rondo.log` (it sits next to the exe) and say where in the game it happened.

## Code changes
- Keep the interpreter (`harness/cpu6280.c`) as the reference: native code must match it.
  Run a stage with `PCE_NATIVE=1 PCE_DIFFTEST=200` and check the last line says `0 fails`.
- New coverage: `tools/ovl_merge.py` + `tools/make_recipe.py` (see `docs/recompiler.md`). The recipe holds code maps and
  disc offsets only, never game bytes.
- One topic per pull request; describe what you tested.

By contributing you agree your changes are licensed under GPL-3.0 (see `LICENSE`).
