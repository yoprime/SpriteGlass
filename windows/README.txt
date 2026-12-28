SPRITEGLASS - neural upscaling for old games, live, while you play

START
1. Unzip the whole folder somewhere like Documents (don't run it from inside the zip).
2. Double-click "Start SpriteGlass.bat". The first run downloads about 150 MB.
   If Windows shows a blue warning: More info > Run anyway.
3. Press "Test game", then click its picture in the list. That proves it works on your PC.
4. Start your own game IN A WINDOW and press Alt+Shift+U while you're in it.

SHORTCUTS
Alt+Shift+U  filter on / off for the window you're in
Alt+Shift+C  before / after split
Alt+Shift+M  next style: Drawn pixel art, Illustrated, Digitised
Alt+Shift+S  smooth motion on / off
Alt+Shift+Q  quit

BEST RESULTS
- Turn OFF the emulator's own smoothing, bilinear, CRT or HLSL filters.
  SpriteGlass needs to see clean, square pixels.
- MAME example:   mame mk2 -window -nofilter
  Use Digitised for Mortal Kombat, and set Shape to 4:3.
- If it can't find the pixel grid, open Advanced and type the game's original
  resolution. Mortal Kombat II is 400x254, SNES 256x224, Mega Drive 320x224.

IF SOMETHING'S WRONG
- Black picture: Advanced > Capture method > Game window only.
- Nothing happens: the game may be in exclusive full screen. Use windowed or borderless.
- Mouse-driven games: set "Show it" to "On top of the game window" so the pointer lines up.
- Game running as administrator: the shortcuts may not reach SpriteGlass.
  Start the game normally instead.

SLIDERS WORTH KNOWING
- Realism (Digitised): the big network. By far the heaviest part, so slide it
  down to zero first if the game feels slow. The panel shows fps and ms per frame.
- Shadows: finds the characters, shades their bodies as if lit from above-left, and turns the
  game's flat floor shadows into soft, see-through ones. Off by default.
- Glow: finds fire, fireballs, energy and electricity and makes them cast light. Off by default.
  It can sometimes miss a flame or light up something that isn't one; lower it if so.
- Realistic colours: turns bright arcade colours into natural ones. Off by default.
- Crisp edges: sharpens every contour and lays a fine, darker line along it, even where the
  game drew none. Off by default; around the middle is a good place to start.
- Clean-up (Illustrated, Digitised): evens out rough, noisy patches before anything else.
- Extra refinement (Illustrated): a second pass that firms up lines. Lovely on big portraits
  such as Street Fighter III's player select, but it can spoil small faces in a fight, and it
  roughly doubles the work. Off by default.
- Colour restoration (Digitised): puts back shades lost to a small palette. A subtle effect.
- Character focus (Digitised): sharpens what is near and calms the background.
- Lighting: Natural or Sunset, using an estimate of what is near and far. Set its strength
  to zero to turn it off.
- Film grain (Digitised): moving, film-like grain that hides flat patches.
- Smooth motion: when a character changes pose, morphs into the new pose over a
  few frames. Higher is smoother but feels softer to control. Zero turns it off.
- Vintage noise (Digitised): coarser old-video noise with a little colour speckle.
- Sharpness: how much fine detail is lifted.
- Crisp text: finds lettering and keeps its exact shape, sharp and on top.
- Smooth lines (Pixel art): how strongly stepped edges become clean curves.
- Ink outlines / Outline weight (Pixel art): redraws the game's own black outlines at one clean,
  even weight. Shapes without an outline are left alone.
- Form shading (Pixel art): flat colours darken softly towards their edges.
- Smooth gradients (Pixel art): melts bands of colour into a smooth blend.

UNDER THE HOOD
Eight small networks trained for this app (lines, digitised clean-up, text finder, motion,
colour restoration, depth, glow, shadows). The depth one learned from MiDaS (MIT); glow and
shadows learned from Freedoom (BSD) and Tuxemon artwork, which is not included.
Realism network: 4xLSDIRCompact3 / R3 by Philip Hofmann, CC BY 4.0, blended and
repackaged. See app/src/CREDITS-realism.txt.
Illustration network: realesr-animevideov3 from Real-ESRGAN by Xintao Wang, BSD-3.
See app/src/LICENSE-Real-ESRGAN.txt.
They run on the graphics card as WebGL2 shaders. No game files are touched and nothing
is sent anywhere. Uses Electron (MIT) and Koffi (MIT).
