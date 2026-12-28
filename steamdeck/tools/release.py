"""Builds the Deck zip and, given the commit that holds it, the version file the plugin checks. Use: release.py zip <repo>, commit, then release.py info <repo> <commit> "notes", commit, push."""
import hashlib, json, sys, zipfile
from pathlib import Path
what, repo = sys.argv[1], Path(sys.argv[2]); P = repo / "steamdeck"; Z = repo / "downloads/SpriteGlass-SteamDeck.zip"; version = json.loads((P / "package.json").read_text())["version"]
if what == "zip":
    assert f'VERSION = "{version}"' in (P / "main.py").read_text() and f'VERSION = "{version}"' in (P / "dist/index.js").read_text(), "versions don't match"
    with zipfile.ZipFile(Z, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ["dist/index.js", "main.py", "plugin.json", "package.json", "README.md"] + [f"shaders/{x.name}" for x in sorted((P / "shaders").glob("*.fxh"))]: z.write(P / f, "SpriteGlass/" + f)
else:
    (repo / "downloads/steamdeck.json").write_text(json.dumps({"version": version, "sha256": hashlib.sha256(Z.read_bytes()).hexdigest(), "url": f"https://raw.githubusercontent.com/yoprime/SpriteGlass/{sys.argv[3]}/downloads/{Z.name}", "notes": sys.argv[4]}, indent=2) + "\n")
