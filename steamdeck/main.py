"""SpriteGlass for Steam Deck: remembers settings per game and tells the Deck's compositor which effect to run."""
import asyncio
import base64
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import decky

FOLDER = Path(decky.DECKY_USER_HOME) / ".local/share/gamescope/reshade/Shaders"
SHADERS = Path(decky.DECKY_PLUGIN_DIR) / "shaders"
SETTINGS = Path(decky.DECKY_PLUGIN_SETTINGS_DIR) / "games.json"
VERSION = "0.3.1"   # must match src/index.tsx, so the menu can tell when an old copy is still running
STYLES = ("pixel", "art", "photo", "vector")   # the order is the shader's SG_STYLE number
SLIDERS = ("blend", "form", "sharp", "edge", "shadow", "glow", "tone", "light", "focus", "grain", "vint", "scan", "mask")   # 0 to 100, 0 is off
DEFAULT = {"on": False, "w": 256, "h": 224, "fit": 0, "style": "vector", "fine": False, "grad": True, "ink": True, "sunset": False, "blend": 50,
           "form": 70, "sharp": 50, "edge": 0, "shadow": 0, "glow": 0, "tone": 0, "light": 0, "focus": 0, "grain": 0, "vint": 0, "scan": 0, "mask": 0,
           "auto": True, "grid": None}   # grid: where detection found the game, [screen w, h, x, y, w, h]

CHIPS = {"0x163f": "deck", "0x1435": "deck", "0x150e": "z2x", "0x15bf": "z2", "0x1900": "z2", "0x1901": "z2"}   # graphics chips with a known speed


def chip() -> str:
    """Which handheld this is, going by its graphics chip. Only used for the estimated load."""
    for f in sorted(Path("/sys/class/drm").glob("card*/device/device")):
        try:
            found = CHIPS.get(f.read_text().strip().lower())
        except OSError:
            continue
        if found:
            return found
    return ""


class Plugin:
    games: dict = {}
    app = ""
    chip = ""
    check = False
    split = False
    count = 0
    lock = None

    # ---- called from the menu ----
    async def get_state(self) -> dict:
        return {"app": self.app, "settings": self._settings(), "check": self.check, "split": self.split, "version": VERSION, "chip": self.chip}

    async def game_changed(self, app: str) -> dict:
        self.app, self.check, self.split = str(app or ""), False, False
        await self._apply()
        return await self.get_state()

    async def save(self, app: str, settings: dict) -> str:
        if not app or app != self.app:
            return "No game is running."
        clean = dict(DEFAULT)
        for k, v in settings.items():
            if k in ("on", "fine", "grad", "ink", "sunset", "auto"):
                clean[k] = bool(v)
            elif k in SLIDERS:
                clean[k] = max(0, min(100, int(v)))
            elif k in ("w", "h"):
                clean[k] = max(64, min(640 if k == "w" else 480, int(v)))
            elif k == "grid":
                clean[k] = [int(n) for n in v][:6] if isinstance(v, list) and len(v) == 6 else None
            elif k == "fit":
                clean[k] = max(0, min(4, int(v)))
            elif k == "style":
                clean[k] = v if v in STYLES else "vector"
        self.games[app] = clean
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        tmp = SETTINGS.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.games))
        tmp.replace(SETTINGS)
        return await self._apply()

    async def set_check(self, on: bool) -> str:
        self.check = bool(on)
        return await self._apply()

    async def set_split(self, on: bool) -> str:
        self.split = bool(on)
        return await self._apply()

    async def snapshot(self) -> dict:
        """A picture of just the game, without the filter, so the menu can work out its real pixels."""
        if not self.app:
            return {"error": "No game is running."}
        async with self.lock:
            await asyncio.to_thread(self._tell, "")
            await asyncio.sleep(0.4)
            try:
                data = await asyncio.to_thread(self._shoot)
            except Exception as e:   # whatever goes wrong here, the menu still needs an answer
                decky.logger.exception("snapshot failed")
                return {"error": f"Couldn't look at the game ({type(e).__name__})."}
        return {"png": base64.b64encode(data).decode()} if data else {"error": "The Deck didn't hand over a picture of the game."}

    async def probe(self) -> dict:
        """The game without and with the filter, so the menu can tell whether the filter is really on screen."""
        s = self._settings()
        if not self.app or not s["on"] or (s["auto"] and not s["grid"]):
            return {"error": "Turn the filter on first." if self.app and not s["on"] else "The game's pixels haven't been found yet. Press Detect again." if self.app else "No game is running."}
        first = await self.snapshot()
        err = await self._apply()
        if first.get("error") or err:
            return {"error": first.get("error") or err}
        await asyncio.sleep(4)   # time to build the filter
        async with self.lock:
            try:
                data = await asyncio.to_thread(self._shoot)
                log = await asyncio.to_thread(self._log)
            except Exception as e:
                decky.logger.exception("probe failed")
                return {"error": f"Couldn't look at the game ({type(e).__name__})."}
        return {"off": first["png"], "on": base64.b64encode(data).decode(), "log": log} if data else {"error": "The display system didn't hand over a picture with the filter on."}

    def _log(self) -> str:
        """What the compositor last said about effects, if this account may read it."""
        try:
            r = subprocess.run(["journalctl", "-b", "--no-pager", "-o", "cat", "-n", "3000"], env=self._env(), capture_output=True, text=True, timeout=8)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        lines = [x.strip() for x in r.stdout.splitlines() if "reshade" in x.lower() or "vkCreateGraphicsPipelines" in x]
        return "\n".join(lines[-3:])[-600:]

    async def restore(self) -> str:
        return await self._apply()

    # ---- working parts ----
    def _shoot(self) -> bytes:
        def settled(p: Path, since: float, wait: float) -> bytes:
            end, size = time.time() + wait, -1
            while time.time() < end:
                try:
                    st = p.stat()
                    if st.st_mtime >= since - 1 and st.st_size > 100 and st.st_size == size:
                        return p.read_bytes()
                    size = st.st_size if st.st_mtime >= since - 1 else -1
                except OSError:
                    pass
                time.sleep(0.15)
            return b""
        env, now = self._env(), time.time()
        subprocess.run(["xprop", "-root", "-f", "GAMESCOPECTRL_DEBUG_REQUEST_SCREENSHOT", "32c", "-set", "GAMESCOPECTRL_DEBUG_REQUEST_SCREENSHOT", "1"], env=env, capture_output=True, timeout=5)
        data = settled(Path("/tmp/gamescope.png"), now, 4)
        if not data:   # the plugin loader may not see the same /tmp: ask for one in a folder both can
            p = FOLDER / "SpriteGlass_look.png"
            p.unlink(missing_ok=True)
            subprocess.run(["gamescopectl", "screenshot", str(p)], env=env, capture_output=True, timeout=5)
            data = settled(p, now, 4)
            p.unlink(missing_ok=True)
        return data

    def _env(self) -> dict:
        e = {**os.environ, "LD_LIBRARY_PATH": ""}
        e.setdefault("DISPLAY", ":0")
        e.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid() or 1000}")
        e.setdefault("GAMESCOPE_WAYLAND_DISPLAY", "gamescope-0")
        return e

    def _settings(self) -> dict:
        return {k: self.games.get(self.app, {}).get(k, v) for k, v in DEFAULT.items()}

    def _effect(self, s: dict) -> str:
        """Every change gets a new file name, because the compositor only reloads when the name changes."""
        self.count += 1
        name = f"SpriteGlass_{os.getpid()}_{self.count}.fx"
        style = s["style"]
        d = {"SG_STYLE": STYLES.index(style), "SG_W": s["w"], "SG_H": s["h"], "SG_FIT": 5 if s["auto"] else s["fit"], "SG_CHECK": self.check, "SG_SPLIT": self.split, "SG_GRAD": s["grad"], "SG_INK": s["ink"], "SG_SHARP": f"{s['sharp'] / 100:.2f}"}
        if s["auto"]:
            d.update(zip(("SG_GW", "SG_GH", "SG_X0", "SG_Y0", "SG_X1", "SG_Y1"), s["grid"]))
        q = 0.05 + 0.35 * s["blend"] / 100   # how different two tones may be and still melt together
        d["SG_BLEND_Q"] = f"{1 / q / q:.2f}"
        d["SG_LITE"] = not s["fine"] or self.chip in ("deck", "")   # the smaller network
        only = {"form": ("pixel",), "focus": ("photo",), "grain": ("photo",), "vint": ("photo",), "edge": ("pixel", "art", "photo")}   # these don't belong to every style
        for k in SLIDERS:
            if k in ("sharp", "blend"):
                continue
            v = s[k] if style in only.get(k, STYLES) else 0
            d[f"SG_{k.upper()}"] = (2 if s["sunset"] else 1) if k == "light" and v else v > 0
            d[f"SG_{k.upper()}_K"] = f"{v / 100:.2f}"
        self._files()
        (FOLDER / name).write_text("".join(f"#define {k} {v if isinstance(v, str) else int(v)}\n" for k, v in d.items()) + '#include "SpriteGlass.fxh"\n')
        return name

    def _files(self) -> None:
        """Puts the shader files where the compositor looks. An update or another tool may have removed them, so this runs before every change."""
        FOLDER.mkdir(parents=True, exist_ok=True)
        for f in SHADERS.glob("*.fxh"):
            to = FOLDER / f.name
            if not to.exists() or to.stat().st_size != f.stat().st_size or to.stat().st_mtime < f.stat().st_mtime:
                shutil.copy2(f, to)

    def _tidy(self, keep: str = "", age: float = 0) -> None:
        """Clears old effects. While running, only ones a minute old: the compositor may still be about to read a newer one."""
        for f in FOLDER.glob("SpriteGlass_*.fx"):
            try:
                if f.name != keep and time.time() - f.stat().st_mtime >= age:
                    f.unlink(missing_ok=True)
            except OSError:
                pass

    def _tell(self, name: str) -> str:
        env = self._env()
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
                name = self._effect(s) if self.app and (s["on"] or self.check) and (s["grid"] or not s["auto"]) else ""
            except OSError as e:
                decky.logger.error("could not write the effect: %s", e)
                return "Couldn't save the filter's files."
            err = await asyncio.to_thread(self._tell, name)
            if not err:
                self._tidy(name, 60)
            return err

    async def _main(self) -> None:
        self.lock = asyncio.Lock()
        self.chip = chip()
        try:
            self.games = json.loads(SETTINGS.read_text())
        except (OSError, ValueError):
            self.games = {}
        for g in self.games.values():   # settings from before the vector style: start fresh on it, keeping the size and whether it's on
            if "blend" not in g and g.get("style") != "photo":
                g.update({"style": "vector", "shadow": 0, "glow": 0, "tone": 0, "light": 0, "edge": 0})
        self._files()
        self._tidy()
        decky.logger.info("SpriteGlass ready")

    async def _unload(self) -> None:
        self._tell("")

    async def _uninstall(self) -> None:
        self._tidy()
        for f in FOLDER.glob("SpriteGlass*.fxh"):
            f.unlink(missing_ok=True)
