# Desktop Dog Implementation Plan

**Goal:** the plugin in `../specs/2026-12-24-desktop-dog-design.md`, executed natively in one session.
**Architecture:** `tools/make_sprites.py` draws `assets/dog.png` + `Frames.js`; `Brain.js` is pure
behaviour (state, dt, env, rand), tested with node; `Service.qml` owns the overlay, input, idle, IPC.

- [x] 1. Sprites: every animation drawn, contact sheet looked at.
- [x] 2. Brain, test-first: wander stays in bounds; pet; hold/drop lands on floor; fetch returns
      the ball; sleeps when away and wakes; tick interval is slow when still.
- [x] 3. Service.qml: click-through mask, hidden on fullscreen, IPC `toggle/call/away/pet/fetch/status`.
- [x] 4. Install (symlink), hotkey, screenshot on the real desktop, CPU measurement.

**Review focus:** screen resized while dog is near the edge; ball thrown at an edge; picked up while
asleep or mid-fetch; user goes away mid-fetch; plugin reload leaves no second dog.
