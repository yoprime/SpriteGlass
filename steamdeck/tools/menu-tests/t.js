// Renders the real built menu with stand-in controls, in many situations
const {JSDOM}=require('jsdom'); const d=new JSDOM('<div id=r></div>'); global.window=d.window; global.document=d.window.document; for(const k of ['HTMLElement','Node'])global[k]=d.window[k]; Object.defineProperty(global,'navigator',{value:d.window.navigator,configurable:true});
const React=require('react'),RD=require('react-dom/client'); window.SP_REACT=React; global.SP_REACT=React; global.IS_REACT_ACT_ENVIRONMENT=true;
const args=JSON.parse(process.argv[2]); const N=React.createElement; const seen=[];
const mk=n=>p=>{seen.push([n,p.label]); return N('div',{title:n},p.label,p.description,p.title,p.children)}; const DFL={Router:{MainRunningApp:args.app?{appid:7,display_name:'Game'}:undefined},staticClasses:{Title:'t'}}; for(const n of ['ButtonItem','DropdownItem','Field','PanelSection','PanelSectionRow','SliderField','ToggleField'])DFL[n]=(args.missing||[]).includes(n)?undefined:mk(n); global.DFL=DFL; window.DFL=DFL;
const S=args.state; window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit={connect:()=>({callable:n=>async()=>n==='get_state'||n==='game_changed'?S:'',_version:3})};
console.error=()=>{};
(async()=>{const m=await import('file://'+process.argv[3]); const p=m.default(); const root=RD.createRoot(document.getElementById('r')); let err=''; try{await React.act(async()=>{root.render(p.content)}); await React.act(async()=>{await new Promise(r=>setTimeout(r,50))})}catch(e){err=e.message.slice(0,160)}
 const txt=document.getElementById('r').textContent; console.log(args.n.padEnd(34),err?'CRASH '+err:'ok',txt.length,'|',txt.slice(0,args.show||0)); process.exit()})();
