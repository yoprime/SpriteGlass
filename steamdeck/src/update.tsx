import { fetchNoCors, toaster } from "@decky/api";

// Updates come only from this project's own GitHub page. Decky's installer downloads the file, checks its fingerprint and asks before installing
const REPO = "https://raw.githubusercontent.com/yoprime/SpriteGlass/", INFO = REPO + "main/downloads/steamdeck.json", KEY = "SpriteGlass.autoCheck", HOURS = 6;
type Release = { version: string; url: string; sha256: string; notes?: string };
export const update = { found: null as Release | null, status: "", busy: false, auto: true };
try { update.auto = localStorage.getItem(KEY) !== "off"; } catch { /* storage can be unavailable: stay on */ }
const listeners = new Set<() => void>(), tell = () => listeners.forEach(f => f());
export const watch = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };
export const setAuto = (on: boolean) => { update.auto = on; try { localStorage.setItem(KEY, on ? "on" : "off"); } catch { /* lasts until restart */ } tell(); };

export function newer(a: string, b: string) { const x = a.split(".").map(Number), y = b.split(".").map(Number); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; }
const valid = (r: any): r is Release => !!r && /^\d+\.\d+\.\d+$/.test(r.version) && /^[0-9a-f]{64}$/.test(r.sha256) && typeof r.url === "string" && r.url.startsWith(REPO) && !r.url.includes("..");

export async function install() {
  const r = update.found; if (!r) return;
  try { await (window as any).DeckyBackend.call("utilities/install_plugin", r.url, "SpriteGlass", r.version, r.sha256, 2); update.status = "Confirm the update in Decky's window."; }
  catch (e) { console.error("SpriteGlass update", e); update.status = "Decky couldn't start the update. Install the zip from GitHub instead."; }
  tell();
}

let told = "", last = 0;
export async function check(current: string, asked: boolean) {
  if (update.busy || (!asked && (!update.auto || Date.now() - last < HOURS * 3600000))) return;
  update.busy = true; if (asked) update.status = "Checking…"; last = Date.now(); tell();
  try {
    const u = `${INFO}?t=${Math.floor(Date.now() / 60000)}`; let a: Response;
    try { a = await fetch(u, { cache: "no-store" }); } catch { a = await fetchNoCors(u); }
    if (!a.ok) throw new Error("GitHub answered " + a.status);
    const r = await a.json(); if (!valid(r)) throw new Error("GitHub's version file isn't right");
    update.found = newer(r.version, current) ? r : null; update.status = update.found ? "" : "You have the latest version.";
    if (update.found && !asked && told !== r.version) { told = r.version; toaster.toast({ title: "SpriteGlass " + r.version + " is available", body: "Tap here to update.", onClick: install, duration: 8000 }); }
  } catch (e) { console.error("SpriteGlass update", e); last = Date.now() - (HOURS - 0.5) * 3600000; if (asked) update.status = "Couldn't check: " + String((e as any)?.message ?? e); }
  update.busy = false; tell();
}
