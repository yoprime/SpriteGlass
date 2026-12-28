# SpriteGlass for Steam Deck (first test version)

Cleans up old games live, over any emulator, in Game Mode. It has not been run on a real Deck yet.

## Install
1. Install Decky Loader if you don't have it.
2. In Decky's settings turn on Developer mode, then Developer > Install Plugin from ZIP, and pick this zip.

## Use
1. In the emulator, turn off smoothing, bilinear filtering, shaders and CRT effects.
2. Start the game, press the … button, open SpriteGlass and turn on Filter.
3. Pick the game system. If the picture looks wrong, turn on "Check the fit": each square of the
   grid should hold exactly one game pixel, and there should be no red over the picture.
   Change Picture shape or the size until it lines up, then turn the check off.
4. Settings are remembered for each game. New games start with the filter off.

## If something goes wrong
- Slow: turn off Clean outlines first, then Smooth gradients, then Shading.
- The screen may freeze for several seconds when you switch the filter on or change a setting,
  while the Deck prepares it.
- If the screen goes black or Steam restarts: the filter only runs while a game with it switched on
  is open, so it won't come back by itself. Don't reopen that game until you've uninstalled the plugin.
- Don't use it with Reshadeck: only one can control the screen effect at a time.
- Decky's log for SpriteGlass is in ~/homebrew/logs/SpriteGlass.

## What's different from the Windows version
Pixel art mode uses a smaller network trained to copy the Windows one. Digitised mode uses ordinary
filters and grain, not the big realism network. There is no Illustrated mode, smooth motion,
colour restoration, realistic colours, crisp edges or lighting.
