# Desktop Dog

A little Brittany that lives on the bottom edge of the screen, as an Omarchy shell plugin.

- **Click** to pet, **drag** to pick up, **double-click** to throw a ball.
- **Super + Alt + D** sends it away or calls it back, to whichever screen you're on.
- **Notifications** get two barks, unless Do Not Disturb is on, a window is fullscreen, or the
  dog is asleep or busy. Several at once get one answer. Change it under Omarchy menu > Trigger >
  Toggle > Dog Barking, or with `omarchy-shell desktop-dog barking on|silent|off`.
- **Tricks:** now and then it plays dead, stands on its hind legs, chases its tail, jumps, or runs
  and trips into a roll. Ask for one with `omarchy-shell desktop-dog trick dead|beg|spin|dash|jump`.
- From a terminal: `omarchy-shell desktop-dog toggle|call|away|pet|fetch|bark|status`

The bark is `assets/bark.wav` (made by `tools/make_bark.py`); replace it with any short WAV you like.

Install on another machine: copy this folder, then

    ln -s "$PWD" ~/.config/omarchy/plugins/desktop-dog
    omarchy plugin enable io.github.mojeska.desktop-dog

and add the hotkey to `~/.config/hypr/bindings.lua`:

    o.bind("SUPER + ALT + D", "Desktop dog", "omarchy-shell desktop-dog toggle")

`Brain.js` is the behaviour (`node --test tests/`), `Service.qml` draws it, and
`tools/make_sprites.py` draws the art (`make_sprites.py sheet.png` also writes a contact sheet).

After editing, `omarchy-shell shell reloadPlugins` may keep running cached code. Restart the shell, or
rename the link in `~/.config/omarchy/plugins` and then reload.
