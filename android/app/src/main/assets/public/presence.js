"use strict";
  const escP=(s)=>String(s).replace(/[&<>"']/g,(c)=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
/* Rishu live-work presence: small laptop character, live status pill,
   background task cards with progress steps, and a work activity feed. */
(function(){
const STATES={
 idle:{label:"Here with you",icon:"●",color:"#35c48d",laptop:false},
 thinking:{label:"Thinking…",icon:"◐",color:"#f2a03d",laptop:false},
 inspecting:{label:"Inspecting files…",icon:"⌕",color:"#2f7fd0",laptop:true},
 browsing:{label:"Searching…",icon:"◎",color:"#7c5cd6",laptop:false,scene:"searching"},
 searching:{label:"Searching…",icon:"◎",color:"#7c5cd6",laptop:false,scene:"searching"},
 working:{label:"Working on it…",icon:"⌨",color:"#159a7c",laptop:true},
 video:{label:"Creating your video…",icon:"▶",color:"#e0526e",laptop:false,scene:"video"},
 image:{label:"Creating your image…",icon:"✿",color:"#b45fd6",laptop:false,scene:"image"},
 writing:{label:"Writing for you…",icon:"✎",color:"#2f7fd0",laptop:false,scene:"writing"},
 approval:{label:"Needs approval",icon:"!",color:"#e4572e",laptop:true},
 waiting:{label:"Waiting for you",icon:"…",color:"#d99a2b",laptop:false},
 done:{label:"Done ✓",icon:"✓",color:"#35c48d",laptop:false,scene:"celebrating"},
 celebrating:{label:"Yay! Done!",icon:"★",color:"#f2a03d",laptop:false,scene:"celebrating"},
 listening:{label:"Listening…",icon:"🎙",color:"#e0526e",laptop:false,scene:"listening"},
 speaking:{label:"Speaking…",icon:"♪",color:"#159a7c",laptop:false},
 happy:{label:"Happy!",icon:"★",color:"#f2a03d",laptop:false,scene:"celebrating"},
 waving:{label:"Vanakkam!",icon:"👋",color:"#35c48d",laptop:false,scene:"waving"},
 sleeping:{label:"Sleeping… tap to wake",icon:"☾",color:"#7c5cd6",laptop:false,scene:"sleeping"},
 error:{label:"Oh no, try again",icon:"☁",color:"#7a6a5c",laptop:false,scene:"error"},
 sad:{label:"Oh no…",icon:"☁",color:"#7a6a5c",laptop:false,scene:"error"}};
/* Which animated scene a task title/step belongs to */
function sceneFor(text){
  const t=String(text||"").toLowerCase();
  if(/video|reel|short|film|clapper|camera|shoot|edit.*clip/.test(t))return"video";
  if(/image|photo|picture|poster|paint|draw|design|logo|thumbnail/.test(t))return"image";
  if(/search|browse|find|research|news|price|flight|hotel|shop/.test(t))return"searching";
  if(/writ|email|letter|resume|essay|script|caption|document|file/.test(t))return"writing";
  if(/celebrat|done|success|complete/.test(t))return"celebrating";
  return"working"}
let current="idle",customLabel=null;
const activity=[];
function laptopHTML(){return `<span class="rishu-laptop" aria-hidden="true">
  <span class="lap-screen"><i></i><i></i><i></i><b class="lap-caret"></b></span>
  <span class="lap-base"></span><span class="lap-keys"><i></i><i></i><i></i></span></span>`}
/* Animated action-scene props shown around Rishu per task type.
   Pure CSS/SVG, original: video camera+clapper, painting canvas,
   magnifier, writing pencil+paper, confetti stars, Zzz, sound rings,
   rain cloud, thought dots, waving hand arcs. */
function propsHTML(){return `<span class="char-props" aria-hidden="true">
  <span class="prop prop-video"><svg viewBox="0 0 64 48"><rect x="4" y="16" width="36" height="26" rx="6" fill="#3a2b4d"/><path d="M40 24l18-9v24l-18-9z" fill="#e0526e"/><circle cx="16" cy="29" r="6" fill="#bfe9ff"/><circle cx="16" cy="29" r="3" fill="#2f7fd0"/><circle class="rec-dot" cx="33" cy="22" r="3.4" fill="#ff4d5e"/><g class="clapper"><rect x="6" y="4" width="30" height="8" rx="2" fill="#241423"/><path d="M10 4l5 8M20 4l5 8M30 4l5 8" stroke="#fff" stroke-width="3"/></g></svg></span>
  <span class="prop prop-image"><svg viewBox="0 0 64 56"><rect x="8" y="4" width="42" height="38" rx="4" fill="#fffaf2" stroke="#b9a7ec" stroke-width="3"/><circle cx="20" cy="16" r="5" fill="#f2c94c"/><path class="paint-stroke" d="M13 36c8-12 14-6 20-13 5-6 9-3 13 2" fill="none" stroke="#35c48d" stroke-width="4" stroke-linecap="round"/><path d="M20 42l-6 12M40 42l6 12" stroke="#b07d3c" stroke-width="4" stroke-linecap="round"/><g class="brush"><path d="M48 44l10-16 5 4-9 15c-3 1-6-1-6-3Z" fill="#e0526e"/><path d="M58 28l3-6 4 4-2 6Z" fill="#f2c94c"/></g></svg></span>
  <span class="prop prop-search"><svg viewBox="0 0 56 56"><g class="mag"><circle cx="24" cy="24" r="16" fill="#bfe9ff" fill-opacity=".55" stroke="#2f7fd0" stroke-width="5"/><path d="M36 36l14 14" stroke="#3a2b4d" stroke-width="7" stroke-linecap="round"/><path d="M16 20a9 9 0 0 1 6-6" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/></g></svg></span>
  <span class="prop prop-writing"><svg viewBox="0 0 64 56"><rect x="6" y="6" width="36" height="46" rx="4" fill="#fffaf2" stroke="#d8cdf3" stroke-width="3"/><path class="write-line" d="M13 18h22M13 27h22M13 36h14" stroke="#7c5cd6" stroke-width="3.4" stroke-linecap="round"/><g class="pencil"><path d="M40 46L56 18l7 5-15 27-9 4Z" fill="#f2a03d"/><path d="M56 18l3-7 7 5-3 7Z" fill="#e0526e"/><path d="M40 46l-1 8 9-4Z" fill="#3a2233"/></g></svg></span>
  <span class="prop prop-party"><i></i><i></i><i></i><i></i><i></i><i></i></span>
  <span class="prop prop-zzz"><b>z</b><b>z</b><b>Z</b></span>
  <span class="prop prop-rings"><i></i><i></i><i></i></span>
  <span class="prop prop-cloud"><svg viewBox="0 0 64 48"><path d="M18 34a12 12 0 1 1 4-23 15 15 0 0 1 27 5 10 10 0 0 1-2 18Z" fill="#9aa7bd"/><path class="rain" d="M22 40l-3 6M34 40l-3 6M46 40l-3 6" stroke="#2f7fd0" stroke-width="3.4" stroke-linecap="round"/></svg></span>
  <span class="prop prop-think"><i></i><i></i><i></i></span>
  <span class="prop prop-wave"><i></i><i></i></span>
</span>`}
function decorate(){
  document.querySelectorAll(".mobile-brand img,.avatar-wrap img,.hero-art,#skeleton .sk-img").forEach(img=>{
    if(img.parentElement.classList.contains("presence-avatar"))return;
    const wrap=document.createElement("span");wrap.className="presence-avatar rishu-char";
    img.parentNode.insertBefore(wrap,img);wrap.appendChild(img);
    wrap.insertAdjacentHTML("beforeend",laptopHTML()+propsHTML())});
  const stage=document.querySelector("#stage3d");
  if(stage&&!stage.querySelector(".char-props"))
    stage.insertAdjacentHTML("beforeend",`<span class="stage-laptop rishu-char">${laptopHTML()}${propsHTML()}</span>`);
  if(!document.querySelector("#liveWork")){
    const chat=document.querySelector("#view-chat .chat");
    if(chat)chat.insertAdjacentHTML("beforebegin",
      `<div class="live-work" id="liveWork" hidden aria-live="polite"></div>`)}
  if(!document.querySelector("#activityFeed")){
    const today=document.querySelector("#view-today .grid");
    if(today)today.insertAdjacentHTML("beforeend",
      `<article class="card glass"><p class="eyebrow">Live work</p>
       <h3>What Rishu is doing</h3><ul class="activity-feed" id="activityFeed">
       <li class="muted">Nothing running. Ask Rishu for something and watch here.</li></ul></article>`)}
}
function renderActivity(){
  const el=document.querySelector("#activityFeed");if(!el)return;
  el.innerHTML=activity.length?activity.slice(0,8).map(a=>
    `<li><span class="act-dot" style="background:${a.color}"></span>
     <span>${escP(a.text)}</span><small>${escP(a.time)}</small></li>`).join("")
    :`<li class="muted">Nothing running. Ask Rishu for something and watch here.</li>`}
function log(text,state){
  activity.unshift({text:String(text).slice(0,120),color:(STATES[state]||STATES.idle).color,
    time:new Date().toLocaleTimeString([],{hour:"numeric",minute:"2-digit"})});
  activity.length=Math.min(activity.length,30);
  renderActivity()}
function set(state,label){
  current=STATES[state]?state:"idle";customLabel=label||null;
  const meta=STATES[current],text=customLabel||meta.label;
  document.body.dataset.rishuState=current;
  const pill=document.querySelector("#mobilePresence");
  if(pill){pill.textContent=text;pill.style.setProperty("--pill-c",meta.color);
    pill.classList.toggle("pill-live",meta.laptop||current==="approval")}
  const side=document.querySelector("#presenceState");
  if(side)side.textContent=text;
  const badge=document.querySelector(".stage-badge");
  if(badge)badge.textContent=meta.laptop?"💻 "+text.toUpperCase():"3D · LIVE";
  document.querySelectorAll(".presence-avatar,.stage-laptop").forEach(el=>
    el.classList.toggle("typing",meta.laptop||current==="working"));
  if(window.Rishu3D&&Rishu3D.setState){
    const map={inspecting:"thinking",browsing:"thinking",searching:"thinking",
      working:"thinking",video:"talking",image:"happy",writing:"thinking",
      approval:"thinking",waiting:"idle",done:"celebrate",celebrating:"celebrate",
      waving:"wave",sleeping:"sad",error:"sad",speaking:"talking"};
    try{Rishu3D.setState(map[current]||current)}catch{}}
  armSleep();
  return current}
/* Idle a while -> Rishu sleeps; any touch/key wakes with a wave */
let sleepTimer=null;
function armSleep(){
  clearTimeout(sleepTimer);
  if(current!=="idle")return;
  sleepTimer=setTimeout(()=>{if(current==="idle")set("sleeping")},90000)}
["pointerdown","keydown"].forEach(ev=>document.addEventListener(ev,()=>{
  if(current==="sleeping"){set("waving","Vanakkam!");setTimeout(()=>{if(current==="waving")set("idle")},1800)}
  else armSleep()},{passive:true}));
window.addEventListener("offline",()=>set("error","Offline — data safe on device"));
window.addEventListener("online",()=>{set("celebrating","Back online!");setTimeout(()=>set("idle"),2200)});
/* Background task card with animated progress steps */
function task(title,steps){
  decorate();
  const box=document.querySelector("#liveWork");
  const id="task"+Math.random().toString(36).slice(2,8);
  const scene=sceneFor(title+" "+steps.join(" "));
  if(box){box.hidden=false;
    box.innerHTML=`<article class="task-card glass scene-${scene}" id="${id}">
      <header><span class="presence-avatar rishu-char task-char"><img src="${window.RISHU_IMG||'character.svg'}" alt="" width="76" height="76">${laptopHTML()}${propsHTML()}</span>
      <div><strong>${escP(title)}</strong><small class="task-status">Starting…</small></div>
      <span class="task-pct">0%</span></header>
      <div class="progress slim"><span style="width:0%"></span></div>
      <ol class="task-steps">${steps.map(s=>`<li><span class="step-dot"></span>${escP(s)}</li>`).join("")}</ol>
      </article>`;
  }
  log(title+" — started","working");
  let i=-1;
  const card=()=>document.getElementById(id);
  return{
    step(state,label){
      i=Math.min(i+1,steps.length-1);
      set(scene!=="working"?scene:(state||"working"),label);
      const c=card();if(!c)return;
      [...c.querySelectorAll(".task-steps li")].forEach((li,idx)=>{
        li.className=idx<i?"done":idx===i?"active":""});
      const pct=Math.round((i+1)/steps.length*100);
      c.querySelector(".progress span").style.width=pct+"%";
      c.querySelector(".task-pct").textContent=pct+"%";
      c.querySelector(".task-status").textContent=label||steps[i];
      log(steps[i],state||"working")},
    approval(label){set("approval",label||"Needs approval");
      const c=card();if(c)c.querySelector(".task-status").textContent=
        label||"Waiting for your approval";
      log("Needs your approval","approval")},
    done(label){set("celebrating",label||"Done ✓");
      const c=card();
      if(c){[...c.querySelectorAll(".task-steps li")].forEach(li=>li.className="done");
        c.querySelector(".progress span").style.width="100%";
        c.querySelector(".task-pct").textContent="100%";
        c.querySelector(".task-status").textContent=label||"Done ✓";
        setTimeout(()=>{if(box)box.hidden=true;set("idle")},4200)}
      log(title+" — done","done")},
    waiting(label){set("waiting",label||"Waiting for you");
      log("Waiting for you","waiting")}};
}
document.addEventListener("DOMContentLoaded",()=>{decorate();
  set("waving","Vanakkam!");setTimeout(()=>{if(current==="waving")set("idle")},2400)});
if(document.readyState!=="loading"){decorate()}
window.RishuPresence={STATES,set,task,log,decorate,sceneFor,propsHTML,
  get state(){return current}};
})();
