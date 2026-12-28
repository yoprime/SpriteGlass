"""SpriteGlass for Steam Deck: remembers settings per game and tells the Deck's compositor which effect to run."""
import asyncio
import json
import os
import shutil
import subprocess
from pathlib import Path

import decky

FOLDER = Path(decky.DECKY_USER_HOME) / ".local/share/gamescope/reshade/Shaders"
SHADERS = Path(decky.DECKY_PLUGIN_DIR) / "shaders"
SETTINGS = Path(decky.DECKY_PLUGIN_SETTINGS_DIR) / "games.json"
DEFAULT = {"on": False, "w": 256, "h": 224, "fit": 0, "mode": "pixel", "grad": True, "shade": True, "ink": True, "noise": True, "scan": False}


class Plugin:
    games: dict = {}
    app = ""
    check = False
    count = 0
    lock = None

    # ---- called from the menu ----
    async def get_state(self) -> dict:
        return {"app": self.app, "settings": self._settings(), "check": self.check}

    async def game_changed(self, app: str) -> dict:
        self.app, self.check = str(app or ""), False
        await self._apply()
        return await self.get_state()

    async def save(self, app: str, settings: dict) -> str:
        if not app or app != self.app:
            return "No game is running."
        clean = dict(DEFAULT)
        for k, v in settings.items():
            if k in ("on", "grad", "shade", "ink", "noise", "scan"):
                clean[k] = bool(v)
            elif k in ("w", "h"):
                clean[k] = max(64, min(640 if k == "w" else 480, int(v)))
            elif k == "fit":
                clean[k] = max(0, min(4, int(v)))
            elif k == "mode":
                clean[k] = "photo" if v == "photo" else "pixel"
        self.games[app] = clean
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        tmp = SETTINGS.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.games))
        tmp.replace(SETTINGS)
        return await self._apply()

    async def set_check(self, on: bool) -> str:
        self.check = bool(on)
        return await self._apply()

    # ---- working parts ----
    def _settings(self) -> dict:
        return {**DEFAULT, **self.games.get(self.app, {})}

    def _effect(self, s: dict) -> str:
        """Every change gets a new file name, because the compositor only reloads when the name changes."""
        self.count += 1
        name = f"SpriteGlass_{os.getpid()}_{self.count}.fx"
        d = {"SG_PIXEL": s["mode"] == "pixel", "SG_W": s["w"], "SG_H": s["h"], "SG_FIT": s["fit"], "SG_GRAD": s["grad"], "SG_SHADE": s["shade"], "SG_INK": s["ink"],
             "SG_NOISE": s["noise"] and s["mode"] == "photo", "SG_SCAN": s["scan"], "SG_CHECK": self.check}
        FOLDER.mkdir(parents=True, exist_ok=True)
        (FOLDER / name).write_text("".join(f"#define {k} {int(v)}\n" for k, v in d.items()) + '#include "SpriteGlass.fxh"\n')
        return name

    def _tidy(self, keep: str = "") -> None:
        for f in FOLDER.glob("SpriteGlass_*.fx"):
            if f.name != keep:
                f.unlink(missing_ok=True)

    def _tell(self, name: str) -> str:
        env = {**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":0"), "LD_LIBRARY_PATH": ""}
        prop = "GAMESCOPE_RESHADE_EFFECT"
        cmd = ["xprop", "-root", "-f", prop, "8u", "-set", prop, name] if name else ["xprop", "-root", "-remove", prop]
        try:
            r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as e:
            decky.logger.error("could not reach the compositor: %s", e)
            return "Couldn't reach the Deck's display system."
        if r.returncode:
            decky.logger.error("xprop: %s", r.stderr)
            return "The Deck's display system refused the filter."
        return ""

    async def _apply(self) -> str:
        async with self.lock:
            s = self._settings()
            try:
                name = self._effect(s) if self.app and (s["on"] or self.check) else ""
            except OSError as e:
                decky.logger.error("could not write the effect: %s", e)
                return "Couldn't save the filter's files."
            err = await asyncio.to_thread(self._tell, name)
            if not err:
                await asyncio.sleep(0.5)   # let the compositor read the new file before the old one goes
                self._tidy(name)
            return err

    async def _main(self) -> None:
        self.lock = asyncio.Lock()
        try:
            self.games = json.loads(SETTINGS.read_text())
        except (OSError, ValueError):
            self.games = {}
        FOLDER.mkdir(parents=True, exist_ok=True)
        shutil.copy(SHADERS / "SpriteGlass.fxh", FOLDER / "SpriteGlass.fxh")
        self._tidy()
        decky.logger.info("SpriteGlass ready")

    async def _unload(self) -> None:
        self._tell("")

    async def _uninstall(self) -> None:
        self._tidy()
        (FOLDER / "SpriteGlass.fxh").unlink(missing_ok=True)
