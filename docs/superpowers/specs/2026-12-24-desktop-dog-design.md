# Desktop dog: design (approved in conversation 2026-12-24)

**Why:** company and a bit of fun on the desktop. Never a chore, never a distraction.

**What:** a pixel-art tan pup (~64px tall, floppy ears, dark collar, tag in the theme accent)
that lives on the bottom edge of the screen, in front of windows.

- Alone: wanders, sits, wags, sniffs, scratches, yawns, with long pauses. Sleeps once the user is
  away; perks up on return.
- Click: happy wiggle and a heart. Drag: pick up; drops to the bottom on release.
  Double-click: throws a ball, which it fetches.
- Hidden during fullscreen. Never takes keyboard focus. No sound. Clicks pass through
  everywhere but the dog. Almost no CPU asleep. A command and a hotkey send it away / call it.

**Not doing:** hunger meters, chat, notifications, sound.

**Approaches:** (1) Omarchy shell plugin: no extra process, theme and idle built in. *Chosen.*
(2) Standalone Quickshell/Qt app: isolated, but another process to start and theme.
(3) XWayland pet such as oneko: poor scaling, no Wayland click-through control.

**My calls:** one dog on one screen (calling it moves it to the focused monitor); asleep after
120s idle, since the default screensaver starts at 150s; with animations turned off it stays put.
