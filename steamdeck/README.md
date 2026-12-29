# SpriteGlass for Steam Deck (test version 0.3.1)

For the Steam Deck and other handhelds running SteamOS, such as the Legion Go 2. Redraws old games live, over any emulator, in Game Mode, using small neural networks. It has been checked against the Deck's own shader compiler and graphics driver, but not yet on a real Deck.

## Install
1. Install Decky Loader if you don't have it.
2. In Decky's settings turn on Developer mode, then Developer > Install Plugin from ZIP, and pick the zip.

## Use
1. In the emulator, turn off smoothing, bilinear filtering, shaders and CRT effects.
2. Start the game, press the … button, open SpriteGlass and turn on Filter.
3. The plugin looks at the game and finds its real pixels by itself. If it says it can't, turn off
   smoothing in the emulator, go to a busy scene and press "Detect again". Do this too after
   docking the Deck or changing the emulator's picture size.
4. Pick the artwork style, then a quick preset, and adjust from there.
5. "Compare" shows the filter off on the left and on at the right.

You can also turn off "Find the game's pixels for me" and set the size yourself. "Check the fit" then
shows the grid: each square should hold exactly one game pixel.

Anything that isn't made of the game's pixels, such as an emulator menu, is left untouched. If the
filter seems to do nothing, that usually means the size is wrong.

Settings are remembered for each game. New games start with the filter off.

## Updates
The plugin checks this GitHub page every few hours and shows a message when there's a new version.
Tap it, or press "Update now" at the bottom of the menu, and confirm in Decky's window. Your settings
are kept. You can turn the checks off with "Tell me about updates".

## Styles and effects
- **Clean vector** (the default): turns stepped pixel art into clean, curved, sharp-edged shapes, drawn at your screen's
  own resolution. For every spot it works out which of the game's own colours belongs there, so nothing goes blurry.
  "Smooth shading" goes from flat cartoon fills (0) to soft gradients (100). "Extra detail" uses a larger network,
  but the game pauses for a few seconds after every change (not offered on the Steam Deck).
- **Digitised:** for games with filmed actors, such as Mortal Kombat.
- **Illustrated, Soft pixel art:** the older looks.
- **Shadows, Realistic colours, Lighting (natural or sunset), Scanlines, Phosphor mask:** any style. Leave them at 0 for the cleanest picture.
- **Film grain, Vintage noise, Character focus:** Digitised only.
- **Estimated load** is worked out with each chip's own graphics driver, not measured on a real device.
  It knows the Steam Deck, Ryzen Z2 Extreme (Legion Go 2) and Ryzen Z1 Extreme / Z2.
  Emulators need part of the 16.7 ms too, so aim for "Light" or "Moderate".

## Not in the Deck version
- Glow: coming in the next version.
- Smooth motion: Deck screen effects can't see earlier frames, so there's nothing to blend between.
- Extra refinement: too heavy.
- Clean-up, colour restoration and crisp text have no sliders because the networks do them already.

## If something goes wrong
- Not sure it's on? Press "Test the filter": it compares the picture with and without it and says what it found.
- Slow: turn off Extra detail and set Shadows to zero.
- The screen may freeze for a few seconds when you switch the filter on or change a setting,
  while the Deck prepares it.
- If the screen goes black or Steam restarts: the filter only runs while a game with it switched on
  is open, so it won't come back by itself. Don't reopen that game until you've uninstalled the plugin.
- After an update the menu may ask you to restart the device: the old background part was still running.
- Don't use it with Reshadeck: only one can control the screen effect at a time.
- Decky's log for SpriteGlass is in ~/homebrew/logs/SpriteGlass.
