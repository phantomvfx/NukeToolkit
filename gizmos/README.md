# gizmos/

Node-based tools built from groups of Nuke nodes — saved as `.nk`, **not**
`.gizmo`. See CLAUDE.md's "Nuke tool file format" convention for why: a
`.gizmo` is loaded by external reference and can go missing or mismatch on
render farm nodes; a `.nk` snippet embeds the whole Group directly into
whatever script imports it.

- One subfolder per tool (or a flat layout, as the work dictates).
- `AOV_Beauty.nk` � rebuild the beauty from Arnold AOVs (components or light groups) with per-pass
  gain/sat/clamp/blur, a residual add-back, a shw_all shadow grade and a difference view (Nuke 16, tested
  headless on synthetic layers; not checked on a real render). Built by `python/build_aov_beauty.py`,
  smoke test `python/smoke_aov_beauty.py`.
- `BulletHitDebris.nk` — particle debris chips + dust spray burst for a bullet
  hit on a table, 8-frame sim, placeable in 3D (Nuke 16, tested headless on a
  synthetic shot). Built by `python/build_bullet_hit_debris.py`.
- `CornerPinNudge.nk` — tracked CornerPin2D wrapped with static To/From
  nudge buttons, edge bleed and overscan limit (Nuke 16, untested in Nuke).
- `GunSmoke.nk` — particle emitter for the leftover smoke of a machine gun, in
  the plate's pixel space: animatable emitter position that can follow a
  Tracker (offset from a reference frame, "link selected Tracker" button), burst puffs
  per shot while firing plus linger wisps that decay after, rise, wind,
  turbulence, smoke-only premult output (Nuke 16 / NukeX, tested headless on a
  synthetic plate; not yet checked in the GUI). Built by
  `python/build_gun_smoke.py`, smoke test `python/smoke_gun_smoke.py`.
- `InjectionScar.nk` — procedural needle / injection mark on skin: puncture,
  redness ring and bruise halo graded through procedural mattes, so the plate's
  own grain survives (Nuke 16, tested headless on a synthetic plate and a real
  skin still; not yet checked in the GUI). Built by
  `python/build_injection_scar.py`, smoke test `python/smoke_injection_scar.py`.
- `MuzzleStrobe.nk` — strobe / flicker gate for a muzzle flash: N frames at
  exactly 100%, M dropout frames at exactly 0, the rest random
  `min + (1-min)*pow(random, curve)`, all driven by expressions (Nuke 16, tested
  headless; clipboard paste into the GUI confirmed on the first version). Built by `python/build_muzzle_strobe.py`, smoke test
  `python/smoke_muzzle_strobe.py`.
- Each tool should carry a short header comment: what it does, its inputs/
  outputs, the Nuke version it targets, and how to import it (`nuke.nodePaste`
  / File > Import Script — it won't appear in the node toolbar the way a
  `.gizmo` does).
