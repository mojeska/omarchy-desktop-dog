# Desktop Dog

![A pixel-art Brittany walking, barking, jumping and rolling](preview.gif)

A little Brittany that lives on the bottom edge of your screen, as a plugin for the Omarchy shell.
It wanders, sits, sniffs and scratches, naps when you're away, and hides when a window is fullscreen.
Clicks pass through everywhere except on the dog. When the dock comes out along the bottom, it hops on top.

## Install

    omarchy plugin add https://github.com/mojeska/omarchy-desktop-dog.git --enable

## Play

- **Click** to pet it, **drag** to pick it up, **double-click** to throw a ball.
- **Tricks:** now and then it plays dead, stands on its hind legs, chases its tail, jumps, or runs
  and trips into a roll. Ask for one with `omarchy-shell desktop-dog trick dead|beg|spin|dash|jump`.
- **Bones:** about once an hour a bone beams in. It fetches it, has a good chew, and the bone beams away.
  Send one with `omarchy-shell desktop-dog bone`, or stop them with `omarchy-shell desktop-dog bones off`.
- **Hide it** for a presentation or some peace with `omarchy-shell desktop-dog away`, and `call` it back.
  It beams out and in, like on a certain starship, with a sound you can turn off with
  `omarchy-shell desktop-dog beamSound off`. Do Not Disturb silences it too.
  It stays away until called, even after a restart. It also leaves by itself while a window is fullscreen or
  Do Not Disturb is on; for the second, `omarchy-shell desktop-dog dnd off` keeps it around.
- **Notifications** get two barks. Change it with `omarchy-shell desktop-dog barking on|silent|off`.
  It keeps quiet for notifications held back by Do Not Disturb, and while it's asleep or busy.
- **The dock:** it hops on top when the dock comes out. The dock doesn't say when that is, so the
  plugin checks the pointer five times a second while there is input, which costs roughly half a percent of
  one CPU core. Turn that off with `omarchy-shell desktop-dog docking off`, and the dog walks in front of the dock instead.
- **Watching:** at rest, it follows the pointer with its head, and looks up at your window while you
  type or scroll. After a while it gets bored. It costs just under one percent of a
  CPU core while it watches. Turn it off with `omarchy-shell desktop-dog watching off`.
- Everything else: `omarchy-shell desktop-dog toggle|call|away|pet|fetch|bark|status`

There is one dog. Calling it brings it to the screen you're on.

## Optional extras

The plugin never edits your configuration. If you'd like these, add them yourself.

A hotkey to send it away or call it back, in `~/.config/hypr/bindings.lua`:

    o.bind("SUPER + ALT + D", "Desktop dog", "omarchy-shell desktop-dog toggle")

Switches for all of it under Trigger > Toggle, in `~/.config/omarchy/extensions/omarchy-menu.jsonc`:

    "trigger.toggle.dog": {"icon":"󰩃","label":"Dog"},
    "trigger.toggle.dog.show": {"icon":"󰩃","label":"Show","checked":"[[ $(omarchy-shell desktop-dog isHere) == on ]]","action":"omarchy-shell desktop-dog call"},
    "trigger.toggle.dog.hide": {"icon":"󰩃","label":"Hide","checked":"[[ $(omarchy-shell desktop-dog isHere) == off ]]","action":"omarchy-shell desktop-dog away"},
    "trigger.toggle.dog-dnd": {"icon":"󰩃","label":"Dog Minds Do Not Disturb"},
    "trigger.toggle.dog-dnd.on": {"icon":"󰩃","label":"On","checked":"[[ $(omarchy-shell desktop-dog isDnd) == on ]]","action":"omarchy-shell desktop-dog dnd on"},
    "trigger.toggle.dog-dnd.off": {"icon":"󰩃","label":"Off","checked":"[[ $(omarchy-shell desktop-dog isDnd) == off ]]","action":"omarchy-shell desktop-dog dnd off"},
    "trigger.toggle.dog-beam": {"icon":"󰩃","label":"Dog Transporter Sound"},
    "trigger.toggle.dog-beam.on": {"icon":"󰩃","label":"On","checked":"[[ $(omarchy-shell desktop-dog isBeamSound) == on ]]","action":"omarchy-shell desktop-dog beamSound on"},
    "trigger.toggle.dog-beam.off": {"icon":"󰩃","label":"Off","checked":"[[ $(omarchy-shell desktop-dog isBeamSound) == off ]]","action":"omarchy-shell desktop-dog beamSound off"},
    "trigger.toggle.dog-bones": {"icon":"󰩃","label":"Dog Bones"},
    "trigger.toggle.dog-bones.now": {"icon":"󰩃","label":"Send One Now","action":"omarchy-shell desktop-dog bone"},
    "trigger.toggle.dog-bones.on": {"icon":"󰩃","label":"On","checked":"[[ $(omarchy-shell desktop-dog isBones) == on ]]","action":"omarchy-shell desktop-dog bones on"},
    "trigger.toggle.dog-bones.off": {"icon":"󰩃","label":"Off","checked":"[[ $(omarchy-shell desktop-dog isBones) == off ]]","action":"omarchy-shell desktop-dog bones off"},
    "trigger.toggle.dog-barking": {"icon":"󰩃","label":"Dog Barking"},
    "trigger.toggle.dog-barking.on": {"icon":"󰩃","label":"On","checked":"[[ $(omarchy-shell desktop-dog isBarking) == on ]]","action":"omarchy-shell desktop-dog barking on"},
    "trigger.toggle.dog-barking.silent": {"icon":"󰩃","label":"Silent","checked":"[[ $(omarchy-shell desktop-dog isBarking) == silent ]]","action":"omarchy-shell desktop-dog barking silent"},
    "trigger.toggle.dog-barking.off": {"icon":"󰩃","label":"Off","checked":"[[ $(omarchy-shell desktop-dog isBarking) == off ]]","action":"omarchy-shell desktop-dog barking off"},
    "trigger.toggle.dog-dock": {"icon":"󰩃","label":"Dog on Dock"},
    "trigger.toggle.dog-dock.on": {"icon":"󰩃","label":"On","checked":"[[ $(omarchy-shell desktop-dog isDocking) == on ]]","action":"omarchy-shell desktop-dog docking on"},
    "trigger.toggle.dog-dock.off": {"icon":"󰩃","label":"Off","checked":"[[ $(omarchy-shell desktop-dog isDocking) == off ]]","action":"omarchy-shell desktop-dog docking off"},
    "trigger.toggle.dog-watching": {"icon":"󰩃","label":"Dog Watches"},
    "trigger.toggle.dog-watching.on": {"icon":"󰩃","label":"On","checked":"[[ $(omarchy-shell desktop-dog isWatching) == on ]]","action":"omarchy-shell desktop-dog watching on"},
    "trigger.toggle.dog-watching.off": {"icon":"󰩃","label":"Off","checked":"[[ $(omarchy-shell desktop-dog isWatching) == off ]]","action":"omarchy-shell desktop-dog watching off"},

## Remove

    omarchy plugin remove io.github.mojeska.desktop-dog
    rm -f ~/.local/state/omarchy/settings/desktop-dog-{here,dnd,beam-sound,bones,barking,docking,watching}

Then take out any of the optional extras you added.

## Good to know

- **Needs** nothing beyond Omarchy. The sounds play through `pw-play`, which is part of PipeWire.
- **Privacy:** no network access. To notice notifications it watches the shell's own
  `~/.local/state/omarchy/notifications/live.json`, and uses only the time each one arrived.
  That file isn't a public interface, so an Omarchy update could stop the barking until this is updated.
- **Typing:** it only knows that there is input while the pointer is still, and which window has focus.
  It never sees which keys you press, and nothing tells it where the text cursor is.
- **Do Not Disturb** is read from `~/.local/state/omarchy/notifications/quiet.json`, which isn't a public
  interface either.
- **Your own bark:** replace `assets/bark.wav` with any short WAV.

## Development

`Brain.js` is the behaviour (`node --test tests/`) and `Service.qml` draws it. The art and sound are
generated: `tools/make_sprites.py` and `tools/make_preview.py` need Pillow, `tools/make_bark.py` and
`tools/make_beam.py` need only Python. After an edit, restart the shell if `omarchy-shell shell reloadPlugins` keeps running old code.

MIT licensed.
