import * as Steam from "@decky/ui";
import { callable, definePlugin } from "@decky/api";
import { findGrid } from "./detect";
import { check, install, setAuto, update, watch } from "./update";
import { Component, useEffect, useRef, useState } from "react";

// Steam updates can hide or change its controls. A control that is missing or fails turns into a line of text, so the rest of the menu keeps working
const VERSION = "0.3.1";
const { Router, staticClasses } = Steam;
class Guard extends Component<{ name: string; children?: any }, { err: string }> {
  state = { err: "" };
  static getDerivedStateFromError(e: any) { return { err: String(e?.message ?? e) }; }
  componentDidCatch(e: any) { console.error("SpriteGlass", this.props.name, e); }
  render() { return this.state.err ? <div style={{ padding: "8px 0", fontSize: "12px", overflowWrap: "anywhere" }}>{`"${this.props.name}" can't be shown (SpriteGlass ${VERSION}): ${this.state.err.slice(0, 220)}`}</div> : this.props.children; }
}
function safe(kind: string, C: any): any { return (p: any) => <Guard name={p.label ?? kind}>{C ? <C {...p} /> : <div>{`${p.label ?? kind}: Steam's control is missing.`}</div>}</Guard>; }
const ButtonItem = safe("Button", Steam.ButtonItem), DropdownItem = safe("List", Steam.DropdownItem), SliderField = safe("Slider", Steam.SliderField), ToggleField = safe("Switch", Steam.ToggleField);
const PanelSection: any = Steam.PanelSection ?? ((p: any) => <div><b>{p.title}</b>{p.children}</div>), PanelSectionRow: any = Steam.PanelSectionRow ?? ((p: any) => <div>{p.children}</div>);

type Slider = "blend" | "form" | "sharp" | "edge" | "shadow" | "glow" | "tone" | "light" | "focus" | "grain" | "vint" | "scan" | "mask";
type Style = "vector" | "pixel" | "art" | "photo";
type Settings = { on: boolean; w: number; h: number; fit: number; style: Style; fine: boolean; grad: boolean; ink: boolean; sunset: boolean; auto: boolean; grid: number[] | null } & Record<Slider, number>;
type State = { app: string; settings: Settings; check: boolean; split: boolean; version?: string; chip?: string };
const getState = callable<[], State>("get_state");
const gameChanged = callable<[string], State>("game_changed");
const saveSettings = callable<[string, Settings], string>("save");
const setSplit = callable<[boolean], string>("set_split");
const snapshot = callable<[], { png?: string; error?: string }>("snapshot");
const restore = callable<[], string>("restore");
const setCheck = callable<[boolean], string>("set_check");

const SYSTEMS: [string, number, number, number][] = [
  ["Super Nintendo", 256, 224, 0], ["NES", 256, 240, 0], ["Mega Drive / Genesis", 320, 224, 0], ["Master System", 256, 192, 0], ["PC Engine", 256, 240, 0],
  ["Neo Geo", 320, 224, 0], ["Capcom arcade", 384, 224, 0], ["Midway arcade", 400, 254, 0], ["PlayStation (320×240)", 320, 240, 0], ["Game Boy / Color", 160, 144, 1],
  ["Game Boy Advance", 240, 160, 1], ["DOS (320×200)", 320, 200, 0],
];
const FITS = ["4:3, full height", "Square pixels, full height", "4:3, whole-number scale", "Square pixels, whole-number scale", "Stretched to the whole screen"];

// Thousandths of a second each part takes per frame, worked out with each chip's own driver compiler. [per 256 x 224 game picture, fixed] for the styles; ink, form, scene and edge grow with the picture too
type Cost = { name: string; vector: number[]; fast: number[]; pixel: number[]; art: number[]; photo: number[]; ink: number; form: number; scene: number; edge: number; tone: number; light: number; scan: number; noise: number };
const COSTS: Record<string, Cost> = {
  deck: { name: "Steam Deck", vector: [1.93, 2.6], fast: [1.93, 2.6], pixel: [2.6, 0.1], art: [3.5, 0.1], photo: [2.4, 0.1], ink: 1.8, form: 0.4, scene: 3.1, edge: 0.5, tone: 0.8, light: 0.3, scan: 0.3, noise: 0.6 },
  z2x: { name: "Ryzen Z2 Extreme", vector: [1.9, 1.3], fast: [0.41, 1.3], pixel: [0.52, 0.1], art: [0.68, 0.12], photo: [0.46, 0.12], ink: 0.51, form: 0.14, scene: 0.84, edge: 0.13, tone: 0.39, light: 0.11, scan: 0.17, noise: 0.31 },
  z2: { name: "Ryzen Z1 Extreme / Z2", vector: [2.6, 1.8], fast: [0.56, 1.8], pixel: [0.7, 0.13], art: [0.91, 0.17], photo: [0.62, 0.17], ink: 0.7, form: 0.19, scene: 1.13, edge: 0.18, tone: 0.53, light: 0.14, scan: 0.23, noise: 0.41 },
};
const STYLES = ["vector", "pixel", "art", "photo"];
function load(s: Settings, c: Cost) {
  const k = s.w * s.h / 57344, p = s.style === "pixel", f = s.style === "photo"; let b = s.style === "vector" && !s.fine ? c.fast : c[s.style], t = b[0] * k + b[1];
  if (p && s.ink) t += c.ink * k; if (p && s.form) t += c.form * k; if (s.shadow || s.glow) t += c.scene * k; if (s.edge && s.style !== "vector") t += c.edge * k;
  if (s.tone) t += c.tone; if (s.light || (f && s.focus)) t += c.light; if (s.scan || s.mask) t += c.scan; if (f && (s.grain || s.vint)) t += c.noise;
  return t;
}
const GLOW = false;   // the small network still lights up the wrong things, so this waits for the next version
const PLAIN = { blend: 50, form: 0, sharp: 50, edge: 0, shadow: 0, glow: 0, tone: 0, light: 0, focus: 0, scan: 0, mask: 0, grad: true, ink: true, fine: false };
const PRESETS: [string, Partial<Settings>][] = [
  ["Clean vector", { ...PLAIN, style: "vector" }], ["Flat cartoon", { ...PLAIN, style: "vector", blend: 0 }], ["Soft shading", { ...PLAIN, style: "vector", blend: 100 }], ["Arcade screen", { ...PLAIN, style: "vector", scan: 50, mask: 30 }],
];

// Look at the game and find its real pixels. Returns new settings, or a message saying what to change
const probe = callable<[], { off?: string; on?: string; log?: string; error?: string }>("probe");
async function pixels(png: string) { const img = new Image(); img.src = "data:image/png;base64," + png; await img.decode(); const c = document.createElement("canvas"); c.width = img.width; c.height = img.height; const x = c.getContext("2d", { willReadFrequently: true })!; x.drawImage(img, 0, 0); return x.getImageData(0, 0, c.width, c.height); }
// How much of the game's area the filter changed. A moving game changes too, so only near-zero means the filter isn't there
function changed(a: Uint8ClampedArray, b: Uint8ClampedArray) { let n = 0, k = 0; for (let i = 0; i < a.length && i < b.length; i += 28) { n++; if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 12) k++; } return n ? k / n : 0; }
async function test(s: Settings): Promise<string> {
  const r = await probe(); if (!r.off || !r.on) return r.error ?? "No answer."; const a = await pixels(r.off), b = await pixels(r.on), p = 100 * changed(a.data, b.data);
  const facts = `Game picture ${a.width} × ${a.height}, pixels ${s.w} × ${s.h}${s.auto && s.grid ? `, found at ${s.grid.join(" ")}` : ""}. Changed: ${p.toFixed(1)}%. SpriteGlass ${VERSION}.${r.log ? " Display log: " + r.log : ""}`;
  return (p > 1.5 ? "Working: the filter is changing the picture. " : "NOT working: the filter isn't changing the picture. Press Detect again. If that doesn't help, send a photo of this message. ") + facts;
}
async function detect(app: string, s: Settings): Promise<{ settings?: Settings; error?: string }> {
  const r = await snapshot(); if (!r.png) return { error: r.error };
  const img = new Image(); img.src = "data:image/png;base64," + r.png; await img.decode();
  const c = document.createElement("canvas"); c.width = img.width; c.height = img.height; const x = c.getContext("2d", { willReadFrequently: true }); if (!x) return { error: "Couldn't read the picture." };
  x.drawImage(img, 0, 0); const g = findGrid(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height);
  if (!g) return { error: "Couldn't find clean, square pixels. In the emulator turn off smoothing (bilinear filtering), shaders and CRT effects, go to a scene with plenty in it, then press Detect again." };
  const settings = { ...s, w: g.nw, h: g.nh, grid: [c.width, c.height, g.x, g.y, g.w, g.h] }; const e = await saveSettings(app, settings); return e ? { error: e } : { settings };
}

const running = () => { const a = Router?.MainRunningApp as { appid?: string | number; display_name?: string } | undefined; return { id: a?.appid ? String(a.appid) : "", name: a?.display_name ?? "" }; };
let last = "";
let busy = false;
async function follow() { const { id } = running(); if (id !== last) { last = id; try {
      const st = await gameChanged(id); if (st?.version !== VERSION) return; let s = st.settings;
      // A game with the filter on but not found yet: keep looking for a couple of minutes, as games start with logos and black screens
      for (let i = 0; id && s.on && s.auto && (!s.grid || !i) && i < 12 && last === id; i++) {   // the first look also runs for a game found before, in case its picture has moved or changed size
        await new Promise(r => setTimeout(r, i ? 10000 : 6000)); if (busy || last !== id) continue; s = (await getState()).settings; if (!s.on || (s.grid && i)) break; const d = await detect(id, s); if (d.settings) break; await restore(); if (s.grid) break; }
    } catch (e) { last = "?"; console.error("SpriteGlass", e); } } }

function Content() {
  const [st, setSt] = useState<State | null>(null), [custom, setCustom] = useState(false), [err, setErr] = useState(""), [told, setTold] = useState(""), [looking, setLooking] = useState(false), timer = useRef<number>();
  useEffect(() => {
    let live = true;
    (async () => { await follow(); const s = await getState(); if (!s) throw new Error("no answer from the background part. Restart the device, then open this menu again."); if (live) { setSt(s); if (s.settings) setCustom(!SYSTEMS.some(([, w, h]) => w === s.settings.w && h === s.settings.h)); } })().catch(e => setErr(String(e)));
    return () => { live = false; };
  }, []);
  if (!st) return <PanelSection>{err || "Loading…"}</PanelSection>;
  if (st.version !== VERSION || !st.settings || !STYLES.includes(st.settings.style)) return <PanelSection><PanelSectionRow>{`SpriteGlass was updated, but its old background part is still running (${st.version ?? "0.1 or 0.2"}, needs ${VERSION}). Restart the device, then open this menu again.`}</PanelSectionRow></PanelSection>;
  if (!st.app) return <PanelSection><PanelSectionRow>Start a game, then open this menu again. Settings are kept for each game.</PanelSectionRow></PanelSection>;
  const s = st.settings;
  const set = (c: Partial<Settings>) => {
    const settings = { ...s, ...c }; setSt({ ...st, settings });
    clearTimeout(timer.current); timer.current = window.setTimeout(() => saveSettings(st.app, settings).then(setErr, e => setErr(String(e))), 350);
  };
  const look = async (base: Settings) => {
    if (looking) return; setLooking(true); setErr(""); busy = true; clearTimeout(timer.current);
    try { const d = await detect(st.app, base); if (d.settings) setSt(x => x && { ...x, settings: d.settings! }); else { setErr(d.error ?? ""); await saveSettings(st.app, base); } } catch (e) { setErr(String(e)); await restore(); }
    busy = false; setLooking(false);
  };
  const sys = custom ? -1 : SYSTEMS.findIndex(([, w, h, f]) => w === s.w && h === s.h && (f === 0 || s.fit % 2 === 1 || s.fit === 4));
  const slide = (k: Slider, label: string, description?: string) =>
    <PanelSectionRow><SliderField label={label} description={description} value={s[k]} min={0} max={100} step={5} showValue valueSuffix="%" onChange={(v: any) => set({ [k]: v })} /></PanelSectionRow>;
  const cost = COSTS[st.chip || "deck"] ?? COSTS.deck, ms = load(s, cost), verdict = ms > 11 ? "Heavy: may drop below 60 fps in demanding emulators." : ms > 7 ? "Moderate." : "Light.";
  return <>
    <PanelSection title={running().name || "This game"}>
      <PanelSectionRow><ToggleField label="Filter" checked={s.on} onChange={(v: any) => { set({ on: v }); if (v && s.auto && !s.grid) look({ ...s, on: true }); }} /></PanelSectionRow>
      {err && <PanelSectionRow>{err}</PanelSectionRow>}
      <PanelSectionRow><ToggleField label="Compare" description="Left half: filter off. Right half: on." checked={st.split} disabled={!s.on} onChange={(v: any) => { setSt({ ...st, split: v }); setSplit(v).then(setErr, e => setErr(String(e))); }} /></PanelSectionRow>
      <PanelSectionRow><ToggleField label="Find the game's pixels for me" description={looking ? "Looking…" : s.auto ? (s.grid ? `Found: ${s.w} × ${s.h} pixels.` : "Not found yet.") : "Off: set the size yourself below."} checked={s.auto} onChange={(v: any) => { set({ auto: v }); if (v && s.on && !s.grid) look({ ...s, auto: true }); }} /></PanelSectionRow>
      {s.auto ? <PanelSectionRow><ButtonItem layout="below" disabled={looking} onClick={() => look(s)}>{looking ? "Looking…" : "Detect again"}</ButtonItem></PanelSectionRow> : <>
      <PanelSectionRow><DropdownItem label="Game system" rgOptions={[...SYSTEMS.map(([label], i) => ({ data: i, label })), { data: -1, label: "Other size" }]} selectedOption={sys < 0 && !custom ? SYSTEMS.findIndex(([, w, h]) => w === s.w && h === s.h) : sys}
        onChange={(o: { data: number }) => { if (o.data < 0) return setCustom(true); const [, w, h, fit] = SYSTEMS[o.data]; setCustom(false); set({ w, h, fit }); }} /></PanelSectionRow>
      {custom && <>
        <PanelSectionRow><SliderField label="Width" value={s.w} min={128} max={512} step={8} showValue onChange={(w: number) => set({ w })} /></PanelSectionRow>
        <PanelSectionRow><SliderField label="Height" value={s.h} min={128} max={320} step={1} showValue onChange={(h: number) => set({ h })} /></PanelSectionRow>
      </>}
      <PanelSectionRow><DropdownItem label="Picture shape" rgOptions={FITS.map((label, data) => ({ data, label }))} selectedOption={s.fit} onChange={(o: { data: number }) => set({ fit: o.data })} /></PanelSectionRow>
      </>}
      <PanelSectionRow><ButtonItem layout="below" disabled={looking || !s.on} onClick={async () => { setLooking(true); busy = true; setTold("Testing for about 8 seconds…"); try { setTold(await test(s)); } catch (e) { setTold(String(e)); await restore(); } busy = false; setLooking(false); }}>Test the filter</ButtonItem></PanelSectionRow>
      {told && <PanelSectionRow><div style={{ fontSize: "12px", padding: "8px 0", overflowWrap: "anywhere" }}>{told}</div></PanelSectionRow>}
      <PanelSectionRow><ToggleField label="Check the fit" description="Shows the filter's grid. Each square should hold one game pixel, with no red over the picture." checked={st.check} onChange={(v: any) => { setSt({ ...st, check: v }); setCheck(v).then(setErr, e => setErr(String(e))); }} /></PanelSectionRow>
    </PanelSection>
    <PanelSection title="Look">
      <PanelSectionRow><DropdownItem label="Artwork" rgOptions={[{ data: "vector", label: "Clean vector" }, { data: "photo", label: "Digitised (filmed actors)" }, { data: "art", label: "Illustrated (older)" }, { data: "pixel", label: "Soft pixel art (older)" }]} selectedOption={s.style}
        onChange={(o: { data: Style }) => set({ style: o.data, ...(o.data === "photo" && !s.grain && !s.vint ? { grain: 50, vint: 40 } : {}) })} /></PanelSectionRow>
      <PanelSectionRow><DropdownItem label="Quick presets" rgOptions={[{ data: -1, label: "Choose…" }, ...PRESETS.map(([label], data) => ({ data, label }))]} selectedOption={-1} onChange={(o: { data: number }) => { if (o.data >= 0) set(PRESETS[o.data][1]); }} /></PanelSectionRow>
      <PanelSectionRow><div style={{ fontSize: "12px", padding: "8px 0" }}>{`Estimated load on ${st.chip ? "this device" : "a Steam Deck (this device isn't known)"}: about ${ms.toFixed(ms < 5 ? 1 : 0)} of the 16.7 ms in each frame at 60 fps. ${verdict}`}</div></PanelSectionRow>
    </PanelSection>
    <PanelSection title="Picture">
      {s.style === "vector" && <>
        {slide("blend", "Smooth shading", "0: flat cartoon fills. 100: soft gradients. Real edges stay sharp either way.")}
        {st.chip && st.chip !== "deck" && <PanelSectionRow><ToggleField label="Extra detail" description="Slightly cleaner lines, but the game pauses for a few seconds after every change." checked={s.fine} onChange={(v: any) => set({ fine: v })} /></PanelSectionRow>}
      </>}
      {s.style === "pixel" && <>
        <PanelSectionRow><ToggleField label="Smooth gradients" checked={s.grad} onChange={(v: any) => set({ grad: v })} /></PanelSectionRow>
        <PanelSectionRow><ToggleField label="Clean outlines" checked={s.ink} onChange={(v: any) => set({ ink: v })} /></PanelSectionRow>
        {slide("form", "Form shading")}
      </>}
      {s.style !== "vector" && <>{slide("sharp", "Sharpness")}{slide("edge", "Crisp edges")}</>}{slide("tone", "Realistic colours")}{slide("scan", "Scanlines", "Television-style lines that swell with brightness.")}{slide("mask", "Phosphor mask")}
      {s.style === "photo" && <>{slide("grain", "Film grain")}{slide("vint", "Vintage noise")}{slide("focus", "Character focus")}</>}
    </PanelSection>
    <PanelSection title="Light">
      {slide("shadow", "Shadows", "Shades characters and softens the game's own floor shadows.")}{GLOW && slide("glow", "Glow", "Fire, fireballs and electricity cast light.")}{slide("light", "Lighting")}
      {s.light > 0 && <PanelSectionRow><ToggleField label="Sunset" checked={s.sunset} onChange={(v: any) => set({ sunset: v })} /></PanelSectionRow>}
    </PanelSection>
  </>;
}

function Updates() {
  const [, redraw] = useState(0); useEffect(() => watch(() => redraw(n => n + 1)), []);
  const f = update.found;
  return <PanelSection title={f ? "Update available" : "Updates"}>
    <PanelSectionRow>{f ? `Version ${f.version} is ready (you have ${VERSION}).${f.notes ? " " + f.notes : ""}` : `Version ${VERSION}. ${update.status}`}</PanelSectionRow>
    {f && update.status && <PanelSectionRow>{update.status}</PanelSectionRow>}
    <PanelSectionRow><ButtonItem layout="below" disabled={update.busy} onClick={() => f ? install() : check(VERSION, true)}>{f ? "Update now" : update.busy ? "Checking…" : "Check for updates"}</ButtonItem></PanelSectionRow>
    <PanelSectionRow><ToggleField label="Tell me about updates" description="Checks GitHub every few hours." checked={update.auto} onChange={(v: any) => { setAuto(v); if (v) check(VERSION, false); }} /></PanelSectionRow>
  </PanelSection>;
}

const Icon = () => <svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor"><path d="M3 3h8v4H7v4H3zM13 3a8 8 0 0 1 8 8h-4a4 4 0 0 0-4-4zM3 13h4v4h4v4H3zM21 13a8 8 0 0 1-8 8v-4a4 4 0 0 0 4-4z" /></svg>;

export default definePlugin(() => {
  const t = setInterval(follow, 1500); follow();
  const look = () => check(VERSION, false), first = setTimeout(look, 20000), again = setInterval(look, 600000);
  return { name: "SpriteGlass", titleView: <div className={staticClasses?.Title}>SpriteGlass</div>, content: <><Guard name="Menu"><Content /></Guard><Guard name="Updates"><Updates /></Guard></>, icon: <Icon />, onDismount() { clearInterval(t); clearTimeout(first); clearInterval(again); last = ""; } };
});
