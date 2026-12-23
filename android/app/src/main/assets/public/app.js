"use strict";
if(typeof window.RishuIcon!=="function")window.RishuIcon=()=>"✨";
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const KEY="rishu-demo-v1";
const uid=()=>Math.random().toString(36).slice(2,9);
const seed=()=>({
  settings:{language:"tanglish",languageMode:"auto",detectedLanguage:"tanglish",tone:"Friendly & focused",approval:true,memory:true,voice:true},
  tasks:[],
  memories:[],
  goals:[],
  reminders:[],
  usage:{month:"",messages:0,day:"",dayMessages:0,lastSend:0},userName:"",
  messages:[{from:"rishu",text:"Vanakkam! Naan Rishu. Eppadi irukeenga?"}]
});
/* Crash-safe state load: corrupt/partial/legacy storage can never blank
   the app — missing pieces fall back to seed defaults, wrong types reset. */
const R=window.RishuResilience;
function normalizeState(raw){
  const base=seed(),st=(raw&&typeof raw==="object"&&!Array.isArray(raw))?raw:{};
  const out={...base,...st};
  out.settings={...base.settings,...(st.settings&&typeof st.settings==="object"?st.settings:{})};
  for(const k of["tasks","memories","goals","reminders","messages"])
    if(!Array.isArray(out[k]))out[k]=base[k];
  const sid=v=>/^[a-z0-9]+$/i.test(String(v||""))?String(v):uid();
  const txt=(v,n=500)=>typeof v==="string"?v.slice(0,n):"";
  out.tasks=out.tasks.filter(x=>x&&typeof x==="object").map(x=>({id:sid(x.id),text:txt(x.text,200),done:!!x.done,sample:!!x.sample})).filter(x=>x.text);
  out.memories=out.memories.filter(x=>x&&typeof x==="object").map(x=>({id:sid(x.id),text:txt(x.text,300),sample:!!x.sample})).filter(x=>x.text);
  out.goals=out.goals.filter(x=>x&&typeof x==="object").map(x=>({id:sid(x.id),title:txt(x.title,200),progress:Math.max(0,Math.min(100,Number(x.progress)||0)),sample:!!x.sample})).filter(x=>x.title);
  out.reminders=out.reminders.filter(x=>x&&typeof x==="object").map(x=>({id:sid(x.id),text:txt(x.text,200),time:txt(x.time,20)||"09:00",sample:!!x.sample})).filter(x=>x.text);
  out.messages=out.messages.filter(m=>m&&typeof m==="object"&&typeof m.text==="string")
    .map(m=>({id:sid(m.id),from:m.from==="user"?"user":"rishu",text:txt(m.text,2000),sample:!!m.sample,approval:!!m.approval}));
  if(!out.messages.length)out.messages=base.messages;
  if(!["free","plus","pro"].includes(out.plan))out.plan="free";
  if(!["navy","teal","maroon","charcoal","royal"].includes(out.outfit))out.outfit="navy";
  out.onboarded=!!out.onboarded;out.feedAck=!!out.feedAck;out.userName=txt(st.userName,40);
  out.positiveActions=Math.max(0,Math.floor(Number(out.positiveActions)||0));
  for(const k of["tasks","memories","goals","reminders","messages"])out[k]=out[k].filter(x=>!x.sample&&!/^Sample:/.test(x.text||x.title||""));
  if(!out.messages.length)out.messages=base.messages;
  out.messages=out.messages.slice(-60);
  const u=(st.usage&&typeof st.usage==="object")?st.usage:{};
  out.usage={month:txt(u.month,7),messages:Math.max(0,Math.floor(Number(u.messages)||0)),
    day:txt(u.day,10),dayMessages:Math.max(0,Math.floor(Number(u.dayMessages)||0)),
    lastSend:Math.max(0,Number(u.lastSend)||0),
    voiceSeconds:Math.max(0,Math.floor(Number(u.voiceSeconds)||0))};
  return out}
let state=normalizeState(R?R.readJSON(KEY,null)
  :(()=>{try{return JSON.parse(localStorage.getItem(KEY))}catch{return null}})());
const save=()=>{if(R)R.writeJSON(KEY,state);
  else try{localStorage.setItem(KEY,JSON.stringify(state))}catch{}};
if(state.settings.language==="english")state.settings.language="en";
if(!state.settings.languageMode)state.settings.languageMode="auto";
if(!state.settings.detectedLanguage)state.settings.detectedLanguage=state.settings.language||"tanglish";
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let toastTimer;
function toast(msg){const t=$("#toast");if(!t)return;t.textContent=msg;t.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.classList.remove("show"),3200)}
let liveTask=null;
function setPresence(mode,label){
  if(window.RishuPresence){RishuPresence.set(mode,label);return}
  $("#presenceState").textContent=label||mode;
  $("#mobilePresence").textContent=label||mode;
  if(window.Rishu3D)Rishu3D.setState(mode)}

/* Tabs */
const VIEWS=[
 ["chat","💬","Chat","Talk, plan, remember","#e4572e","Main"],
 ["feed","📰","Feed","Briefings made for you","#f2a03d","Main"],
 ["today","☀️","Today","Tasks, focus, check-in","#d99a2b","Main"],
 ["goals","🎯","Goals","Progress Rishu tracks","#159a7c","Main"],
 ["memory","🧠","Memory","What Rishu remembers","#7c5cd6","Your life"],
 ["schedule","⏰","Schedule","Reminders that follow up","#e0526e","Your life"],
 ["voice","🎙️","Voice","Talk instead of typing","#e4572e","Your life"],
 ["library","📚","Library","Files & creations","#b07d3c","Your life"],
 ["spaces","✨","Spaces","Mini-apps for you","#7c5cd6","Your life"],
 ["ideas","💡","Ideas","Things to try with Rishu","#d99a2b","Your life"],
 ["do","🛠️","Do anything","Every workflow A–Z","#159a7c","Do & connect"],
 ["connect","🔌","Connect","All your apps, with permission","#2f7fd0","Do & connect"],
 ["plans","👑","Plans","Free, Plus, Pro","#d99a2b","Do & connect"],
 ["settings","⚙️","Settings","Persona, privacy, theme","#7a6a5c","Do & connect"]];
const viewBtn=([id,icon,label],prefix)=>`<button role="tab" id="${prefix}-${id}" data-view="${id}" aria-selected="${id==="chat"}" aria-controls="view-${id}"><span class="nav-ico" aria-hidden="true">${RishuIcon(icon)}</span>${label}</button>`;
function buildNav(el){let group="";el.innerHTML=VIEWS.map(v=>{
  const head=v[5]!==group?`<p class="nav-group">${group=v[5]}</p>`:"";
  return head+viewBtn(v,"tab")}).join("")}
buildNav($("#nav"));
/* Mobile: five clear tabs; More opens every remaining section */
const BOTTOM=["chat","feed","ideas","goals","library"];
if($("#bottomNav"))$("#bottomNav").innerHTML=BOTTOM.map(id=>viewBtn(VIEWS.find(v=>v[0]===id),"btab")).join("")+
  `<button type="button" id="moreBtn" aria-label="More sections"><span class="nav-ico" aria-hidden="true">${RishuIcon("sparkles")}</span>More</button>`;
 $("#moreBtn")?.addEventListener("click",()=>{const ms=$("#moreSheet");ms.hidden=false;$("#moreClose").focus()});
if($("#drawerTabs"))$("#drawerTabs").innerHTML=[["chat","Main chat"],["feed","Feed"],["ideas","Ideas"],["goals","Goals"],["library","Library"]]
  .map(([id,label])=>{const v=VIEWS.find(x=>x[0]===id);
    return `<button type="button" data-view="${id}"><span class="nav-ico" aria-hidden="true">${RishuIcon(v[1])}</span>${label}</button>`}).join("");
const drawer=$("#drawer"),drawerScrim=$("#drawerScrim");
function setDrawer(open){if(!drawer){document.getElementById("tcs-profile-btn")?.click();return}drawer.hidden=!open;if(drawerScrim)drawerScrim.hidden=!open;
  document.body.classList.toggle("drawer-open",open);
  if(open)$("#drawerClose").focus();else $("#drawerBtn")?.focus()}
$("#drawerBtn")?.addEventListener("click",()=>setDrawer(true));
$("#drawerClose")?.addEventListener("click",()=>setDrawer(false));
drawerScrim?.addEventListener("click",()=>setDrawer(false));
drawer?.addEventListener("click",e=>{if(e.target.closest("[data-view],[data-open-palette]"))setDrawer(false);
  const sc=e.target.closest("[data-side-chat]");
  if(sc){setDrawer(false);showView("chat");sendMessage("Open side chat: "+sc.dataset.sideChat)}});
$("#newChatBtn")?.addEventListener("click",()=>{setDrawer(false);showView("chat");
  state.messages=[{id:uid(),from:"rishu",text:"New chat. Enna pannalaam da?"}];save();renderMessages()});
function personalizeGreeting(){const nm=state.userName||(()=>{try{return localStorage.getItem("rishu-user-name")||""}catch{return""}})();
  const g=$("#greeting");if(g)g.textContent=nm?`Vanakkam ${nm}. Innaiku enna pannalam?`:"Vanakkam. Innaiku enna pannalam?";
  const mp=$("#mobilePresence");if(mp&&nm)mp.textContent=`${nm} kooda irukken`}
$("#callBtn")?.addEventListener("click",()=>{showView("voice");
  const nm=state.userName||"";const greet=nm?`Vanakkam ${nm}, naan Rishu. Pesunga, naan kekuren.`:"Vanakkam, naan Rishu. Pesunga, naan kekuren.";
  const vs=$("#voiceStatus");
  if(!window.SpeechRecognition&&!window.webkitSpeechRecognition){
    if(vs)vs.textContent=greet+" Indha browser-la voice recognition illa — keezha type pannunga, naan reply pandren.";
    speakReply(greet);$("#voiceInput")?.focus();return}
  if(vs)vs.textContent=greet+" Mic permission ketta Allow pannunga.";
  speakReply(greet);setTimeout(()=>{if(!listening)$("#micBtn")?.click()},900)});
$("#giftBtn")?.addEventListener("click",()=>{
  showView("chat");const today=localDay(new Date());let gift={};
  try{gift=JSON.parse(localStorage.getItem("rishu-gift")||"{}")}catch{}
  const quotes=["Slow-aa ponaalum, nikkama pona dhaan win.","Neenga ninaichadha vida neenga strong.","Chinna step daily, periya result oru naal.","Sirippu dhaan best medicine.","Try pandradhu dhaan first win."];
  const q=quotes[[...today].reduce((a,c)=>a+c.charCodeAt(0),0)%quotes.length];
  const nm=state.userName?" "+state.userName:"";
  if(gift.day===today){addMessage("rishu",`Innaiku gift already eduthuteenga${nm}. Balance: ${gift.coins||0} Rishu coins. Innaiku vaarthai: "${q}" Naalaikku pudhu gift varum, wait pannunga.`);
    toast(`🎁 ${gift.coins||0} Rishu coins`);return}
  const won=10+([...today].reduce((a,c)=>a+c.charCodeAt(0),0)%41);
  gift={day:today,coins:(gift.coins||0)+won,streak:(gift.streak||0)+1};
  try{localStorage.setItem("rishu-gift",JSON.stringify(gift))}catch{}
  addMessage("rishu",`Surprise${nm}! Innaiku gift: ${won} Rishu coins. Total balance: ${gift.coins} coins. Streak: ${gift.streak} naal. Innaiku vaarthai: "${q}" Naalaikkum vaanga, pudhu gift irukkum.`);
  toast(`🎁 +${won} Rishu coins`)});
if(state.feedAck)$("#feedInstructions").hidden=true;
$("#feedGotItBtn")?.addEventListener("click",()=>{$("#feedInstructions").hidden=true;state.feedAck=true;save();toast("Feed instructions saved")});
$("#feedEditBtn")?.addEventListener("click",()=>{const i=$("#feedPrompt");i?.focus();i?.scrollIntoView({block:"center"})});
document.addEventListener("click",e=>{
  const cat=e.target.closest("[data-goal-cat]");
  if(cat){const i=$("#goalInput");i.value=cat.dataset.goalCat+": ";i.focus();i.scrollIntoView({block:"center"})}
  const lt=e.target.closest("[data-lib-tab]");
  if(lt){$$("[data-lib-tab]").forEach(b=>b.setAttribute("aria-selected",String(b===lt)));
    const media=lt.dataset.libTab==="media";
    $("#mediaGrid").hidden=!media;$("#libraryList").hidden=media;$("#libraryForm").hidden=media}
});
if($("#exploreGrid"))$("#exploreGrid").innerHTML=VIEWS.filter(v=>v[0]!=="chat").map(([id,icon,label,desc,color],i)=>
  `<button type="button" class="tile" data-view="${id}" style="--tile-c:${color};animation-delay:${i*35}ms">
   <span class="tile-ico" aria-hidden="true">${RishuIcon(icon)}</span><strong>${label}</strong><small>${desc}</small></button>`).join("");
if($("#moreGrid"))$("#moreGrid").innerHTML=VIEWS.map(([id,icon,label,desc,color])=>
  `<button type="button" class="tile" data-view="${id}" style="--tile-c:${color}">
   <span class="tile-ico" aria-hidden="true">${RishuIcon(icon)}</span><strong>${label}</strong><small>${desc}</small></button>`).join("");
const moreSheet=$("#moreSheet");
 $("#moreClose")?.addEventListener("click",()=>{moreSheet.hidden=true;$("#drawerBtn")?.focus()});
moreSheet?.addEventListener("click",e=>{if(e.target===moreSheet||e.target.closest("[data-view]"))moreSheet.hidden=true});

/* Theme: warm light default, dark toggle, persisted */
function applyTheme(theme,persist=true){
  if(theme==="dark")document.documentElement.dataset.theme="dark";
  else delete document.documentElement.dataset.theme;
  if(persist){if(R)R.storageSet("rishu-theme",theme);else try{localStorage.setItem("rishu-theme",theme)}catch{}}
  $$("[data-theme-toggle]").forEach(b=>{const dark=theme==="dark";
    if(b.classList.contains("theme-toggle"))b.innerHTML=RishuIcon(dark?"sun":"moon");
    b.setAttribute("aria-label",dark?"Switch to light mode":"Switch to dark mode")});
  const meta=document.querySelector('meta[name="theme-color"]');
  if(meta)meta.content=theme==="dark"?"#0b0b0f":"#fbf5ec";}
applyTheme(document.documentElement.dataset.theme==="light"?"light":"dark",false);
document.addEventListener("click",e=>{
  if(e.target.closest("[data-theme-toggle]")){
    const next=document.documentElement.dataset.theme==="dark"?"light":"dark";
    applyTheme(next);toast(next==="dark"?"Cozy dark mode 🌙":"Warm light mode ☀️");return}
  const set=e.target.closest("[data-theme-set]");
  if(set){applyTheme(set.dataset.themeSet);toast(set.dataset.themeSet==="dark"?"Cozy dark mode 🌙":"Warm light mode ☀️")}});

/* Command palette: Ctrl/Cmd+K, sections + workflows + connectors */
const palette=$("#commandPalette"),paletteInput=$("#paletteInput"),paletteList=$("#paletteList");
let paletteItems=[],paletteSel=0,lastFocus=null;
function paletteData(){
  const items=VIEWS.map(([id,icon,label,desc,color])=>({kind:"Section",icon,label,desc,color,act:()=>showView(id)}));
  (window.RishuWorkflows||[]).forEach(w=>items.push({kind:"Workflow",icon:w.icon,label:w.name,desc:w.desc,color:"#159a7c",
    act:()=>{showView("do");document.querySelector(`[data-workflow="${w.kind}"]`)?.click()}}));
  (window.RishuConnectors||[]).forEach(c=>items.push({kind:"Connector",icon:c.icon,label:c.name,desc:c.scopes,color:c.color,
    act:()=>{showView("connect");const q=$("#connectorSearch");if(q){q.value=c.name;q.dispatchEvent(new Event("input",{bubbles:true}))}}}));
  items.push({kind:"Action",icon:"🌙",label:"Toggle dark mode",desc:"Warm light / cozy dark",color:"#7c5cd6",
    act:()=>applyTheme(document.documentElement.dataset.theme==="dark"?"light":"dark")});
  items.push({kind:"Action",icon:"☀️",label:"Plan my day",desc:"Ask Rishu in chat",color:"#f2a03d",
    act:()=>{showView("chat");sendMessage("Plan my day")}});
  return items}
function renderPalette(){
  const q=paletteInput.value.trim().toLowerCase();
  paletteItems=paletteData().filter(i=>!q||(i.label+" "+i.desc+" "+i.kind).toLowerCase().includes(q)).slice(0,40);
  paletteSel=Math.min(paletteSel,Math.max(0,paletteItems.length-1));
  paletteList.innerHTML=paletteItems.length?paletteItems.map((i,idx)=>
    `<button type="button" role="option" aria-selected="${idx===paletteSel}" class="palette-item${idx===paletteSel?" sel":""}" data-pal="${idx}" style="--tile-c:${i.color}">
     <span class="tile-ico" aria-hidden="true">${RishuIcon(i.icon)}</span>
     <span><strong>${esc(i.label)}</strong><small>${esc(i.desc)}</small></span>
     <span class="pal-kind">${i.kind}</span></button>`).join("")
    :`<div class="palette-empty">🌱 Nothing matches “${esc(paletteInput.value)}”.<br>Try “flights”, “Gmail” or “goals”.</div>`}
function openPalette(){if(!palette)return;lastFocus=document.activeElement;if(moreSheet)moreSheet.hidden=true;
  palette.hidden=false;paletteInput.value="";paletteSel=0;renderPalette();paletteInput.focus()}
function closePalette(){if(palette)palette.hidden=true;if(lastFocus)lastFocus.focus()}
document.addEventListener("click",e=>{
  if(e.target.closest("[data-open-palette]")){openPalette();return}
  const item=e.target.closest("[data-pal]");
  if(item){const it=paletteItems[+item.dataset.pal];closePalette();if(it)it.act()}});
palette?.addEventListener("click",e=>{if(e.target===palette)closePalette()});
paletteInput?.addEventListener("input",()=>{paletteSel=0;renderPalette()});
paletteInput?.addEventListener("keydown",e=>{
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();
    paletteSel=(paletteSel+(e.key==="ArrowDown"?1:-1)+paletteItems.length)%Math.max(1,paletteItems.length);
    renderPalette();paletteList.querySelector(".sel")?.scrollIntoView({block:"nearest"})}
  else if(e.key==="Enter"){e.preventDefault();const it=paletteItems[paletteSel];closePalette();if(it)it.act()}});
document.addEventListener("keydown",e=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){e.preventDefault();
    (!palette||palette.hidden)?openPalette():closePalette()}
  else if(e.key==="Escape"){if(palette&&!palette.hidden)closePalette();
    else if(moreSheet&&!moreSheet.hidden)moreSheet.hidden=true}});
const stageHome=document.querySelector(".stage-wrap");
function moveStage(slot){const st=$("#stage3d");if(!st)return;
  if(slot){slot.innerHTML="";slot.appendChild(st);st.classList.add("in-slot")}
  else if(stageHome){stageHome.prepend(st);st.classList.remove("in-slot")}
  window.dispatchEvent(new Event("resize"))}
function showView(id){if(!VIEWS.some(v=>v[0]===id))id="chat";
  $$(".view").forEach(v=>v.classList.toggle("active",v.id==="view-"+id));
  moveStage(id==="voice"?$("#voiceStageSlot"):null);
  $$("#nav [data-view],#bottomNav [data-view]").forEach(b=>b.setAttribute("aria-selected",String(b.dataset.view===id)));
  try{history.replaceState(null,"","#"+id)}catch{}
  window.scrollTo({top:0,behavior:"auto"})}
window.addEventListener("hashchange",()=>{const id=location.hash.slice(1);
  if(VIEWS.some(v=>v[0]===id))showView(id)});
document.addEventListener("click",e=>{const b=e.target.closest("[data-view]");if(b)showView(b.dataset.view);
  const p=e.target.closest("[data-prompt]");if(p){showView("chat");sendMessage(p.dataset.prompt)}});

/* Header / language: auto-detect and reply in the user's language */
function currentLang(){if(!window.RishuLang)return"en";
  return state.settings.languageMode==="auto"
    ?(state.settings.detectedLanguage||state.settings.language||"tanglish")
    :(state.settings.language||"en")}
function langStrings(){return window.RishuLang?RishuLang.strings(currentLang()):{}}
function observeLanguage(text){if(!window.RishuLang)return currentLang();
  if(state.settings.languageMode!=="auto")return currentLang();
  const d=RishuLang.detect(text);
  if(d.confidence>=0.45){state.settings.detectedLanguage=d.code;
    state.settings.language=d.code;save();applyLanguage()}
  return currentLang()}
function fillLanguageSelect(sel,includeAuto){if(!sel||!window.RishuLang)return;
  sel.innerHTML=(includeAuto?'<option value="auto">🌐 Auto — detect my language</option>':"")+
    RishuLang.codes.map(c=>`<option value="${c}">${RishuLang.LANGUAGES[c].native} · ${RishuLang.LANGUAGES[c].name}</option>`).join("")}
function applyLanguage(){const L=langStrings(),code=currentLang();
  if(!L.greeting)return;
  $("#greeting").textContent=L.greeting;
  if($("#heroTitle"))$("#heroTitle").textContent=L.hero;
  const ci=$("#chatInput");if(ci)ci.placeholder=L.placeholder;
  document.documentElement.lang=L.bcp47;document.documentElement.dir=L.dir||"ltr";
  const sel=$("#languageSelect");
  if(sel)sel.value=state.settings.languageMode==="auto"?"auto":state.settings.language;
  const ob=$("#obLanguageSelect");if(ob)ob.value=code;
  const note=$("#detectedLanguageNote");
  if(note)note.textContent=state.settings.languageMode==="auto"
    ?`Auto: replying in ${L.native} — speak or type in any language and Rishu follows.`
    :`Fixed: replying in ${L.native}. Switch to Auto to follow your language.`;
  if($("#quickPrompts"))$("#quickPrompts").innerHTML=L.quick.map(q=>`<button type="button" data-prompt="${esc(q)}">${esc(q)}</button>`).join("");
  $$("#nav [data-view],#bottomNav [data-view],#drawerTabs [data-view]").forEach(b=>{const label=L.nav&&L.nav[b.dataset.view];if(!label)return;
    const nodes=[...b.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim());
    if(nodes.length)nodes[nodes.length-1].textContent=label});
  const dl=$("#dateLine");if(dl)dl.textContent=new Date().toLocaleDateString(L.bcp47,{weekday:"long",day:"numeric",month:"long"});
  setPresence("idle")}


/* Chat */
function renderMessages(){if(!state.messages.length){
  $("#messages").innerHTML=`<div class="chat-empty"><span class="presence-avatar rishu-char"><img src="${window.RISHU_IMG||"character.svg"}" alt="Rishu waving hello" width="132" height="132">${window.RishuPresence?RishuPresence.propsHTML():""}</span><strong>Vanakkam${state.userName?" "+esc(state.userName):""}! Naan Rishu</strong><p>Pesalam vaanga — eppadi irukeenga nu sollunga, illa enna help venum nu sollunga, naan seiren.</p></div>`;return}
  $("#messages").innerHTML=state.messages.map(m=>{
  if(m.approval)return `<div class="msg rishu approval"><small>Rishu · approval needed</small>${esc(m.text)}<div class="row"><button class="btn primary" data-approve="${esc(m.id)}">Approve demo action</button><button class="btn ghost" data-decline="${esc(m.id)}">Not now</button></div></div>`;
  const att=m.att?`<div class="att">${m.att.preview&&m.att.kind==="image"?`<img src="${m.att.preview}" alt="Attached image">`:m.att.preview&&m.att.kind==="video"?`<video src="${m.att.preview}" controls playsinline></video>`:""}<span>📎 ${esc(m.att.name)} · ${esc(m.att.type||m.att.kind)} · ${esc(m.att.sizeText||"")}</span></div>`:"";return `<div class="msg ${m.from==="user"?"user":"rishu"}${m.sample?" sample":""}" data-mid="${esc(m.id||"")}"><small>${m.from==="rishu"?"Rishu":"You"}${m.sample?" · sample":""}</small>${att}${esc(m.text)}</div>`}).join("");
  const box=$("#messages");box.scrollTop=box.scrollHeight}
function addMessage(from,text,extra={}){state.messages.push({id:uid(),from,text,...extra});state.messages=state.messages.slice(-60);save();renderMessages()}
const MEMORY_CAPS={free:50,plus:5000,pro:null};
function memoryCapReached(){const cap=MEMORY_CAPS[state.plan||"free"];
  return cap!==null&&cap!==undefined&&state.memories.length>=cap}
function replyFor(text,lang){
  const t=text.toLowerCase(),L=window.RishuLang?RishuLang.strings(lang||currentLang()):langStrings();
  const _lc=lang||currentLang();
  if(window.RishuLang&&RishuLang.phraseReply&&!["tanglish","hinglish"].includes(_lc)){
    const _pr=RishuLang.phraseReply(text,_lc);if(_pr)return _pr;
    if(_lc!=="en"&&text.trim().split(/\s+/).length<=6&&L.fallback)return L.fallback;}
  if(/remember|nyabagam|நினைவ|याद रख|yaad rakho|గుర్తు|ഓർക്ക|ನೆನಪ|মনে রাখ|लक्षात|યાદ રાખ|ਯਾਦ ਰੱਖ|یاد رکھ|recuerda|recuerda|souviens/.test(t)){
    const fact=text.replace(/^.*?(remember( that)?|nyabagam( vai| vechuko| vechukkonga)?|yaad rakho|recuerda|souviens( que)?)[:\s]*/i,"").trim()||text;
    if(state.settings.memory&&memoryCapReached())
      return "Memory limit mudinjiduchu ("+MEMORY_CAPS[state.plan||"free"]+" memories, "+(state.plan||"free")+" plan). Pazhaya memory forget pannunga, illa Plus upgrade pannunga — charge edhuvum illa.";
    if(state.settings.memory){state.memories.unshift({id:uid(),text:fact.slice(0,300)});save();renderMemories();return L.remember+fact}
    return L.memoryOff}
  if(/remind|reminder|நினைவூட்ட|याद दिला|yaad dila|గుర్తుచే|ഓർമ്മിപ്പ|ನೆನಪಿಸ|মনে করিয়ে|आठवण|યાદ અપાવ|ਯਾਦ ਦਿਵਾ|یاد دلاؤ|recuérdame|recuerdame|rappelle|ذكّرني/.test(t)){
    const m=t.match(/(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?/);let time="19:30";
    if(m){let h=+m[1];const min=Math.min(59,+(m[2]||0));
      if(m[3]==="pm"&&h<12)h+=12;if(m[3]==="am"&&h===12)h=0;
      if(h<=23)time=String(h).padStart(2,"0")+":"+String(min).padStart(2,"0")}
    state.reminders.unshift({id:uid(),text:"Follow up: "+text,time});save();renderReminders();
    return L.remind+time+L.remindTail}
  if(/\bplan\b|plan my day|innaiku plan|இன்று|आज|aaj|ఈరోజు|ഇന്ന്|ಇಂದು|আজ|आज|આજે|ਅੱਜ|آج|hoy|aujourd|اليوم/.test(t)){
    const open=state.tasks.filter(x=>!x.done).map(x=>x.text.replace(/^Sample:\s*/,""));
    return L.plan+"\n1. "+(open[0]||L.quick[0])+"\n2. "+L.planSteps[0]+"\n3. "+L.planSteps[1]}
  if(/goal|இலக்க|लक्ष्य|lakshya|లక్ష్య|ലക്ഷ്യ|ಗುರಿ|লক্ষ্য|ध्येय|લક્ષ્ય|ਟੀਚਾ|ہدف|meta|objectif|هدف/.test(t))return L.goal;
  if(/send|message|email|book|buy|external|action|அனுப்ப|भेज|bhejo|పంప|അയക്ക|ಕಳುಹಿಸ|পাঠাও|पाठवा|મોકલ|ਭੇਜ|بھیجو|envía|envia|envoie|أرسل/.test(t))return "__APPROVAL__";
  if(window.RishuBrain){const b=RishuBrain.reply(text,{name:state.userName,
    saveName:n=>{state.userName=n;try{localStorage.setItem("rishu-user-name",n)}catch{}save();personalizeGreeting()}});
    if(b)return b}
  /* Conversational brain: talk like a friend first (Tanglish-first),
     task/reminder/memory menu only when actually asked above. */
  const capName=n=>n.trim().replace(/\s+/g," ").split(" ").map(w=>w?w[0].toUpperCase()+w.slice(1):w).join(" ");
  const savedName=()=>state.userName||(()=>{try{return localStorage.getItem("rishu-user-name")||""}catch{return""}})();
  const nameMatch=text.trim().match(/^(?:hi|hello|hey|vanakkam)?[,.!\s]*(?:i am|i'm|my name is|en peru|en peyar|en per|naan dhaan|naandhaan|naan|naane)\s+([a-z][a-z .'-]{0,30})[.!]*$/i)
    ||text.trim().match(/(?:my name is|en peru|en peyar)\s+([a-z][a-z .'-]{0,30})[.!]*$/i);
  const notName=/^(tired|sad|happy|ok|okay|fine|here|going|coming|busy|free|ready|sorry|hungry|sleepy|stressed|bored|good|well|not|so|very|really|just|a|an|the)\b/i;
  if(nameMatch&&!notName.test(nameMatch[1].trim())){
    const nm=capName(nameMatch[1].replace(/\b(da|daa|bro|pa|please)\b.*$/i,""));
    if(nm){state.userName=nm;try{localStorage.setItem("rishu-user-name",nm)}catch{}save();
      return `Vanakkam ${nm}! Naan Rishu, unga cute alien friend. Unga pera nyabagam vechutten. Eppadi irukeenga ${nm}? Innaiku enna help venum, sollunga — pesalam, plan pannalam, edhuva irundhaalum naan kooda irukken.`}}
  const nm=savedName(),hey=nm?` ${nm}`:"";
  if(/nee yaaru|ne yaaru|who are you|un peru enna|unga peru|your name|nee enna/.test(t))
    return `Naan Rishu — Tech Career Studio-oda cute alien companion. Unga kooda pesa, plan panna, nyabagam vaikka, video/image/search/write help panna dhaan irukken. Neenga sollunga, namma serndhu pannalam.`;
  if(/eppadi iruka|epdi iruka|eppadi irukeenga|how are you|nalla irukiya|nalla irukeengala|soukkiyama/.test(t))
    return `Naan nalla irukken${hey}, neenga ketadhula romba sandhosham! Neenga eppadi irukeenga? Innaiku day eppadi pogudhu, sollunga.`;
  if(/\b(sad|tired|stressed|stress|lonely|bored|depressed|anxious)\b|kavalai|kastam|romba tired|mudiyala|azha varudhu|manasu sari illa|bore adikudhu/.test(t))
    return `Aiyo${hey}, puriyudhu. Konjam rest edunga, thanni kudinga, deep breath. Naan inga dhaan irukken, avasaram illa. Enna aachu nu solla thonuna sollunga, kekuren. Illa konjam pesi mind relax pannalama?`;
  if(/\b(bye|good ?night|see you)\b|poitu varen|poren da|naalaikku paakalaam/.test(t))
    return `Seri${hey}, paathu ponga. Nalla rest edunga, naalaikku pesalam. Naan inga dhaan iruppen.`;
  if(/thank|nandri|நன்றி|धन्यवाद|dhanyavaad|ధన్యవాద|നന്ദി|ಧನ್ಯವಾದ|ধন্যবাদ|આભાર|ਧੰਨਵਾਦ|شکریہ|gracias|merci|شكرا|\b(super|spr|great|awesome|vera level)\b/.test(t))
    return nm?`Romba sandhosham ${nm}! Neenga ipdi sonna enakku full energy vandhuduchu. Vera enna pannalam, sollunga?`:"Romba sandhosham! Neenga ipdi sonna enakku full energy vandhuduchu. Vera enna pannalam, sollunga?";
  if(/\bhello\b|\bhi\b|\bhey\b|vanakkam|வணக்கம்|नमस्ते|namaste|నమస్కారం|നമസ്കാരം|ನಮಸ್ಕಾರ|নমস্কার|नमस्कार|નમસ્તે|ਸਤਿ|السلام|hola|bonjour|مرحبا/.test(t))return nm?`Vanakkam ${nm}! Eppadi irukeenga? Sollunga, innaiku enna pannalam?`:"Vanakkam! Naan Rishu. Eppadi irukeenga? Unga peru sollunga, apram namma nalla pesalam.";
  if(/thank|nandri|நன்றி|धन्यवाद|dhanyavaad|ధన్యవాద|നന്ദി|ಧನ್ಯವಾದ|ধন্যবাদ|धन्यवाद|આભાર|ਧੰਨਵਾਦ|شکریہ|gracias|merci|شكرا/.test(t))return L.thanks;
  const fb=[`Puriyudhu${hey}. Adha pathi innum konjam sollunga, naan kekuren. Illa enna help venum nu sollunga, serndhu paakalaam.`,
    `Hmm, interesting${hey}. Apram enna aachu? Full-aa sollunga, namma pesalam.`,
    `Seri${hey}, ketuten. Neenga idhula enna panna ninaikureenga? Sollunga, naan kooda irundhu help pandren.`];
  if(text.includes("?"))return `Nalla kelvi${hey}. Konjam detail-aa sollunga, enakku puriyura maari — apram correct-aa answer pandren.`;
  return fb[[...t].reduce((a,c)=>a+c.charCodeAt(0),0)%fb.length]}
let lastInputVoice=false;
/* Hard cap, no overage: at the plan limit chat stops (no API call, no
   charge to owner or user) and shows upgrade / wait-for-reset. Free also
   gets abuse limits: max 10 messages/day, short cooldown. Mirrors
   rishu/cost_guard.py + subscriptions.py. Owner rule: API+hosting
   spend <= 10% of trailing revenue (Rs100 revenue -> max Rs10 spend,
   Rs0 before revenue); this web build makes no paid API calls. */
const PLAN_CAPS={free:30,plus:2000,pro:null};
function localDay(d){return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0")}
function usageGate(){
  const now=new Date(),day=localDay(now),month=day.slice(0,7);
  if(state.usage.month!==month){state.usage.month=month;state.usage.messages=0;state.usage.voiceSeconds=0}
  if(state.usage.day!==day){state.usage.day=day;state.usage.dayMessages=0}
  const cap=PLAN_CAPS[state.plan]===undefined?PLAN_CAPS.free:PLAN_CAPS[state.plan];
  if(cap!==null&&cap!==undefined&&state.usage.messages>=cap){
    const reset=new Date(now.getFullYear(),now.getMonth()+1,1).toLocaleDateString("en-IN",{day:"numeric",month:"long"});
    return `Indha month free limit mudinjiduchu (${cap} messages). Overage charge edhuvum illa, bayapada venaam. Plus-ku upgrade pannunga, illa ${reset} reset varai wait pannunga.`}
  if(!["plus","pro"].includes(state.plan)&&state.usage.dayMessages>=10)
    return "Innaiku free limit mudinjiduchu (10 messages/day). Charge edhuvum illa. Naalaikku continue pannalam, illa Plus upgrade pannunga.";
  if(Date.now()-state.usage.lastSend<800)return "Konjam slow-aa anuppunga da, oru second.";
  return null}
function sendMessage(text,viaVoice){text=String(text||"").trim().slice(0,500);if(!text)return false;
  const blocked=usageGate();
  if(blocked){toast(blocked);
    const last=state.messages[state.messages.length-1];
    if(!last||last.text!==blocked){addMessage("user",text);addMessage("rishu",blocked)}
    return false}
  state.usage.messages++;state.usage.dayMessages++;state.usage.lastSend=Date.now();save();lastInputVoice=!!viaVoice;const lang=observeLanguage(text);addMessage("user",text);
  const browse=/search|find|browse|news|price|flight|hotel|shop|buy|book|தேட|खोज|buscar|chercher/i.test(text);
  const inspect=/file|document|resume|email|inbox|calendar|கோப்பு|फ़ाइल|archivo|fichier/i.test(text);
  const video=/video|reel|short|film|clip|shoot/i.test(text);
  const image=/image|photo|picture|poster|paint|draw|design|logo|thumbnail/i.test(text);
  const writing=/write|draft|letter|essay|script|caption|email/i.test(text);
  if(window.RishuPresence)liveTask=RishuPresence.task(
    video?"Creating your video":image?"Creating your image":writing?"Writing for you":
    browse?"Searching for you":inspect?"Writing / file help":"Working on your request",
    ["Understanding your request","Preparing the answer","Finishing up"]);
  setPresence("thinking");$("#typing").hidden=false;
  if(liveTask)liveTask.step("thinking","Thinking…");
  setTimeout(()=>{if(liveTask)liveTask.step(browse?"browsing":inspect?"inspecting":"working",
    "Working on it…")},380);
  const finishChat=(reply)=>{$("#typing").hidden=true;setPresence("speaking");
    const L=langStrings();
    if(reply==="__APPROVAL__"&&!state.settings.approval){addMessage("rishu",L.approved);if(liveTask)liveTask.done("Done ✓")}
    else if(reply==="__APPROVAL__"){addMessage("rishu",L.approval,{approval:true});
      if(liveTask)liveTask.approval("Needs approval")}
    else{let shown=window.RishuPersonality?RishuPersonality.apply(reply):reply;shown=shortReply(shown);addMessage("rishu",shown);if(lastInputVoice)speakReply(shown,lang);
      if(liveTask)liveTask.done("Done ✓")}
    const talkMs=Math.min(4200,900+String(reply).length*14);
    setTimeout(()=>{if(reply==="__APPROVAL__")return;
      const mood=/sad|tired|kashtam|mudiyala|fail|stress/i.test(text)?"error":/thank|nandri|super|happy|great|mudinjiduchu/i.test(text)?"celebrating":null;
      if(mood){setPresence(mood);setTimeout(()=>setPresence("idle"),2400)}
      else setPresence("idle")},talkMs)};
  let backend=(localStorage.getItem("rishu-backend-url")||"").replace(/\/$/,"");
  if(backend&&!/^https:\/\//i.test(backend)&&!/^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(backend))backend="";
  if(backend&&window.fetch){
    const ctrl=new AbortController();const killer=setTimeout(()=>ctrl.abort(),20000);
    fetch(backend+"/chat",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({message:text,session_id:"web"}),signal:ctrl.signal})
      .then(r=>{if(!r.ok)throw new Error(r.status);return r.json()})
      .then(d=>{clearTimeout(killer);finishChat(String(d.text||d.reply||d.message||replyFor(text,lang)))})
      .catch(()=>{clearTimeout(killer);finishChat(replyFor(text,lang))});
  }else setTimeout(()=>finishChat(replyFor(text,lang)),750);
  return true}
$("#composer")?.addEventListener("submit",e=>{e.preventDefault();const i=$("#chatInput");if(sendMessage(i.value))i.value=""});
$("#messages")?.addEventListener("click",e=>{
  const a=e.target.closest("[data-approve]"),d=e.target.closest("[data-decline]");if(!a&&!d)return;
  const id=(a||d).dataset.approve||(a||d).dataset.decline;
  state.messages=state.messages.filter(m=>m.id!==id);save();renderMessages();
  addMessage("rishu",a?langStrings().approved:langStrings().cancelled);
  if(a){setPresence("working","Working on it…");
    setTimeout(()=>{if(liveTask)liveTask.done("Done ✓");else setPresence("done")},900)}
  else if(liveTask)liveTask.waiting("Waiting for you");toast(a?"Demo action approved — nothing sent":"Demo action cancelled")});

/* Lists */
function empty(text){return `<li><span class="muted">${text}</span></li>`}
function renderTasks(){const list=$("#taskList");
  list.innerHTML=state.tasks.length?state.tasks.map(t=>`<li class="${t.done?"done":""}"><input class="check" type="checkbox" data-task="${esc(t.id)}" ${t.done?"checked":""} aria-label="Complete ${esc(t.text)}"><span>${esc(t.text)}</span>${t.sample?'<span class="tag">Sample</span>':""}<button class="icon-btn" data-del-task="${esc(t.id)}" aria-label="Delete task">✕</button></li>`).join(""):empty("No tasks yet. Add your first one above.");
  const done=state.tasks.filter(t=>t.done).length,total=state.tasks.length;
  $("#taskCount").textContent=total?`${done}/${total} done`:"No tasks";
  const pct=total?Math.round(done/total*100):0;$("#dayProgress").style.width=pct+"%";
  $("#dayProgressText").textContent=total?`${pct}% of today's tasks complete.`:"Add a task to start the day.";
  const next=state.tasks.find(t=>!t.done);$("#focusText").textContent=next?"Next up: "+next.text.replace(/^Sample:\s*/,""):"All clear. Enjoy the calm, or add one meaningful next step."}
function renderMemories(){const q=($("#memorySearch").value||"").toLowerCase();
  const items=state.memories.filter(m=>m.text.toLowerCase().includes(q));
  $("#memoryList").innerHTML=items.length?items.map(m=>`<li><span>${esc(m.text)}</span>${m.sample?'<span class="tag">Sample</span>':""}<button class="icon-btn" data-forget="${esc(m.id)}">Forget</button></li>`).join(""):empty(q?"No memories match that search.":"Nothing remembered yet.")}
function renderGoals(){const tl=$("#trackingList");
  if(tl)tl.innerHTML=state.goals.length?state.goals.map(g=>`<li><span><strong>${esc(g.title.replace(/^Sample:\s*/,""))}</strong>
    <span class="progress slim"><span style="width:${Math.max(0,Math.min(100,Number(g.progress)||0))}%"></span></span></span>
    <span class="tag">${g.progress}%</span></li>`).join("")
    :`<li><span class="muted">No goals tracked yet — create one below.</span></li>`;$("#goalGrid").innerHTML=state.goals.length?state.goals.map(g=>`<article class="card glass"><p class="eyebrow">Goal ${g.sample?"· sample":""}</p><h3>${esc(g.title.replace(/^Sample:\s*/,""))}</h3><div class="progress"><span style="width:${Math.max(0,Math.min(100,Number(g.progress)||0))}%"></span></div><p class="muted">${g.progress}% there${g.progress>=100?" — mudinjiduchu, well done!":" — keep going, one step at a time."}</p><div class="goal-actions"><button class="btn ghost small" data-goal="${esc(g.id)}" data-delta="10">+10%</button><button class="btn ghost small" data-goal="${esc(g.id)}" data-delta="-10">−10%</button><button class="icon-btn" data-del-goal="${esc(g.id)}" aria-label="Delete goal">✕</button></div></article>`).join(""):`<article class="card glass"><h3>No goals yet</h3><p class="muted">Add one below.</p></article>`}
function renderReminders(){$("#reminderList").innerHTML=state.reminders.length?[...state.reminders].sort((a,b)=>a.time.localeCompare(b.time)).map(r=>`<li><span class="tag">${esc(r.time)}</span><span>${esc(r.text)}</span>${r.sample?'<span class="tag">Sample</span>':""}<button class="icon-btn" data-del-reminder="${esc(r.id)}" aria-label="Delete reminder">✕</button></li>`).join(""):empty("No reminders yet.")}
const renderAll=()=>{renderMessages();renderTasks();renderMemories();renderGoals();renderReminders()};

$$("[data-add]").forEach(form=>form.addEventListener("submit",e=>{e.preventDefault();const input=form.querySelector("input"),value=input.value.trim();if(!value)return;
  const kind=form.dataset.add;
  if(kind==="tasks")state.tasks.unshift({id:uid(),text:value,done:false});
  if(kind==="memories"){if(!state.settings.memory){toast("Memory saving is off in Settings");return}
    if(memoryCapReached()){toast("Memory limit mudinjiduchu — forget pazhasu, illa Plus upgrade");return}
    state.memories.unshift({id:uid(),text:value.slice(0,300)})}
  if(kind==="goals")state.goals.unshift({id:uid(),title:value,progress:0});
  input.value="";save();renderAll();toast("Saved on this device")}));
$("#reminderForm")?.addEventListener("submit",e=>{e.preventDefault();const text=$("#reminderInput").value.trim();if(!text)return;
  state.reminders.unshift({id:uid(),text,time:$("#reminderTime").value||"19:30"});$("#reminderInput").value="";save();renderReminders();toast("Reminder saved")});
$("#memorySearch")?.addEventListener("input",renderMemories);
document.addEventListener("change",e=>{const c=e.target.closest("[data-task]");if(c){const t=state.tasks.find(x=>x.id===c.dataset.task);if(t)t.done=c.checked;save();renderTasks()}});
document.addEventListener("click",e=>{
  const del=(sel,key,label)=>{const b=e.target.closest(sel);if(!b)return b;const id=b.dataset[Object.keys(b.dataset)[0]];const idx=state[key].findIndex(x=>x.id===id);if(idx<0)return b;const item=state[key][idx];const name=item.text||item.title||label;const doDel=()=>{state[key].splice(idx,1);save();renderAll();if(window.tcsUndo)tcsUndo("Deleted "+label,()=>{state[key].splice(Math.min(idx,state[key].length),0,item);save();renderAll()});else toast("Removed")};if(window.tcsConfirmDelete)tcsConfirmDelete(label+" \u201c"+name+"\u201d",doDel);else if(confirm("Delete "+label+"?"))doDel();return b};
  if(del("[data-del-task]","tasks","task")||del("[data-forget]","memories","memory")||del("[data-del-goal]","goals","goal")||del("[data-del-reminder]","reminders","reminder"))return;
  const g=e.target.closest("[data-goal]");if(g){const goal=state.goals.find(x=>x.id===g.dataset.goal);if(goal)goal.progress=Math.min(100,Math.max(0,goal.progress+ +g.dataset.delta));save();renderGoals()}});

/* Voice synthesis follows the detected language */
function speakReply(text,lang){try{
  if(!state.settings.voice||!("speechSynthesis" in window))return;
  const L=window.RishuLang?RishuLang.strings(lang||currentLang()):langStrings();
  const u=new SpeechSynthesisUtterance(String(text).replace(/\n/g," "));
  u.lang=L.bcp47||"en-IN";
  try{const sp=JSON.parse(localStorage.getItem("rishu-parity-v1")||"{}").personality?.speed;if(sp)u.rate=Math.max(.5,Math.min(2,Number(sp)||1))}catch{}
  const v=speechSynthesis.getVoices().find(v=>v.lang&&v.lang.toLowerCase().startsWith(u.lang.slice(0,2)));
  if(v)u.voice=v;speechSynthesis.cancel();speechSynthesis.speak(u)}catch{}}
/* Voice */
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recognition=null,listening=false,voiceStartedAt=0,voiceSent=false;
const VOICE_CAPS={free:600,plus:36000,pro:null};
function voiceCapReached(){usageGate();const cap=VOICE_CAPS[state.plan]===undefined?VOICE_CAPS.free:VOICE_CAPS[state.plan];
  return cap!==null&&cap!==undefined&&(state.usage.voiceSeconds||0)>=cap}
function setListening(on){listening=on;$("#micBtn").setAttribute("aria-pressed",String(on));$("#micBtn").setAttribute("aria-label",on?"Stop listening":"Start voice input");$("#wave").classList.toggle("live",on);setPresence(on?"listening":"idle")}
$("#micBtn")?.addEventListener("click",()=>{
  if(!state.settings.voice){$("#voiceStatus").textContent=langStrings().voiceOff;return}
  if(!listening&&voiceCapReached()){$("#voiceStatus").textContent="Indha month voice limit mudinjiduchu (Free: 10 minutes). Charge illa — type pannalam, illa Plus upgrade pannunga.";return}
  if(!SR){$("#voiceStatus").textContent=langStrings().voiceNA;$("#voiceInput").focus();return}
  if(listening){recognition&&recognition.stop();return}
  recognition=new SR();recognition.lang=langStrings().bcp47||"en-IN";recognition.interimResults=true;
  voiceSent=false;
  recognition.onresult=ev=>{const text=[...ev.results].map(r=>r[0].transcript).join(" ");$("#transcript").textContent="“"+text+"”";
    if(!voiceSent&&ev.results[ev.results.length-1].isFinal){voiceSent=true;setListening(false);showView("chat");sendMessage(text,true)}};
  recognition.onerror=()=>{setListening(false);$("#voiceStatus").textContent="I couldn't hear that clearly. Try again, or type below."};
  recognition.onend=()=>{if(voiceStartedAt){state.usage.voiceSeconds=(state.usage.voiceSeconds||0)+Math.round((Date.now()-voiceStartedAt)/1000);voiceStartedAt=0;save()}
    setListening(false)};
  try{recognition.start();voiceStartedAt=Date.now();setListening(true);$("#voiceStatus").textContent=langStrings().listening}catch{$("#voiceStatus").textContent="Microphone couldn't start. Type below instead."}});
$("#voiceForm")?.addEventListener("submit",e=>{e.preventDefault();const v=$("#voiceInput").value.trim();if(!v)return;showView("chat");if(sendMessage(v,true))$("#voiceInput").value=""});

/* Settings */
function applySettings(){const tone=$("#toneSelect");if(!tone){applyLanguage();return}
  tone.value=[...tone.options].some(o=>o.value===state.settings.tone)?state.settings.tone:tone.options[0].value;$("#approvalToggle").checked=state.settings.approval;
  $("#memoryToggle").checked=state.settings.memory;$("#voiceToggle").checked=state.settings.voice;applyLanguage()}
fillLanguageSelect($("#languageSelect"),true);
fillLanguageSelect($("#obLanguageSelect"),false);
$("#languageSelect")?.addEventListener("change",e=>{
  if(e.target.value==="auto"){state.settings.languageMode="auto"}
  else{state.settings.languageMode="fixed";state.settings.language=e.target.value;
    state.settings.detectedLanguage=e.target.value}
  save();applyLanguage();
  toast(e.target.value==="auto"?"🌐 Auto language on — Rishu follows you":"Language: "+langStrings().native)});
$("#obLanguageSelect")?.addEventListener("change",e=>{
  state.settings.language=e.target.value;state.settings.detectedLanguage=e.target.value;
  state.settings.languageMode="auto";save();applyLanguage()});
$("#toneSelect")?.addEventListener("change",e=>{state.settings.tone=e.target.value;save();toast("Tone saved")});
[["#approvalToggle","approval"],["#memoryToggle","memory"],["#voiceToggle","voice"]].forEach(([sel,key])=>
  $(sel)?.addEventListener("change",e=>{state.settings[key]=e.target.checked;save();toast("Privacy setting saved")}));
$("#exportBtn")?.addEventListener("click",()=>{let parity=null,account=null,payments=null,entitlement=null;
  try{parity=JSON.parse(localStorage.getItem("rishu-parity-v1"))}catch{}
  try{const u=JSON.parse(localStorage.getItem("rishu-session"));if(u&&u.email)account={name:u.name,email:u.email,phone:u.phone}}catch{}
  try{payments=JSON.parse(localStorage.getItem("rishu-payments"))}catch{}
  try{entitlement=JSON.parse(localStorage.getItem("rishu-entitlement"))}catch{}
  const blob=new Blob([JSON.stringify({app:state,parity,account,payments,entitlement},null,2)],{type:"application/json"});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="rishu-data.json";a.click();URL.revokeObjectURL(a.href);toast("Exported — this file contains your memories and notes, keep it private")});
$("#resetBtn")?.addEventListener("click",async()=>{if(!confirm("Delete ALL Rishu data on this device? This cannot be undone."))return;
  try{Object.keys(localStorage).filter(k=>k.startsWith("rishu-")).forEach(k=>localStorage.removeItem(k))}catch{}
  try{if(window.caches){const ks=await caches.keys();await Promise.all(ks.filter(k=>k.startsWith("rishu-")).map(k=>caches.delete(k)))}}catch{}
  alert("All Rishu data on this device has been deleted.");location.reload()});

/* PWA */
let installPrompt=null;
window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();installPrompt=e;$("#installBtn") && ($("#installBtn").hidden=false)});
$("#installBtn")?.addEventListener("click",async()=>{if(!installPrompt)return;installPrompt.prompt();await installPrompt.userChoice;installPrompt=null;$("#installBtn").hidden=true});
if("serviceWorker" in navigator&&!(window.Capacitor&&window.Capacitor.isNativePlatform&&window.Capacitor.isNativePlatform()))window.addEventListener("load",()=>navigator.serviceWorker.register("service-worker.js").catch(()=>{}));


/* Plans / paywall — real Play Billing on Android, UPI + FamApp email
   verification on web. Mirrors rishu/subscriptions.py + rishu/billing.py.
   There is no demo upgrade:
   state.plan only changes from a verified Play entitlement. */
const PLANS=[
 {id:"free",name:"Free",tagline:"Meet Rishu",monthly:0,yearly:0,feats:["30 messages / month (hard cap)","No overage charge, ever","50 memories","10 voice minutes / month","1 proactive task","Connector previews only","Standard speed"]},
 {id:"plus",name:"Plus",tagline:"Your daily companion",monthly:299,yearly:2499,popular:true,feats:["2,000 messages / month","5,000 memories","600 voice minutes / month","25 proactive tasks","10 integrations","Advanced models · Priority"]},
 {id:"pro",name:"Pro",tagline:"Full power, no ceilings",monthly:699,yearly:5999,feats:["Unlimited messages*","Unlimited memory","Unlimited voice*","Unlimited proactive tasks","All integrations","Advanced models · Highest priority · Early access"]}];
let billingPeriod="monthly";
let billingState=window.RishuBilling&&RishuBilling.isNative()?"loading":"preview";
/* Demo plans from older builds were never paid: reset to Free unless a
   real Play entitlement exists. */
if(!state.entitlementMigrated){state.entitlementMigrated=true;
  if(!localStorage.getItem("rishu-entitlement"))state.plan="free";save()}
state.plan=window.RishuBilling?RishuBilling.effectivePlan():"free";
const inr=n=>"₹"+n.toLocaleString("en-IN");
function syncPlanFromEntitlement(){
  state.plan=window.RishuBilling?RishuBilling.effectivePlan():"free";
  save();renderPlans();
  if(window.Rishu3D)Rishu3D.setPlan(state.plan);
  if(typeof syncOutfitButtons==="function")syncOutfitButtons()}
window.addEventListener("rishu-entitlement",syncPlanFromEntitlement);
function renderPlans(){
  const cur=PLANS.find(p=>p.id===state.plan)||PLANS[0];state.plan=cur.id;
  const ent=window.RishuBilling?RishuBilling.entitlement():null;
  $("#currentPlan").textContent=cur.name+
    (ent&&ent.source==="play_client_verification_pending"?" (verification pending)":"");
  const side=$("#sidePlan");if(side)side.textContent=cur.name;
  const sp=$("#settingsPlan");if(sp)sp.textContent=cur.name;
  const note=$("#billingNote");
  if(note)note.textContent=billingState==="preview"
    ?"Web-la UPI pay pannalam — exact unique amount, FamApp email auto-verification, access code email varum. Android app-la Google Play Billing (Play exact local price kaattum). Prices shown are India prices."
    :billingState==="ready"
    ?"Subscribe through Google Play Billing. Play shows your exact local price, trial and renewal terms before you pay. Cancel anytime in Google Play."
    :"Connecting to Google Play Billing…";
  usageGate();const used=state.usage.messages;
  const cap=cur.id==="free"?30:cur.id==="plus"?2000:null;
  const ut=$("#usageText");if(ut)ut.textContent=cap?`${used} of ${cap.toLocaleString("en-IN")} messages used this month · hard cap, no overage charge`:"Unlimited messages (fair use)";
  const ub=$("#usageBar");if(ub)ub.style.width=(cap?Math.min(100,Math.round(used/cap*100)):4)+"%";
  $("#plansGrid").innerHTML=PLANS.map(p=>{
    const price=billingPeriod==="monthly"?p.monthly:p.yearly;
    const playPrice=window.RishuBilling?RishuBilling.priceFor(p.id,billingPeriod):null;
    const per=p.monthly===0?"forever":billingPeriod==="monthly"?"/ month":"/ year · "+inr(Math.round(p.yearly/12))+"/mo";
    const current=state.plan===p.id;
    const label=current?"Current plan"
      :p.id==="free"?"Free plan"
      :billingState==="preview"?"UPI-la pay pannunga →"
      :billingState==="ready"?"Subscribe with Google Play"
      :"Play Billing loading…";
    return `<article class="card glass plan-card${p.popular?" popular":""}${current?" current":""}">
      ${p.popular?'<span class="plan-badge">Most popular</span>':""}
      <p class="eyebrow">${p.name}</p><h3>${p.tagline}</h3>
      <p class="plan-price">${playPrice?esc(playPrice):inr(price)} <small>${per}</small></p>
      ${billingPeriod==="yearly"&&p.monthly?`<p class="muted small">Save ${Math.round((p.monthly*12-p.yearly)/(p.monthly*12)*100)}% vs monthly</p>`:""}
      <ul class="plan-feats">${p.feats.map(f=>`<li>${f}</li>`).join("")}</ul>
      <button class="btn ${p.popular?"primary":"ghost"}" data-upgrade="${esc(p.id)}" ${current||p.id==="free"?"disabled":""}>${label}</button>
    </article>`}).join("")}
document.addEventListener("click",async e=>{
  const t=e.target.closest("[data-period]");
  if(t){billingPeriod=t.dataset.period;$$("[data-period]").forEach(b=>b.setAttribute("aria-pressed",String(b===t)));renderPlans();return}
  const u=e.target.closest("[data-upgrade]");
  if(u&&u.dataset.upgrade!=="free"){
    const p=PLANS.find(x=>x.id===u.dataset.upgrade);
    if(billingState==="preview"){
      const sel=$("#autopayPlan");if(sel)sel.value=p.id;
      const card=$("#autopayCard");
      if(card){card.scrollIntoView({behavior:"smooth",block:"start"});
        setTimeout(()=>$("#autopayEmail")?.focus(),450)}
      toast(billingPeriod==="yearly"
        ?"Web UPI monthly dhaan (₹"+p.monthly+".xx) — yearly Play Billing-la"
        :"Exact amount QR keezha irukku — pay panni UTR submit pannunga");
      return}
    u.disabled=true;u.textContent="Google Play open aagudhu…";
    try{
      const result=await RishuBilling.purchase(p.id,billingPeriod);
      if(result.state==="verified"||result.state==="purchased_unverified"){
        syncPlanFromEntitlement();celebrate();
        toast(`Welcome to Rishu ${p.name} 👑`);
        addMessage("rishu",`Super! Rishu ${p.name} active 👑 Adhigam messages, memory, voice, proactive tasks ellame unlock.`);
      }else toast(result.message||"Purchase mudiyala");
    }catch(err){toast("Play Billing error: "+String(err&&err.message||err))}
    renderPlans();return}
  if(e.target.id==="restoreBtn"){
    if(billingState==="preview"){
      const code=$("#autopayCode");
      $("#autopayCard")?.scrollIntoView({behavior:"smooth",block:"start"});
      setTimeout(()=>code?.focus(),450);
      toast("Web-la emailed access code paste panna restore aagum");
      return}
    e.target.disabled=true;
    try{
      const result=await RishuBilling.restore();
      syncPlanFromEntitlement();
      toast(result.state==="verified"||result.state==="purchased_unverified"
        ?"Purchase restored: "+state.plan
        :(result.message||"Restore mudiyala"));
    }catch(err){toast("Restore error: "+String(err&&err.message||err))}
    e.target.disabled=false}});
renderPlans();
if(window.RishuBilling&&RishuBilling.isNative()){
  RishuBilling.getProducts()
    .then(()=>{billingState="ready";renderPlans()})
    .catch(()=>{billingState="preview";renderPlans()});
  RishuBilling.refreshEntitlement().then(syncPlanFromEntitlement).catch(()=>{})}


/* Premium UX: skeleton, onboarding, character reactions, honest rating */
setTimeout(()=>{const sk=$("#skeleton");if(sk){sk.classList.add("done");setTimeout(()=>sk.remove(),500)}},650);
function celebrate(){if(window.Rishu3D)Rishu3D.celebrate();
  if(navigator.vibrate)navigator.vibrate(12)}
const OB=[
 ["Vanakkam, naan Rishu 👋","Your personal AI companion — I remember what matters, plan your day, and follow through. Everything in this demo stays on your device."],
 ["Memory + proactive help 🧠","Tell me what to remember, set reminders, track goals. External actions always wait for your approval — neenga dhaan boss."],
 ["Free, Plus, Pro 👑","Start free. Upgrade anytime for more messages, memory, voice and proactive tasks. Cancel anytime — your data is never deleted."]];
let obIndex=0;
function showOb(){const o=$("#onboarding");o.hidden=false;moveStage($("#obStageSlot"));
  if(window.Rishu3D)Rishu3D.wave();
  $("#obStep").textContent=`Step ${obIndex+1} of 3`;$("#obTitle").textContent=OB[obIndex][0];$("#obText").textContent=OB[obIndex][1];
  $$("#obDots span").forEach((d,i)=>d.classList.toggle("on",i===obIndex));
  $("#obNext").textContent=obIndex===2?"Start pannalam 🔥":"Next";$("#obNext").focus()}
function endOb(){state.onboarded=true;save();$("#onboarding").hidden=true;moveStage(null);celebrate();toast("Welcome! Sollunga, enna help venum?")}
$("#obNext")?.addEventListener("click",()=>{if(obIndex<2){obIndex++;showOb()}else endOb()});
$("#obSkip")?.addEventListener("click",endOb);
if(!state.onboarded&&!VIEWS.some(v=>v[0]===location.hash.slice(1)))setTimeout(showOb,800);
/* Honest rating prompt: only after real positive use, never fake stars */
state.positiveActions=state.positiveActions||0;
function notePositive(){state.positiveActions++;save();
  if(state.positiveActions===5&&!state.ratingAsked){state.ratingAsked=true;save();
    setTimeout(()=>{$("#ratingPrompt").hidden=false;$("#rateNow").focus()},600)}}
$("#rateLater")?.addEventListener("click",()=>{$("#ratingPrompt").hidden=true;toast("Seri, later paakalaam")});
$("#rateNow")?.addEventListener("click",()=>{$("#ratingPrompt").hidden=true;
  toast("Thanks daa! Play Store launch-la rating link varum ★");celebrate()});
document.addEventListener("change",e=>{const c=e.target.closest("[data-task]");
  if(c&&c.checked){celebrate();notePositive();toast("Mudinjiduchu! Super 🔥")}});

/* 3D outfit / accessories */
const PLAN_RANK={free:0,plus:1,pro:2}, OUTFIT_RANK={navy:0,maroon:0,charcoal:0,teal:1,royal:2};
function syncOutfitButtons(){$$("[data-outfit]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.outfit===(state.outfit||"navy"))))}
document.addEventListener("click",e=>{
  const o=e.target.closest("[data-outfit]");
  if(o){const need=OUTFIT_RANK[o.dataset.outfit];
    if(need>PLAN_RANK[state.plan]){toast(need===2?"Royal outfit is Pro 👑 Upgrade in Plans":"Teal outfit is Plus ✨ Upgrade in Plans");
      if(window.Rishu3D)Rishu3D.setState("sad",1400);return}
    state.outfit=o.dataset.outfit;save();syncOutfitButtons();
    if(window.Rishu3D){Rishu3D.setOutfit(o.dataset.outfit);Rishu3D.wave()}
    toast("New look! Eppadi irukku? 😎");return}
  if(e.target.id==="waveBtn"){setPresence("waving","Vanakkam!");toast("Rishu waves back 👋");setTimeout(()=>setPresence("idle"),2000)}});
if(window.Rishu3D)Rishu3D.setOutfit(state.outfit||"navy");
syncOutfitButtons();
document.addEventListener("rishu:3d-ready",()=>{
  if(window.Rishu3D){Rishu3D.setOutfit(state.outfit||"navy");syncOutfitButtons()}});

applySettings();renderAll();personalizeGreeting();save();
/* Bridge for workflows.js: mutate live state instead of writing
   localStorage behind the app's back (which the next save overwrote). */
window.RishuState={
  addTask(text){state.tasks.unshift({id:uid(),text:String(text).slice(0,200),done:false});save();renderTasks()},
  addReminder(text,time){state.reminders.unshift({id:uid(),text:String(text).slice(0,200),time:time||"09:00"});save();renderReminders()},
  plan:()=>state.plan||"free",
  showView,sendMessage};
/* Deep link: #plans, #feed, ... (skip-link #main is not a view) */
{const id=location.hash.slice(1);if(VIEWS.some(v=>v[0]===id)&&id!=="chat")showView(id)}

/* Settings hub rows */
(function(){const rows=[["Connectors","connect","plug"],["Wallet","do","wallet"],
 ["Secure credentials","connect","lock"],["Permissions","settings","check"],
 ["Messaging channels","connect","chat"],["Devices","settings","phone"],
 ["Notifications","do","bell"],["Appearance","settings","moon"],["Browser","do","globe"],
 ["Voice and avatar","voice","mic"],["App lock","settings","lock"],
 ["Default assistant","settings","sparkles"],["Home screen","settings","home"],
 ["Refer a friend","plans","gift"],["Data controls","settings","folder"],
 ["Report a problem","settings","bell"],["Help","settings","bulb"],
 ["Updates","settings","sparkles"],["Legal","settings","doc"]];
 const el=$("#settingsList");if(!el)return;
 el.innerHTML=rows.map(([label,view,icon])=>`<button type="button" class="settings-row" data-view="${view}" ${view==="settings"?`data-settings-note="${label}"`:""}>
   <span class="nav-ico" aria-hidden="true">${RishuIcon(icon)}</span><span>${label}</span>
   <span class="chev" aria-hidden="true">›</span></button>`).join("")+
  "";
 renderPlans();
})();

document.addEventListener("click",e=>{const n=e.target.closest("[data-settings-note]");
  if(n)toast(n.dataset.settingsNote+" — managed on this device in the demo; full controls arrive with the connected app")});
document.addEventListener("rishu:library-add",e=>{});

function shortReply(s){s=String(s||"").trim();if(s.length<=170)return s;
 const parts=s.match(/[^.!?]+[.!?]+/g)||[s];let out="";
 for(const p of parts){if((out+p).length>170)break;out+=p}
 return (out.trim()||s.slice(0,167).trim()+"…")}
/* Attach: image / camera / file / video */
(function(){const btn=$("#attachBtn"),input=$("#attachInput");if(!btn||!input)return;
 const menu=document.createElement("div");menu.className="attach-menu";menu.hidden=true;
 menu.innerHTML=[["image","🖼️ Image"],["camera","📷 Camera"],["file","📁 File"],["video","🎥 Video"]]
  .map(x=>`<button type="button" data-att="${x[0]}">${x[1]}</button>`).join("");
 document.body.appendChild(menu);
 btn.addEventListener("click",e=>{e.stopPropagation();const r=btn.getBoundingClientRect();
  menu.style.left=Math.max(8,r.left-10)+"px";menu.style.bottom=(innerHeight-r.top+8)+"px";menu.hidden=!menu.hidden});
 document.addEventListener("click",e=>{if(!menu.contains(e.target))menu.hidden=true});
 menu.addEventListener("click",e=>{const b=e.target.closest("[data-att]");if(!b)return;menu.hidden=true;
  const k=b.dataset.att;input.removeAttribute("capture");
  input.accept=k==="image"||k==="camera"?"image/*":k==="video"?"video/*":"*/*";
  if(k==="camera")input.setAttribute("capture","environment");
  input.dataset.kind=k==="camera"?"image":k;input.click()});
 input.addEventListener("change",()=>{const f=input.files&&input.files[0];input.value="";if(!f)return;
  const kind=f.type.startsWith("image/")?"image":f.type.startsWith("video/")?"video":"file";
  const sizeText=f.size>1048576?(f.size/1048576).toFixed(1)+" MB":Math.max(1,Math.round(f.size/1024))+" KB";
  const done=preview=>{addMessage("user","",{att:{name:f.name,type:f.type||kind,sizeText,kind,preview:preview||""}});
   setTimeout(()=>addMessage("rishu",shortReply(
    kind==="image"?`Photo paathuten da — ${f.name} (${sizeText}). Preview mela iruku. Enna pannanum, sollu?`:
    kind==="video"?`Video vandhuduchu da — ${f.name} (${sizeText}). Play panni paakalam. Enna pannanum?`:
    `File vandhuduchu da — ${f.name} (${sizeText}). Enna pannanum, sollu?`)),450)};
  if((kind==="image"&&f.size<1500000)||(kind==="video"&&f.size<8000000)){
   const r=new FileReader();r.onload=()=>done(r.result);r.onerror=()=>done("");r.readAsDataURL(f)}
  else done(kind==="video"?URL.createObjectURL(f):"")});
})();
