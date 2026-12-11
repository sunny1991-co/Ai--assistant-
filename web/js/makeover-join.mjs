import {compareFrames,normalizationArgs,concatArgs,validOutputDuration,makeoverTopics,makeoverPrompts} from "./makeover-join-core.mjs";
const $=id=>document.getElementById(id), MAX_BYTES=100*1024*1024, SAMPLE_W=96,SAMPLE_H=96;
let expectedDuration=0,exporting=false,exportCancelled=false;
let clips=[],checked=false,warnings=false,busy=false,engine=null,outputUrl=null;
const pairs=$("pairs"),status=$("status");
function clearOutput(){if(outputUrl)URL.revokeObjectURL(outputUrl);outputUrl=null;$("preview").pause();$("preview").removeAttribute("src");$("preview").load();$("preview").hidden=true;$("download").hidden=true;$("download").removeAttribute("href");$("progress").value=0;}
function invalidate(){expectedDuration=0;checked=false;warnings=false;$("override").checked=false;$("overrideLabel").hidden=true;pairs.replaceChildren();clearOutput();}
function controls(){
  $("files").disabled=busy;$("ratio").disabled=busy;$("music").disabled=busy;$("override").disabled=busy;
  $("check").disabled=busy||clips.length!==5;$("make").disabled=busy||!checked||(warnings&&!$("override").checked);$("cancel").hidden=!exporting||exportCancelled;
  for(const b of $("list").querySelectorAll("button"))b.disabled=busy;
}
function render(){
  const list=$("list");list.replaceChildren();
  clips.forEach((f,i)=>{
    const li=document.createElement("li");li.append(document.createTextNode(f.name+" ("+(f.size/1048576).toFixed(1)+" MB) "));
    for(const [label,action] of [["↑",()=>{if(i){[clips[i-1],clips[i]]=[clips[i],clips[i-1]];}}],["↓",()=>{if(i<clips.length-1){[clips[i],clips[i+1]]=[clips[i+1],clips[i]];}}],["हटाएँ",()=>clips.splice(i,1)]]){
      const b=document.createElement("button");b.textContent=label;b.type="button";b.onclick=()=>{action();invalidate();render();};li.append(b);
    }
    const frameButton=document.createElement("button");frameButton.type="button";frameButton.textContent="अगली क्लिप का Start Frame";frameButton.onclick=()=>saveEndFrame(f,i);li.append(frameButton);list.append(li);
  });
  $("summary").textContent=clips.length+"/5 क्लिप • "+(clips.reduce((s,f)=>s+f.size,0)/1048576).toFixed(1)+" MB";controls();
}
$("files").onchange=()=>{
  const next=clips.concat(Array.from($("files").files||[]));$("files").value="";
  if(next.length>5||next.reduce((s,f)=>s+f.size,0)>MAX_BYTES||next.some(f=>!f.name.toLowerCase().endsWith(".mp4"))){status.textContent="केवल पाँच MP4, कुल अधिकतम 100 MB चुनें।";return;}
  clips=next;invalidate();render();status.textContent="";
};
$("ratio").onchange=()=>{invalidate();controls();};
$("music").onchange=()=>{clearOutput();};
$("override").onchange=controls;
function event(target,name,action,timeout=12000){
  return new Promise((resolve,reject)=>{
    const cleanup=()=>{clearTimeout(timer);target.removeEventListener(name,ok);target.removeEventListener("error",fail);};
    const ok=()=>{cleanup();resolve();},fail=()=>{cleanup();reject(Error("MP4 पढ़ने में समस्या ("+name+", media error "+(target.error?.code||"?")+")"));};
    const timer=setTimeout(()=>{cleanup();reject(Error("वीडियो फ्रेम नहीं पढ़ा जा सका ("+name+")"));},timeout);
    target.addEventListener(name,ok,{once:true});target.addEventListener("error",fail,{once:true});try{action();}catch(e){cleanup();reject(e);}
  });
}
// A seek can complete before Android Chrome presents the decoded frame.
// Wait for a presentation callback when supported, with a bounded fallback for paused video.
async function seekFrame(v,time){
  let callbackId=null,timer=null;
  const presented=new Promise(resolve=>{
    timer=setTimeout(resolve,350);
    if(typeof v.requestVideoFrameCallback==="function"){
      callbackId=v.requestVideoFrameCallback(()=>resolve());
    }
  });
  try{
    if(Math.abs(v.currentTime-time)>.001||v.seeking){
      await event(v,"seeked",()=>{v.currentTime=time;});
    }
    await presented;
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    if(v.readyState<2)throw Error("वीडियो फ्रेम अभी उपलब्ध नहीं है।");
  }finally{
    clearTimeout(timer);
    if(callbackId!==null&&typeof v.cancelVideoFrameCallback==="function")v.cancelVideoFrameCallback(callbackId);
  }
}
function capture(v){
  const canvas=document.createElement("canvas");canvas.width=SAMPLE_W;canvas.height=SAMPLE_H;
  const c=canvas.getContext("2d",{willReadFrequently:true});
  c.fillStyle="#000";c.fillRect(0,0,SAMPLE_W,SAMPLE_H);
  const scale=Math.min(SAMPLE_W/v.videoWidth,SAMPLE_H/v.videoHeight),w=v.videoWidth*scale,h=v.videoHeight*scale;
  c.drawImage(v,(SAMPLE_W-w)/2,(SAMPLE_H-h)/2,w,h);
  const data=c.getImageData(0,0,SAMPLE_W,SAMPLE_H).data;
  const preview=document.createElement("canvas");preview.width=240;preview.height=Math.round(240*v.videoHeight/v.videoWidth);preview.getContext("2d").drawImage(v,0,0,preview.width,preview.height);
  return {data,src:preview.toDataURL("image/jpeg",.8)};
}
async function inspect(f){
  const v=document.createElement("video"),url=URL.createObjectURL(f);
  v.muted=true;v.playsInline=true;v.preload="auto";
  try{
    await event(v,"loadeddata",()=>{v.src=url;});
    const d=v.duration;
    if(!Number.isFinite(d)||d<2||d>15||!v.videoWidth||!v.videoHeight)throw Error("हर क्लिप 2–15 सेकंड की पढ़ने योग्य MP4 होनी चाहिए।");
    await seekFrame(v,Math.min(.04,d/2));const start=capture(v);
    await seekFrame(v,Math.max(0,d-.12));const end=capture(v);
    return {start,end,d,w:v.videoWidth,h:v.videoHeight};
  }finally{v.removeAttribute("src");v.load();URL.revokeObjectURL(url);}
}
async function saveEndFrame(file,index){
  if(busy)return;
  busy=true;controls();
  const v=document.createElement("video"),url=URL.createObjectURL(file);
  v.muted=true;v.playsInline=true;v.preload="auto";
  try{
    status.textContent="क्लिप का अंतिम फ्रेम पढ़ रहे हैं…";
    await event(v,"loadeddata",()=>{v.src=url;});
    if(!Number.isFinite(v.duration)||v.duration<.1||!v.videoWidth||!v.videoHeight)throw Error("वीडियो का आकार या अवधि अमान्य है");
    await seekFrame(v,Math.max(0,v.duration-.025));
    const canvas=document.createElement("canvas");
    canvas.width=v.videoWidth;canvas.height=v.videoHeight;
    canvas.getContext("2d").drawImage(v,0,0);
    const blob=await new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(Error("PNG नहीं बना")),"image/png"));
    const pngUrl=URL.createObjectURL(blob),link=document.createElement("a");
    link.href=pngUrl;link.download="Magic-Makeover-clip-"+(index+1)+"-end.png";document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(pngUrl),60000);
    status.textContent="अंतिम फ्रेम तैयार • "+canvas.width+"×"+canvas.height+"। अगले Flow वीडियो के Start Frame में यह PNG चुनें।";
  }catch(e){status.textContent=file.name+": "+e.message;}
  finally{v.removeAttribute("src");v.load();URL.revokeObjectURL(url);busy=false;controls();}
}
function showPair(a,b,i){
  const p=document.createElement("p"),r=compareFrames(a.end.data,b.start.data,SAMPLE_W,SAMPLE_H);
  const aspectMismatch=Math.abs(a.w/a.h-b.w/b.h)>.05;
  const warning=r.warning||aspectMismatch;
  console.info("Makeover seam",i+1,"difference",r.difference,"aspectMismatch",aspectMismatch,"durations",a.d,b.d);
  p.textContent=`कट ${i+1} → ${i+2}: ${warning?"बदलाव दिख रहा है — जाँचें":"फ्रेम में बड़ा अंतर नहीं मिला"}`;
  if(warning)p.className="warning";
  const row=document.createElement("div");row.className="pair";
  for(const [label,s] of [["पिछला अंत",a.end.src],["अगली शुरुआत",b.start.src]]){
    const box=document.createElement("div"),im=document.createElement("img"),cap=document.createElement("small");im.src=s;im.alt=label;cap.textContent=label;box.append(im,cap);row.append(box);
  }pairs.append(p,row);return warning;
}
$("check").onclick=async()=>{
  if(busy||clips.length!==5)return;invalidate();busy=true;controls();status.textContent="फ्रेम पढ़ रहे हैं…";
  try{
    const info=[];for(const f of clips){try{info.push(await inspect(f));}catch(e){throw Error(f.name+": "+e.message);}}
    for(let i=0;i<info.length-1;i++)warnings=showPair(info[i],info[i+1],i)||warnings;
    const portrait=$("ratio").value==="portrait";
    if(info.some(x=>Math.abs(x.w/x.h-(portrait?9/16:16/9))>.06)){warnings=true;const p=document.createElement("p");p.className="warning";p.textContent="चुने आकार से कुछ क्लिप का आकार अलग है; कमरे को काटने की जगह काली पट्टियाँ रहेंगी।";pairs.append(p);}
    expectedDuration=info.reduce((s,x)=>s+x.d,0);
    if(info.some(x=>Math.abs(x.d-8)>.15)){
      warnings=true;const p=document.createElement("p");p.className="warning";
      p.textContent="कुछ क्लिप 8 सेकंड की नहीं हैं। अंतिम वीडियो लगभग "+expectedDuration.toFixed(2)+" सेकंड की होगी, जरूरी नहीं कि 40 सेकंड की हो।";pairs.append(p);
    }
    $("overrideLabel").hidden=!warnings;checked=true;
    status.textContent=info.reduce((s,x)=>s+x.d,0).toFixed(2)+" सेकंड • "+(warnings?"कट स्वयं जाँचें।":"चारों कट का प्रारंभिक परीक्षण पूरा।");
  }catch(e){status.textContent=e.message;}finally{busy=false;controls();}
};
$("cancel").onclick=()=>{if(!exporting||exportCancelled)return;exportCancelled=true;if(engine){engine.terminate();engine=null;}status.textContent="निर्माण रोका गया।";controls();};
$("make").onclick=async()=>{
  if(busy||!checked||(warnings&&!$("override").checked)||clips.length!==5)return;
  clearOutput();busy=true;exporting=true;exportCancelled=false;controls();$("progress").value=0;
  let ff;
  const ensureActive=()=>{if(exportCancelled)throw Error("निर्माण रोका गया।");};
  try{
    const music=$("music").files[0];
    if(music&&music.size>20*1024*1024)throw Error("संगीत फ़ाइल 20 MB से छोटी रखें।");
    status.textContent="मुफ्त MP4 इंजन लोड हो रहा है…";
    const {FFmpeg}=await import("../vendor/ffmpeg/esm/index.js");ensureActive();
    ff=new FFmpeg();engine=ff;controls();
    await ff.load({coreURL:new URL("../vendor/ffmpeg/core/ffmpeg-core.js",import.meta.url).href,wasmURL:new URL("../vendor/ffmpeg/core/ffmpeg-core.wasm",import.meta.url).href});
    const run=async(args)=>{if(engine!==ff)throw Error("निर्माण रोका गया।");if(await ff.exec(args)!==0)throw Error("MP4 conversion विफल; क्लिप या फोन की मेमोरी जाँचें।");};
    const [w,h]=$("ratio").value==="portrait"?[720,1280]:[1280,720];
    const names=[];
    for(let i=0;i<clips.length;i++){
      status.textContent=`क्लिप ${i+1}/5 तैयार हो रही है…`;
      const name="part-"+i+".mp4";await ff.writeFile("input.mp4",new Uint8Array(await clips[i].arrayBuffer()));await run(normalizationArgs("input.mp4",name,w,h));await ff.deleteFile("input.mp4");names.push(name);$("progress").value=(i+1)/6;
    }
    await ff.writeFile("parts.txt",new TextEncoder().encode(names.map(n=>"file '"+n+"'").join("\n")+"\n"));
    if(music)await ff.writeFile("music",new Uint8Array(await music.arrayBuffer()));
    status.textContent="सभी क्लिप जोड़ रहे हैं…";await run(concatArgs(!!music));
    const result=await ff.readFile("final.mp4");ensureActive();
    if(typeof result==="string"||result.length<1000)throw Error("खाली या अमान्य MP4");
    outputUrl=URL.createObjectURL(new Blob([result],{type:"video/mp4"}));
    const v=$("preview");await event(v,"loadedmetadata",()=>{v.src=outputUrl;v.load();});ensureActive();
    if(v.videoWidth!==w||v.videoHeight!==h)throw Error("आउटपुट की तकनीकी जाँच विफल");
    if(!validOutputDuration(v.duration,expectedDuration))throw Error("MP4 की अवधि गलत है: अपेक्षित "+expectedDuration.toFixed(2)+" सेकंड, मिली "+v.duration.toFixed(2)+" सेकंड। अधूरी वीडियो डाउनलोड नहीं होगी।");
    v.hidden=false;$("download").href=outputUrl;$("download").hidden=false;$("progress").value=1;
    status.textContent="MP4 तैयार • "+v.duration.toFixed(2)+" सेकंड • "+w+"×"+h+"। पहले पूरी वीडियो देखें, फिर डाउनलोड करें।";
  }catch(e){clearOutput();status.textContent=exportCancelled?"निर्माण रोका गया।":("वीडियो नहीं बनी: "+(e.message||String(e)));}
  finally{if(ff&&engine===ff)ff.terminate();engine=null;busy=false;exporting=false;controls();}
};
render();

const topicSelect=$("promptTopic"),promptResults=$("promptResults"),promptStatus=$("promptStatus");
for(const topic of makeoverTopics){
  const option=document.createElement("option");option.value=topic.id;option.textContent=topic.label;topicSelect.append(option);
}
function showPrompts(){
  promptResults.replaceChildren();
  const prompts=makeoverPrompts(topicSelect.value,$("ratio").value);
  prompts.forEach((prompt,i)=>{
    const title=document.createElement("h3");title.textContent="क्लिप "+(i+1)+" • "+(i*8)+"–"+((i+1)*8)+" सेकंड";
    const area=document.createElement("textarea");area.className="prompt-text";area.readOnly=true;area.value=prompt;area.setAttribute("aria-label","Flow prompt "+(i+1));
    const copy=document.createElement("button");copy.type="button";copy.textContent="प्रॉम्प्ट कॉपी करें";
    copy.onclick=async()=>{
      try{await navigator.clipboard.writeText(prompt);promptStatus.textContent="क्लिप "+(i+1)+" का प्रॉम्प्ट कॉपी हुआ।";}
      catch{area.focus();area.select();promptStatus.textContent="प्रॉम्प्ट चुन लिया है; फोन का Copy विकल्प दबाएँ।";}
    };
    promptResults.append(title,area,copy);
  });
  promptStatus.textContent="पाँच क्रमवार प्रॉम्प्ट तैयार • 40 सेकंड की योजना।";
}
$("buildPrompts").onclick=showPrompts;
$("dailyTopic").onclick=()=>{
  const now=new Date(),day=Math.floor(Date.UTC(now.getFullYear(),now.getMonth(),now.getDate())/86400000);
  topicSelect.value=makeoverTopics[day%makeoverTopics.length].id;voiceTopic();showPrompts();
};
const voiceTopic=()=>{$("voiceTopic").textContent=topicSelect.selectedOptions[0]?.textContent||"—";};
topicSelect.addEventListener("change",voiceTopic);voiceTopic();
topicSelect.onchange=()=>{if(promptResults.childElementCount)showPrompts();};
$("ratio").addEventListener("change",()=>{if(promptResults.childElementCount)showPrompts();});
