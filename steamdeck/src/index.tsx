import { ButtonItem, DropdownItem, Field, PanelSection, PanelSectionRow, Router, SliderField, ToggleField, staticClasses } from "@decky/ui";
import { callable, definePlugin } from "@decky/api";
import { findGrid } from "./detect";
import { useEffect, useRef, useState } from "react";

type Slider = "form" | "sharp" | "edge" | "shadow" | "glow" | "tone" | "light" | "focus" | "grain" | "vint" | "scan" | "mask";
type Style = "pixel" | "art" | "photo";
type Settings = { on: boolean; w: number; h: number; fit: number; style: Style; grad: boolean; ink: boolean; sunset: boolean; auto: boolean; grid: number[] | null } & Record<Slider, number>;
type State = { app: string; settings: Settings; check: boolean; split: boolean };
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

// What each part costs on the Deck's graphics chip, in thousandths of a second per frame, measured with its own driver. "size" parts grow with the game's resolution
const COST = { pixel: { size: 2.3, flat: 0.9 }, art: { size: 3.4, flat: 0.6 }, photo: { size: 2.3, flat: 0.7 }, ink: 1.7, form: 0.8, scene: 2.6, shadow: 0.6, glow: 0.4, tone: 0.8, edge: 0.6, light: 0.8, noise: 0.3 };
function load(s: Settings) {
  const k = s.w * s.h / 57344, b = COST[s.style], p = s.style === "pixel", f = s.style === "photo"; let t = b.size * k + b.flat;
  if (p && s.ink) t += COST.ink * k; if (p && s.form) t += COST.form * k; if (s.shadow || s.glow) t += COST.scene * k; if (s.shadow) t += COST.shadow; if (s.glow) t += COST.glow * k; if (s.tone) t += COST.tone; if (s.edge) t += COST.edge * k; if (s.light || (f && s.focus)) t += COST.light; if (f && (s.grain || s.vint)) t += COST.noise;
  return t;
}
const GLOW = false;   // the small network still lights up the wrong things, so this waits for the next version
const PLAIN = { form: 70, sharp: 50, edge: 0, shadow: 0, glow: 0, tone: 0, light: 0, focus: 0, scan: 0, grad: true, ink: true };
const PRESETS: [string, Partial<Settings>][] = [
  ["Battery saver", { ...PLAIN, form: 0, ink: false }], ["Clean", PLAIN], ["Crisp", { ...PLAIN, edge: 60 }], ["Realistic", { ...PLAIN, edge: 40, tone: 80, shadow: 80 }], ["Everything", { ...PLAIN, edge: 60, tone: 60, shadow: 100, glow: GLOW ? 80 : 0, light: 40, focus: 50 }],
];

// Look at the game and find its real pixels. Returns new settings, or a message saying what to change
async function detect(app: string, s: Settings): Promise<{ settings?: Settings; error?: string }> {
  const r = await snapshot(); if (!r.png) return { error: r.error };
  const img = new Image(); img.src = "data:image/png;base64," + r.png; await img.decode();
  const c = document.createElement("canvas"); c.width = img.width; c.height = img.height; const x = c.getContext("2d", { willReadFrequently: true }); if (!x) return { error: "Couldn't read the picture." };
  x.drawImage(img, 0, 0); const g = findGrid(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height);
  if (!g) return { error: "Couldn't find clean, square pixels. In the emulator turn off smoothing (bilinear filtering), shaders and CRT effects, go to a scene with plenty in it, then press Detect again." };
  const settings = { ...s, w: g.nw, h: g.nh, grid: [c.width, c.height, g.x, g.y, g.w, g.h] }; const e = await saveSettings(app, settings); return e ? { error: e } : { settings };
}

const running = () => { const a = Router.MainRunningApp as { appid?: string | number; display_name?: string } | undefined; return { id: a?.appid ? String(a.appid) : "", name: a?.display_name ?? "" }; };
let last = "";
let busy = false;
async function follow() { const { id } = running(); if (id !== last) { last = id; try {
      const st = await gameChanged(id); let s = st.settings;
      // A game with the filter on but not found yet: keep looking for a couple of minutes, as games start with logos and black screens
      for (let i = 0; id && s.on && s.auto && !s.grid && i < 12 && last === id; i++) { await new Promise(r => setTimeout(r, i ? 10000 : 6000)); if (busy || last !== id) continue; s = (await getState()).settings; if (!s.on || s.grid) break; const d = await detect(id, s); if (d.settings) break; }
    } catch (e) { last = "?"; console.error("SpriteGlass", e); } } }

function Content() {
  const [st, setSt] = useState<State | null>(null), [custom, setCustom] = useState(false), [err, setErr] = useState(""), [looking, setLooking] = useState(false), timer = useRef<number>();
  useEffect(() => {
    let live = true;
    (async () => { await follow(); const s = await getState(); if (live) { setSt(s); setCustom(!SYSTEMS.some(([, w, h]) => w === s.settings.w && h === s.settings.h)); } })().catch(e => setErr(String(e)));
    return () => { live = false; };
  }, []);
  if (!st) return <PanelSection>{err || "Loading…"}</PanelSection>;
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
    <PanelSectionRow><SliderField label={label} description={description} value={s[k]} min={0} max={100} step={5} showValue valueSuffix="%" onChange={v => set({ [k]: v })} /></PanelSectionRow>;
  const ms = load(s), verdict = ms > 11 ? "Heavy: may drop below 60 fps in demanding emulators." : ms > 7 ? "Moderate." : "Light.";
  return <>
    <PanelSection title={running().name || "This game"}>
      <PanelSectionRow><ToggleField label="Filter" checked={s.on} onChange={v => { set({ on: v }); if (v && s.auto && !s.grid) look({ ...s, on: true }); }} /></PanelSectionRow>
      {err && <PanelSectionRow>{err}</PanelSectionRow>}
      <PanelSectionRow><ToggleField label="Compare" description="Left half: filter off. Right half: on." checked={st.split} disabled={!s.on} onChange={v => { setSt({ ...st, split: v }); setSplit(v).then(setErr, e => setErr(String(e))); }} /></PanelSectionRow>
      <PanelSectionRow><ToggleField label="Find the game's pixels for me" description={looking ? "Looking…" : s.auto ? (s.grid ? `Found: ${s.w} × ${s.h} pixels.` : "Not found yet.") : "Off: set the size yourself below."} checked={s.auto} onChange={v => { set({ auto: v }); if (v && s.on && !s.grid) look({ ...s, auto: true }); }} /></PanelSectionRow>
      {s.auto ? <PanelSectionRow><ButtonItem layout="below" disabled={looking} onClick={() => look(s)}>{looking ? "Looking…" : "Detect again"}</ButtonItem></PanelSectionRow> : <>
      <PanelSectionRow><DropdownItem label="Game system" rgOptions={[...SYSTEMS.map(([label], i) => ({ data: i, label })), { data: -1, label: "Other size" }]} selectedOption={sys < 0 && !custom ? SYSTEMS.findIndex(([, w, h]) => w === s.w && h === s.h) : sys}
        onChange={(o: { data: number }) => { if (o.data < 0) return setCustom(true); const [, w, h, fit] = SYSTEMS[o.data]; setCustom(false); set({ w, h, fit }); }} /></PanelSectionRow>
      {custom && <>
        <PanelSectionRow><SliderField label="Width" value={s.w} min={128} max={512} step={8} showValue onChange={w => set({ w })} /></PanelSectionRow>
        <PanelSectionRow><SliderField label="Height" value={s.h} min={128} max={320} step={1} showValue onChange={h => set({ h })} /></PanelSectionRow>
      </>}
      <PanelSectionRow><DropdownItem label="Picture shape" rgOptions={FITS.map((label, data) => ({ data, label }))} selectedOption={s.fit} onChange={(o: { data: number }) => set({ fit: o.data })} /></PanelSectionRow>
      </>}
      <PanelSectionRow><ToggleField label="Check the fit" description="Shows the filter's grid. Each square should hold one game pixel, with no red over the picture." checked={st.check} onChange={v => { setSt({ ...st, check: v }); setCheck(v).then(setErr, e => setErr(String(e))); }} /></PanelSectionRow>
    </PanelSection>
    <PanelSection title="Look">
      <PanelSectionRow><DropdownItem label="Artwork" rgOptions={[{ data: "pixel", label: "Drawn pixel art" }, { data: "art", label: "Illustrated" }, { data: "photo", label: "Digitised" }]} selectedOption={s.style}
        onChange={(o: { data: Style }) => set({ style: o.data, ...(o.data === "photo" && !s.grain && !s.vint ? { grain: 50, vint: 40 } : {}) })} /></PanelSectionRow>
      <PanelSectionRow><DropdownItem label="Quick presets" strDefaultLabel="Choose…" rgOptions={PRESETS.map(([label], data) => ({ data, label }))} selectedOption={null} onChange={(o: { data: number }) => set(PRESETS[o.data][1])} /></PanelSectionRow>
      <PanelSectionRow><Field label="Estimated load" description={`About ${ms.toFixed(0)} of the 16.7 ms in each frame. ${verdict}`} focusable /></PanelSectionRow>
    </PanelSection>
    <PanelSection title="Picture">
      {s.style === "pixel" && <>
        <PanelSectionRow><ToggleField label="Smooth gradients" checked={s.grad} onChange={v => set({ grad: v })} /></PanelSectionRow>
        <PanelSectionRow><ToggleField label="Clean outlines" checked={s.ink} onChange={v => set({ ink: v })} /></PanelSectionRow>
        {slide("form", "Form shading")}
      </>}
      {slide("sharp", "Sharpness")}{slide("edge", "Crisp edges")}{slide("tone", "Realistic colours")}{slide("scan", "Scanlines", "Television-style lines that swell with brightness.")}{slide("mask", "Phosphor mask")}
      {s.style === "photo" && <>{slide("grain", "Film grain")}{slide("vint", "Vintage noise")}{slide("focus", "Character focus")}</>}
    </PanelSection>
    <PanelSection title="Light">
      {slide("shadow", "Shadows", "Shades characters and softens the game's own floor shadows.")}{GLOW && slide("glow", "Glow", "Fire, fireballs and electricity cast light.")}{slide("light", "Lighting")}
      {s.light > 0 && <PanelSectionRow><ToggleField label="Sunset" checked={s.sunset} onChange={v => set({ sunset: v })} /></PanelSectionRow>}
    </PanelSection>
  </>;
}

const Icon = () => <svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor"><path d="M3 3h8v4H7v4H3zM13 3a8 8 0 0 1 8 8h-4a4 4 0 0 0-4-4zM3 13h4v4h4v4H3zM21 13a8 8 0 0 1-8 8v-4a4 4 0 0 0 4-4z" /></svg>;

export default definePlugin(() => {
  const t = setInterval(follow, 1500); follow();
  return { name: "SpriteGlass", titleView: <div className={staticClasses.Title}>SpriteGlass</div>, content: <Content />, icon: <Icon />, onDismount() { clearInterval(t); last = ""; } };
});
