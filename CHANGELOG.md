# Changelog: Asteroid Blaster for SailfishOS

Newest first. The watch versions (v1.0 to v2.0) are in the README.

## 2.2.2 (2026-12-20)

- The accelerometer is on only during a round and during the
  calibration countdown, and the display is kept on only while a round
  runs. The start screen, pause and game over may now blank as usual
  (as in Dodger).
- Removed a test hook that waited for a C++ property no longer set.
- CHANGELOG, README Credits, review hints brought up to date,
  tests/test_static.py.

## 2.2.1 (2026-10-07)

- The level number no longer shows through the game over screen.
- Jolla Store listing and assets in `store/`.

## 2.2.0 (2026-10-07)

- Free flight mode next to the original one (now called Idle): thrust
  and brake by tilting forward and back, a camera that follows the ship,
  zoom with speed, a world twice the screen in each direction.
- In free flight the UFO fires back.
- Start screen with cover art: choose the mode, then ENGAGE starts the
  calibration; the screen fades into the game. Game over screen in one
  centred column with the same art.

## 2.1.0 (2026-10-06)

- Pure QML: one noarch package for every SailfishOS device from 3.4 up,
  run by `sailfish-qml`. Records move to dconf; older records are not
  carried over.
- Camera permission instead of Sensors, which the Jolla Store refuses.

## 2.0.0 (2026-10-05)

- First SailfishOS version of the 2.0 watch game: the ship and HUD in a
  centred square, the asteroid field on the whole tall screen, a
  playable cover, sandboxed, haptics through QtFeedback.
