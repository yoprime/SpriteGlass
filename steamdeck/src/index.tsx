import { ButtonItem, DropdownItem, PanelSection, PanelSectionRow, Router, SliderField, ToggleField, staticClasses } from "@decky/ui";
import { callable, definePlugin } from "@decky/api";
import { useEffect, useRef, useState } from "react";

type Settings = { on: boolean; w: number; h: number; fit: number; mode: "pixel" | "photo"; grad: boolean; shade: boolean; ink: boolean; noise: boolean; scan: boolean };
type State = { app: string; settings: Settings; check: boolean };
const getState = callable<[], State>("get_state");
const gameChanged = callable<[string], State>("game_changed");
const saveSettings = callable<[string, Settings], string>("save");
const setCheck = callable<[boolean], string>("set_check");

const SYSTEMS: [string, number, number, number][] = [
  ["Super Nintendo", 256, 224, 0], ["NES", 256, 240, 0], ["Mega Drive / Genesis", 320, 224, 0], ["Master System", 256, 192, 0], ["PC Engine", 256, 240, 0],
  ["Neo Geo", 320, 224, 0], ["Capcom arcade", 384, 224, 0], ["Midway arcade", 400, 254, 0], ["PlayStation (320×240)", 320, 240, 0], ["Game Boy / Color", 160, 144, 1],
  ["Game Boy Advance", 240, 160, 1], ["DOS (320×200)", 320, 200, 0],
];
const FITS = ["4:3, full height", "Square pixels, full height", "4:3, whole-number scale", "Square pixels, whole-number scale", "Stretched to the whole screen"];

const running = () => { const a = Router.MainRunningApp as { appid?: string | number; display_name?: string } | undefined; return { id: a?.appid ? String(a.appid) : "", name: a?.display_name ?? "" }; };
let last = "";
async function follow() { const { id } = running(); if (id !== last) { last = id; try { await gameChanged(id); } catch (e) { last = "?"; console.error("SpriteGlass", e); } } }

function Content() {
  const [st, setSt] = useState<State | null>(null), [custom, setCustom] = useState(false), [err, setErr] = useState(""), timer = useRef<number>();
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
  const sys = custom ? -1 : SYSTEMS.findIndex(([, w, h, f]) => w === s.w && h === s.h && (f === 0 || s.fit % 2 === 1 || s.fit === 4));
  const toggle = (k: "grad" | "shade" | "ink" | "noise" | "scan", label: string, description?: string) =>
    <PanelSectionRow><ToggleField label={label} description={description} checked={s[k]} onChange={v => set({ [k]: v })} /></PanelSectionRow>;
  return <>
    <PanelSection title={running().name || "This game"}>
      <PanelSectionRow><ToggleField label="Filter" checked={s.on} onChange={v => set({ on: v })} /></PanelSectionRow>
      {err && <PanelSectionRow>{err}</PanelSectionRow>}
      <PanelSectionRow><DropdownItem label="Game system" rgOptions={[...SYSTEMS.map(([label], i) => ({ data: i, label })), { data: -1, label: "Other size" }]} selectedOption={sys < 0 && !custom ? SYSTEMS.findIndex(([, w, h]) => w === s.w && h === s.h) : sys}
        onChange={(o: { data: number }) => { if (o.data < 0) return setCustom(true); const [, w, h, fit] = SYSTEMS[o.data]; setCustom(false); set({ w, h, fit }); }} /></PanelSectionRow>
      {custom && <>
        <PanelSectionRow><SliderField label="Width" value={s.w} min={128} max={512} step={8} showValue onChange={w => set({ w })} /></PanelSectionRow>
        <PanelSectionRow><SliderField label="Height" value={s.h} min={128} max={320} step={1} showValue onChange={h => set({ h })} /></PanelSectionRow>
      </>}
      <PanelSectionRow><DropdownItem label="Picture shape" rgOptions={FITS.map((label, data) => ({ data, label }))} selectedOption={s.fit} onChange={(o: { data: number }) => set({ fit: o.data })} /></PanelSectionRow>
      <PanelSectionRow><ToggleField label="Check the fit" description="Shows the filter's grid. Each square should hold one game pixel, with no red over the picture." checked={st.check} onChange={v => { setSt({ ...st, check: v }); setCheck(v).then(setErr, e => setErr(String(e))); }} /></PanelSectionRow>
    </PanelSection>
    <PanelSection title="Look">
      <PanelSectionRow><DropdownItem label="Artwork" rgOptions={[{ data: "pixel", label: "Pixel art" }, { data: "photo", label: "Digitised" }]} selectedOption={s.mode} onChange={(o: { data: Settings["mode"] }) => set({ mode: o.data })} /></PanelSectionRow>
      {s.mode === "pixel" ? <>{toggle("grad", "Smooth gradients")}{toggle("shade", "Shading")}{toggle("ink", "Clean outlines", "Turn this off first if a game slows down.")}</> : toggle("noise", "Film grain")}
      {toggle("scan", "Scanlines")}
      <PanelSectionRow><ButtonItem layout="below" onClick={() => set({ grad: true, shade: true, ink: true, noise: true, scan: false })}>Reset look</ButtonItem></PanelSectionRow>
    </PanelSection>
  </>;
}

const Icon = () => <svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor"><path d="M3 3h8v4H7v4H3zM13 3a8 8 0 0 1 8 8h-4a4 4 0 0 0-4-4zM3 13h4v4h4v4H3zM21 13a8 8 0 0 1-8 8v-4a4 4 0 0 0 4-4z" /></svg>;

export default definePlugin(() => {
  const t = setInterval(follow, 1500); follow();
  return { name: "SpriteGlass", titleView: <div className={staticClasses.Title}>SpriteGlass</div>, content: <Content />, icon: <Icon />, onDismount() { clearInterval(t); last = ""; } };
});
