"use strict";
  const escP=(s)=>String(s).replace(/[&<>"']/g,(c)=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
/* Rishu live-work presence: small laptop character, live status pill,
   background task cards with progress steps, and a work activity feed. */
(function(){
const STATES={
 idle:{label:"Here with you",icon:"●",color:"#35c48d",laptop:false},
 thinking:{label:"Thinking…",icon:"◐",color:"#f2a03d",laptop:true},
 inspecting:{label:"Inspecting files…",icon:"⌕",color:"#2f7fd0",laptop:true},
 browsing:{label:"Browsing…",icon:"◎",color:"#7c5cd6",laptop:true},
 working:{label:"Working on it…",icon:"⌨",color:"#159a7c",laptop:true},
 approval:{label:"Needs approval",icon:"!",color:"#e4572e",laptop:true},
 waiting:{label:"Waiting for you",icon:"…",color:"#d99a2b",laptop:false},
 done:{label:"Done ✓",icon:"✓",color:"#35c48d",laptop:false},
 listening:{label:"Listening…",icon:"🎙",color:"#e0526e",laptop:false},
 speaking:{label:"Speaking…",icon:"♪",color:"#159a7c",laptop:false},
 happy:{label:"Happy!",icon:"★",color:"#f2a03d",laptop:false},
 sad:{label:"Oh no…",icon:"☁",color:"#7a6a5c",laptop:false}};
let current="idle",customLabel=null;
const activity=[];
function laptopHTML(){return `<span class="rishu-laptop" aria-hidden="true">
  <span class="lap-screen"><i></i><i></i><i></i><b class="lap-caret"></b></span>
  <span class="lap-base"></span><span class="lap-keys"><i></i><i></i><i></i></span></span>`}
function decorate(){
  document.querySelectorAll(".mobile-brand img,.avatar-wrap img,.hero-art").forEach(img=>{
    if(img.parentElement.classList.contains("presence-avatar"))return;
    const wrap=document.createElement("span");wrap.className="presence-avatar";
    img.parentNode.insertBefore(wrap,img);wrap.appendChild(img);
    wrap.insertAdjacentHTML("beforeend",laptopHTML())});
  const stage=document.querySelector("#stage3d");
  if(stage&&!stage.querySelector(".rishu-laptop"))
    stage.insertAdjacentHTML("beforeend",`<span class="stage-laptop">${laptopHTML()}</span>`);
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
    el.classList.toggle("typing",meta.laptop));
  if(window.Rishu3D&&Rishu3D.setState){
    const map={inspecting:"thinking",browsing:"thinking",working:"thinking",
      approval:"thinking",waiting:"idle",done:"happy",speaking:"talking"};
    try{Rishu3D.setState(map[current]||current)}catch{}}
  return current}
/* Background task card with animated progress steps */
function task(title,steps){
  decorate();
  const box=document.querySelector("#liveWork");
  const id="task"+Math.random().toString(36).slice(2,8);
  if(box){box.hidden=false;
    box.innerHTML=`<article class="task-card glass" id="${id}">
      <header><span class="presence-avatar mini"><img src="${window.RISHU_IMG||'character.svg'}" alt="" width="34" height="34">${laptopHTML()}</span>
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
      i=Math.min(i+1,steps.length-1);set(state||"working",label);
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
    done(label){set("done",label||"Done ✓");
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
document.addEventListener("DOMContentLoaded",()=>{decorate();set("idle")});
if(document.readyState!=="loading"){decorate()}
window.RishuPresence={STATES,set,task,log,decorate,
  get state(){return current}};
})();
