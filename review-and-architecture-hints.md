# Review and architecture hints: Asteroid Blaster for SailfishOS

For anyone reviewing the `sailfishos` branch: where the code comes from, how it is laid out, what is worth reading and what is boilerplate.

## Where the code comes from

The app is the AsteroidOS watch app on `main`. This branch forks from it at `7947938`, and its commits are the SailfishOS port. The reliable view of what the port changed:

    git diff 7947938 sailfishos -- qml src rpm '*.pro' '*.desktop'

Many port edits carry a `SailfishOS:` comment, but not all of them. Each commit message says what changed, why, and what was not checked, and ends with an LLMGD line grading it.

The port was written by an LLM (Claude), directed and tested by the author, who has not read the code. Everything here is a prototype until a reviewer owns it. That is the point of this file.

## Architecture

- `qml/harbour-asteroid-blaster.qml`: the Silica `ApplicationWindow`. It sizes `Dims` from the screen width, then loads the app (`game/main.qml`). When the app goes to the background, the same item is moved into the cover and scaled down, so the home screen tile shows it live. The same shell is used in all eight ports.
- `qml/game/Dims.qml` (the only one here; other ports also have `Label.qml`, `HighlightBar.qml`, `ValueCycler.qml` and more): small stand-ins for AsteroidOS's `org.asteroid.controls` and `org.asteroid.utils`, so the watch QML runs unchanged where possible. Each is a few dozen lines.
- `qml/game/main.qml` (about 2160 lines) is the game, in sections: balance block (~32), mutable state (~107), free flight state (~142), timers (~206), components (~467), scene (~619), HUD (~812), calibration (~957), pause (~1116), game over (~1197), game logic (~1320), free flight ship (~1446), UFO (~1501), power-ups (~1633), asteroid spawning (~1732), collision detection (~1866). The accelerometer is on only while the game timer runs (so not while paused) or during the calibration countdown after ENGAGE; the display is held on only while a round runs.
- `Ufo.qml`, `ScoreParticle.qml`, `DeathShader.qml`, `ExplosionShader.qml`: self-contained parts. The shaders are GLSL in `ShaderEffect`.
- `qml/game/GameStorage.qml`: QML singleton for high score and level, kept in dconf (`/apps/harbour-asteroid-blaster`). It replaced a C++ QSettings class with the same API.
- Packaging: pure QML, no binary. `Exec=sailfish-qml harbour-asteroid-blaster` (package `libsailfishapp-launcher`), the `.pro` is `TEMPLATE = aux` with plain `INSTALLS`, and the spec is `BuildArch: noarch` with an xz payload (rpm 4.14 on SailfishOS 3.4 can not unpack the zstd of newer SDKs).

- Free flight (2.2.0), all in `main.qml`: the world box (`worldLeft/Top/W/H`, the screen itself in Idle), the `worldView` container that scales the world layers by `zoom` (the HUD stays outside), `updateShip()` (tilt to thrust and brake, inertia, lead offset, zoom, effects and dust drifting with the world), `spawnLargeAsteroidInWorld()`, and the UFO path offset (`pathOffX/Y` in `Ufo.qml`). Tunables are the `ff*` values in the balance block. A dconf test hook (`/apps/harbour-asteroid-blaster/selftest/active`, `thrust`, `turn`) steers without tilting.

## Read these first

1. Collision detection and asteroid spawning (end of `main.qml`): the per-frame cost. On the C2 the game used about 0.85 of a core.
2. The scene and HUD sections in the port diff: the ship and HUD keep the watch proportions in a centred square, while the asteroid field uses the whole tall screen.
3. `GameStorage.qml`: records are never lowered (an assignment below the stored value is undone); free flight has its own records.
4. Free flight: `updateShip()` and the world-frame motion in `updateGame()`. Idle mode must stay exactly as before: in Idle the world box is the screen, the ship velocity, lead and zoom stay 0, 0 and 1, and the count multiplier is 1. Check that claim.

## Skim

Stand-ins, icons, `img/`, packaging. The stand-ins and `DeathShader.qml` have drifted slightly between the game repos (`Dims.qml` is the same in all four); each repo keeps its own copy on purpose.

## Worth questioning

- Balance: left tilted, the ship keeps turning and firing, and reached level 13 without input. That is an open design question (the author wants to reward input), not a bug report.
- Permissions: `Camera`, not `Sensors` (see the README). The camera is never opened.
- Records from before 2.1.0 are not migrated.
- Free flight: the pitch sign (away = thrust) is derived, not yet confirmed with a real tilt; all `ff*` values are first guesses; at full zoom-out effects and the ship shrink with the world (by design), which may be small on a Jolla 1; the pairwise asteroid check is still O(n²), now with an axis pre-filter.

## How it was tested

What the README and the commit messages record:
- 2.0.0 to 2.2.1: played by the author on his Jolla C2 (SailfishOS 5.1).
- 2.1.0: the noarch package installed and started without QML warnings on a Jolla C2 (5.1), the Jolla Tablet (4.6, x86) and a Jolla 1 (3.4, 32-bit ARM). A start check, not play.
- 2.2.0: free flight on the C2 through the dconf test hook, not by real tilt.
- The sensor and display gating after 2.2.1 is not yet checked on a device.

`tests/test_static.py` (`python3 -m pytest -q tests/`) checks without building: qmllint, the Qt 5.6 syntax traps, licence headers, that this file names every QML file, the version on the start screen against the spec, and the desktop file's sandbox section. Other on-device checks are listed in the commit messages.
