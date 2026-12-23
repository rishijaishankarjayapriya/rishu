"use strict";
/* Rishu online access: free, no key.
   - URL kudutha: direct fetch, CORS block-na free proxy vazhiya, short summary.
   - Simple kelvi: DuckDuckGo Instant Answer API (free, no key).
   Honest limits: sila site login/CORS nala open aagaadhu; proxy use panna
   andha URL proxy-ku theriyum; DDG ella kelvikum answer tharaadhu. */
(function(){
const KNOWN=/\b(ai|internet|computer|python|whatsapp|youtube|instagram|google|website|smartphone|chatgpt|machine learning|resume|gravity|electricity|coding|programming)\b|capital of|prime minister|president of|who are you|your name|un peru|time|date|kizhamai/i;
function timeoutFetch(url,ms){
  const c=new AbortController();const k=setTimeout(()=>c.abort(),ms||8000);
  return fetch(url,{signal:c.signal}).finally(()=>clearTimeout(k));}
function cleanText(s){return String(s||"").replace(/\s+/g," ").trim()}
function summarizeHtml(html,url){
  let title="",desc="",body="";
  try{
    const doc=new DOMParser().parseFromString(html,"text/html");
    title=cleanText(doc.querySelector("title")?.textContent);
    desc=cleanText(doc.querySelector('meta[name="description"]')?.getAttribute("content"));
    doc.querySelectorAll("script,style,nav,footer,header,aside,form").forEach(e=>e.remove());
    body=[...doc.querySelectorAll("p")].map(p=>cleanText(p.textContent))
      .filter(t=>t.length>60).slice(0,3).join(" ");
    if(!body)body=cleanText(doc.body?.textContent).slice(0,600);
  }catch(e){body=cleanText(String(html).replace(/<[^>]+>/g," ")).slice(0,600)}
  const main=(desc&&desc.length>40?desc:body).slice(0,260);
  if(!main)return null;
  return "🌐 "+(title?title.slice(0,70)+" — ":"")+main+(main.length>=260?"…":"")+" ("+url+")";
}
async function fetchUrl(url){
  const tries=[url,
    "https://api.allorigins.win/raw?url="+encodeURIComponent(url),
    "https://corsproxy.io/?url="+encodeURIComponent(url)];
  for(const u of tries){
    try{
      const r=await timeoutFetch(u,9000);
      if(!r.ok)continue;
      const text=await r.text();
      if(text&&text.length>80){const s=summarizeHtml(text,url);if(s)return s}
    }catch(e){/* next try */}
  }
  return "🌐 Andha website enakku open panna mudiyala da — login illa CORS block irukalam. Neenga open panni paarunga: "+url;
}
function ddgParse(j,query){
  if(!j)return null;
  const ans=cleanText(j.Answer)||cleanText(j.AbstractText)||cleanText(j.Definition);
  if(ans)return "🌐 "+ans.slice(0,280)+(j.AbstractURL?" ("+j.AbstractURL+")":"");
  const topics=(j.RelatedTopics||[]).flatMap(t=>t.Topics||[t]);
  const first=topics.find(t=>t&&t.Text);
  if(first)return "🌐 "+cleanText(first.Text).slice(0,280)+(first.FirstURL?" ("+first.FirstURL+")":"");
  return null;
}
async function ddgSearch(query,explicit){
  const api="https://api.duckduckgo.com/?q="+encodeURIComponent(query)+
    "&format=json&no_html=1&skip_disambiguation=1";
  try{
    const r=await timeoutFetch(api,8000);
    if(r.ok){const out=ddgParse(await r.json(),query);if(out)return out}
  }catch(e){/* offline / blocked */}
  if(explicit)return "🌐 Online-la direct answer kidaikala da. Inga paathu paarunga: https://duckduckgo.com/?q="+encodeURIComponent(query);
  return null;
}
/* Returns Promise<string|null>, or null if online not needed. */
function onlineReply(text){
  const t=String(text||"").trim();
  const urlM=t.match(/https?:\/\/[^\s)]+|www\.[^\s)]+/i);
  if(urlM){
    let url=urlM[0].replace(/[.,!?]+$/,"");
    if(/^www\./i.test(url))url="https://"+url;
    return fetchUrl(url);
  }
  const explicit=/\b(search|google pannu|online la paaru|thedu|find out|news)\b/i.test(t);
  if(explicit){
    const q=t.replace(/\b(search|pannu|google|online la paaru|thedu|find out|please|da|daa)\b/gi," ").replace(/\s+/g," ").trim()||t;
    return ddgSearch(q,true);
  }
  if((/^what is\b|^who is\b|\bna enna\b/i.test(t))&&!KNOWN.test(t))
    return ddgSearch(t,false);
  return null;
}
window.RishuOnline={reply:onlineReply,summarizeHtml,ddgParse};
})();
