# SpriteGlass

A live filter for old games. It sits on top of whatever you're playing and redraws the picture with small neural networks: smooth outlines instead of stepped pixels, clean gradients, crisp text, and optional light, shadow and glow. It works on any game and changes no game files.

![Before and after, on the built-in test game](docs/before-after.png)

**Status: early test version.** The Windows app has passed a live test on a machine without a graphics card, and the Steam Deck plugin has been checked against the Deck's own shader compiler and graphics driver. An early Deck version (0.1) ran on a real Deck but made text unreadable; 0.2 is meant to fix that and hasn't been confirmed on a Deck yet. Reports are very welcome.

## Download

- **[Windows](downloads/SpriteGlass-Windows.zip?raw=true)**
- **[Steam Deck](downloads/SpriteGlass-SteamDeck.zip?raw=true)** (version 0.3.1 with the new Clean vector style, also for Legion Go 2 and other SteamOS handhelds: updates itself from here, finds the game's pixels by itself, all three styles, Compare view, scanlines)

## Versions

| Folder | What it is |
| --- | --- |
| [`windows/`](windows) | Overlay app for Windows (Electron, WebGL2). Needs a decent graphics card. |
| [`steamdeck/`](steamdeck) | Decky Loader plugin for Steam Deck. Smaller networks, runs as a gamescope effect. |
| [`training/`](training) | The scripts that made the training data and trained the networks. |

## Styles

- **Drawn pixel art**: most console and arcade games
- **Illustrated**: hand-drawn portraits and anime-style art
- **Digitised**: games made from photos of real people

Optional extras: shadows, glow, realistic colours, crisp edges, lighting, film grain and scanlines.

## Install

**Windows:** download [SpriteGlass-Windows.zip](downloads/SpriteGlass-Windows.zip?raw=true), unzip it, and run `Start SpriteGlass.bat`. The first run downloads Electron (about 150 MB). See [windows/README.txt](windows/README.txt).

**Steam Deck:** download [SpriteGlass-SteamDeck.zip](downloads/SpriteGlass-SteamDeck.zip?raw=true). In Decky's settings turn on Developer mode, then Developer > Install Plugin from ZIP. See [steamdeck/README.md](steamdeck/README.md).

Turn off your emulator's own smoothing or CRT filter first: SpriteGlass needs clean, square pixels.

## Building

- Windows: `cd windows && npm install`, then run Electron 45 on that folder.
- Steam Deck: `cd steamdeck && npm install && npm run build`. The zip needs `dist/`, `shaders/`, `main.py`, `plugin.json` and `package.json` inside a `SpriteGlass` folder.

The training scripts are published as they were used, so file paths need changing before they run elsewhere.

## Credits

See [THIRD_PARTY.md](THIRD_PARTY.md).
