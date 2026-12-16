// Independent video studios: no Khoji state, mascot or release tags.
"use strict";
const IndependentStudio = (() => {
  const REPOSITORY = "sunny1991-co/Ai--assistant-";
  const API = "https://api.github.com/repos/" + REPOSITORY;
  const BRANDS = {
    makeover: {icon:"🏡", name:"नया रूप", sub:"Lifestyle • घर, फैशन, गाड़ी और हर दिन नया रूप", topics:["छोटे पुराने बेडरूम को आधुनिक और आरामदायक बनाना","पुराने कमरे का आधुनिक मेकओवर","छोटे किचन का नया डिजाइन","बालकनी का नया रूप","छोटे बेडरूम में ज्यादा जगह","पुराने घर की लाइटिंग","छत का गार्डन"]},
    sanatan: {icon:"🛕", name:"सनातन रहस्य", sub:"प्राचीन कथाएँ, अनसुने रहस्य", topics:["रामायण की संजीवनी बूटी की कथा","पंचमुखी हनुमान की कथा","शिव के तीसरे नेत्र की कथा","जगन्नाथ मंदिर की परंपराएँ","विष्णु के दस अवतार","संजीवनी की कथा","केदारनाथ मंदिर का इतिहास"]}
  };
  // Evergreen suggestions, not fabricated live trend rankings. The live buttons
  // open current external search results without consuming script/image API quota.
  const LIFESTYLE = [
    ["सोमवार", [["home","Home Makeover",["छोटे पुराने बेडरूम को आधुनिक और आरामदायक बनाना","पुराना बेडरूम से आधुनिक कमरा","छोटे कमरे का स्मार्ट स्टोरेज","पुराने लिविंग रूम का नया रूप"]],["men","Men's Fashion",["साधारण लड़के का कॉलेज फैशन","पुरानी शर्ट से स्मार्ट कैजुअल लुक","बजट में स्ट्रीटवियर लुक"]]]],
    ["मंगलवार", [["gadgets","Smart Gadgets",["पुराना स्टडी डेस्क से स्मार्ट डेस्क","साधारण लाइटिंग से स्मार्ट होम","मोबाइल चार्जिंग स्टेशन का नया रूप"]],["women","Women's Fashion",["साधारण कुर्ती से इंडो-वेस्टर्न लुक","कॉलेज आउटफिट का नया रूप","साधारण कपड़ों से पार्टी लुक"]]]],
    ["बुधवार", [["vehicle","Car & Bike",["पुरानी बाइक का आधुनिक स्टाइल कॉन्सेप्ट","पुरानी कार का नया इंटीरियर","स्कूटी का नया कलर और स्टाइल"]],["grooming","Grooming",["साधारण हेयरकट से आधुनिक हेयरस्टाइल","दाढ़ी और हेयरस्टाइल का नया रूप","ऑफिस के लिए साफ-सुथरा लुक"]]]],
    ["गुरुवार", [["kitchen","Kitchen",["पुराने किचन का मॉड्यूलर लुक","छोटे किचन में व्यवस्थित स्टोरेज","किचन लाइटिंग का नया रूप"]],["beauty","Beauty",["साधारण से सॉफ्ट पार्टी मेकअप","नैचुरल मेकअप लुक","वैनिटी टेबल का नया रूप"]]]],
    ["शुक्रवार", [["gaming","Gaming Setup",["पुराने कंप्यूटर डेस्क का गेमिंग सेटअप","केबल मैनेजमेंट और डेस्क लाइटिंग","छोटे कमरे में गेमिंग कॉर्नर"]],["future","Future Lifestyle",["पुराने कमरे का भविष्यवादी कॉन्सेप्ट","भविष्य की स्मार्ट बाइक का डिजाइन","2050 का स्मार्ट डेस्क कॉन्सेप्ट"]]]],
    ["शनिवार", [["garden","Garden",["खाली बालकनी से छोटा गार्डन","पुरानी छत का ग्रीन कॉर्नर","बगीचे की शाम की लाइटिंग"]],["fitness","Fitness",["खाली कोने से होम जिम","पुराने होम जिम का व्यवस्थित सेटअप","फिटनेस उपकरण का स्टोरेज"]]]],
    ["रविवार", [["luxury","Luxury Lifestyle",["साधारण कमरे का प्रीमियम लुक","साधारण आउटफिट का एलिगेंट लुक","बजट में लग्जरी डेस्क डिजाइन"]],["wedding","Wedding & Festival",["साधारण हॉल की शादी सजावट","त्योहार के लिए घर का नया रूप","साधारण शादी के आउटफिट का नया रूप"]],["travel","Travel",["साधारण ट्रैवल बैग का व्यवस्थित सेटअप","पुरानी वैन का यात्रा इंटीरियर कॉन्सेप्ट","ट्रैवल एक्सेसरीज का नया रूप"]]]]
  ];
  const categories=LIFESTYLE.flatMap(d=>d[1]);
  function todayIndex(){
    const day=new Intl.DateTimeFormat("en-US",{weekday:"short",timeZone:"Asia/Kolkata"}).format(new Date());
    return ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"].indexOf(day);
  }
  function lifestylePicker(form,topic){
    const day=el("select"),cat=el("select"),search=el("input"),results=el("div","","row");
    search.placeholder="विषय खोजें — बाइक, कपड़े, कमरा…";
    search.maxLength=150;
    const option=(value,label)=>{const o=el("option",label);o.value=value;return o;};
    LIFESTYLE.forEach((d,i)=>day.append(option(String(i),d[0])));
    day.append(option("all","सभी दिन / सभी कैटेगरी"));
    day.value=String(Math.max(0,todayIndex()));
    const field=(title,control)=>{const l=el("label",title,"field");l.append(control);return l;};
    const fill=()=>{cat.replaceChildren(option("all","सभी कैटेगरी"));const list=day.value==="all"?categories:LIFESTYLE[Number(day.value)][1];list.forEach(x=>cat.append(option(x[0],x[1])));};
    const refresh=()=>{results.replaceChildren();const q=search.value.trim().toLocaleLowerCase();const list=(day.value==="all"?categories:LIFESTYLE[Number(day.value)][1]).filter(x=>cat.value==="all"||x[0]===cat.value);
      for(const x of list){for(const t of x[2]){if(!q||[t,x[1],x[0]].join(" ").toLocaleLowerCase().includes(q))results.append(button(t,()=>{topic.value=t;topic.dataset.lifestyleCategory=x[0];cat.value=x[0];refresh();}));}}
      if(!results.children.length)results.append(el("p","स्थानीय सूची में नहीं मिला। अपना विषय लिखें या लाइव खोज खोलें।","muted small"));
    };
    fill();refresh();day.onchange=()=>{fill();delete topic.dataset.lifestyleCategory;topic.value="";refresh();};cat.onchange=()=>{delete topic.dataset.lifestyleCategory;topic.value="";refresh();};search.oninput=refresh;
    const external=el("div","","row");const query=()=>search.value.trim()||topic.value.trim()||(categories.find(x=>x[0]===cat.value)?.[1])||"India lifestyle makeover";
    external.append(button("YouTube पर खोजें",()=>openLink("https://www.youtube.com/results?search_query="+encodeURIComponent(query()+" India makeover"))),button("Google Trends",()=>openLink("https://trends.google.com/trends/explore?geo=IN&date=now%207-d&q="+encodeURIComponent(query()))));
    form.append(field("सप्ताह का दिन (IST)",day),field("Lifestyle कैटेगरी",cat),field("विषय खोजें",search),external,el("p","नीचे तैयार विषय सुझाव हैं, लाइव रैंकिंग नहीं। वर्तमान ट्रेंड के लिए ऊपर खोज खोलें।","muted small"),results);
    return ()=>cat.value==="all"?(topic.dataset.lifestyleCategory||""):cat.value;
  }
  const token = () => S.get("ghToken", "");
  async function request(path, body) {
    const method = body ? "POST" : "GET";
    const headers = {Accept:"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"};
    if (token()) headers.Authorization = "Bearer " + token();
    if (body) headers["Content-Type"] = "application/json";
    let status, raw;
    try {
      const r = await fetch(API + path,{method,headers,body:body ? JSON.stringify(body):undefined,cache:"no-store"});
      status=r.status; raw=await r.text();
    } catch (error) {
      if (!IS_APP) throw error;
      const r=await nativeCall("http",method,API+path,JSON.stringify(headers),body ? JSON.stringify(body):"");
      status=r.status; raw=r.text || "";
    }
    if (status === 401) throw Object.assign(new Error("GitHub token पुराना या गलत है — Khoj Studio में नया token लगाएँ।"), {code: 401});
    if (status === 403) throw Object.assign(new Error("Token को इसकी permission नहीं — token में Actions और Contents “Read and write” चाहिए।"), {code: 403});
    if (status < 200 || status >= 300) throw new Error("GitHub HTTP " + status + " — internet जाँचें या थोड़ी देर बाद फिर कोशिश करें।");
    return raw ? JSON.parse(raw) : null;
  }
  // A rejected or under-permitted token: say so plainly and offer the screen where the token is changed.
  function problem(node,e){
    node.replaceChildren(el("span",(e.code?"❌ ":"")+e.message,"small"));
    if(e.code===401||e.code===403){node.append(" ");const fix=button("🔑 token बदलो",()=>{location.hash="#khoj";});node.append(fix);}
  }
  const el=(tag,text,cls) => {const e=document.createElement(tag); if(text)e.textContent=text; if(cls)e.className=cls; return e;};
  function button(text,fn){const b=el("button",text,"btn"); b.type="button"; b.onclick=fn; return b;}
  function safeAsset(url){try{const u=new URL(url);return u.protocol==="https:" && u.hostname==="github.com" && u.pathname.toLowerCase().startsWith("/"+REPOSITORY.toLowerCase()+"/releases/download/");}catch(e){return false;}}
  // 🔮 Rashifal for a chosen date (default today): one Short with all twelve signs. It also runs by itself every
  // morning at 5:47 IST, and skips a date that was already made in advance from here.
  function todayIST(){
    const d=new Intl.DateTimeFormat("en-CA",{timeZone:"Asia/Kolkata",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());
    const part=t=>d.find(x=>x.type===t).value;
    return [part("year"),part("month"),part("day")].join("-");
  }
  function addDays(iso,n){const d=new Date(iso+"T00:00:00Z");d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10);}
  function hindiDate(iso){
    const m=["जनवरी","फ़रवरी","मार्च","अप्रैल","मई","जून","जुलाई","अगस्त","सितंबर","अक्टूबर","नवंबर","दिसंबर"];
    const [y,mo,d]=iso.split("-").map(Number);
    const t=todayIST(), word=iso===t?"आज":iso===addDays(t,1)?"कल":iso===addDays(t,-1)?"बीते कल":"";
    return d+" "+m[mo-1]+" "+y+(word?" ("+word+")":"");
  }
  function rashifalCard(){
    const card=el("div","","card"), info=el("div","","small");
    card.append(el("h3","🔮 राशिफल"),el("p","रोज़ सुबह 5:47 बजे (भारतीय समय) सभी 12 राशियों का एक Short अपने आप बनता है। नीचे तारीख चुनकर किसी भी दिन (जैसे कल) का राशिफल पहले से बना सकते हैं।","muted small"));
    const day=el("input");day.type="date";day.value=todayIST();day.min=addDays(todayIST(),-1);day.max=addDays(todayIST(),30);
    const dl=el("label","📅 किस तारीख का राशिफल","field");dl.append(day);
    const chosen=()=>{const v=day.value; return /^\d{4}-\d{2}-\d{2}$/.test(v)&&v>=day.min&&v<=day.max?v:"";};
    const topic=()=>"दैनिक राशिफल "+chosen();
    const make=button("🔮 राशिफल बनाओ",async()=>{
      if(!token()){info.textContent="पहले GitHub token जोड़ें।";return;}
      if(!chosen()){info.textContent="बीते कल से 30 दिन आगे तक की कोई तारीख चुनें।";return;}
      make.disabled=true;
      try{await request("/actions/workflows/independent-studios.yml/dispatches",{ref:"main",inputs:{channel:"sanatan",topic:topic(),which:"short",category:""}});
        info.textContent="अनुरोध स्वीकार हुआ। लगभग 15–25 मिनट में "+hindiDate(chosen())+" का Short तैयार होगा; फिर ↻ दबाएँ।";
      }catch(e){problem(info,e);}finally{make.disabled=false;}
    });
    make.classList.add("primary");
    const check=async()=>{
      if(!chosen()){info.textContent="बीते कल से 30 दिन आगे तक की कोई तारीख चुनें।";return;}
      const when=hindiDate(chosen()), want=topic();
      info.textContent="जाँच रहे हैं…";
      try{
        const releases=await request("/releases?per_page=50");
        const found=(Array.isArray(releases)?releases:[]).find(r=>!r.draft&&r.name==="sanatan: "+want);
        if(want!==topic()) return;          // the date changed while we were checking
        if(found){
          info.replaceChildren(el("p","✅ "+when+" का राशिफल तैयार है:","small"));
          for(const a of (found.assets||[]).filter(a=>a.name.endsWith(".mp4")&&safeAsset(a.browser_download_url))){
            const row=el("div","","row");
            row.append(button("▶ "+a.name,()=>{const v=el("video");v.controls=true;v.playsInline=true;v.style.width="100%";v.src=a.browser_download_url;const old=info.querySelector("video");if(old)old.remove();info.append(v);}),
                       button("⬇ डाउनलोड",()=>openLink(a.browser_download_url)));
            info.append(row);
          }
          return;
        }
        const runs=await request("/actions/workflows/independent-studios.yml/runs?per_page=20");
        const busy=(runs.workflow_runs||[]).some(x=>{const t=String(x.display_title||"");return x.status!=="completed"&&(t.startsWith("sanatan · "+want)||(chosen()===todayIST()&&t==="sanatan · दैनिक राशिफल"));});
        if(want!==topic()) return;
        info.textContent=busy?"⏳ "+when+" का राशिफल अभी बन रहा है।":when+" का राशिफल अभी नहीं बना। ऊपर का बटन दबाएँ"+(chosen()===todayIST()?" या सुबह 5:47 का इंतज़ार करें।":"।");
      }catch(e){problem(info,e);}
    };
    day.onchange=()=>{info.textContent="";if(token())check();};
    card.append(dl,make," ",button("↻ स्थिति",check),info);
    if(token())check();
    return card;
  }
  // 🪔 This month's festivals, vrats, sankranti and eclipses (studio/festivals.py → web/data/festivals-YYYY.json).
  // The newest calendar comes from the repo (so a ✓ added later shows at once); offline, the copy inside the app.
  // A video for each date is made by itself 2 days before (festival-videos.yml); "अभी बनाओ" makes it now.
  const KIND={tyohar:["त्योहार","#e8590c"],jayanti:["जयंती","#c2255c"],vrat:["व्रत","#2f9e44"],sankranti:["संक्रांति","#f59f00"],grahan:["ग्रहण","#5f3dc4"]};
  const calendars={};
  async function calendarYear(y){
    if(calendars[y])return calendars[y];
    let data=null;
    if(token()){try{const r=await request("/contents/web/data/festivals-"+y+".json?ref=main");
      data=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(String(r.content||"").replace(/\s/g,"")),c=>c.charCodeAt(0))));}catch(e){data=null;}}
    if(!data){try{const r=await fetch("data/festivals-"+y+".json",{cache:"no-store"});if(r.ok)data=await r.json();}catch(e){data=null;}}
    if(data&&Array.isArray(data.events))calendars[y]=data;
    return calendars[y]||null;
  }
  function badge(e){
    if(e.status==="VERIFIED")return "✓ "+(e.kind==="grahan"?"NASA ग्रहण सूची से मिलान":"सरकारी सूची से मिलान");
    if(e.status==="CHECK")return "⚠ सरकारी सूची में तारीख "+(e.official_date?hindiDate(e.official_date):"अलग")+" — स्थानीय पंचांग से मिलाएँ";
    return "पंचांग गणना (दिल्ली) — स्थानीय पंचांग से मिला लें";
  }
  function festivalCard(){
    const card=el("div","","card"), grid=el("div"), detail=el("div","","small"), head=el("div","","row");
    card.append(el("h3","🪔 इस महीने के पर्व"),el("p","हर त्योहार, व्रत, संक्रांति और ग्रहण। हर तारीख की वीडियो (1 Short + 1 लंबी) 2 दिन पहले अपने आप बनती है; अपलोड आप खुद करें।","muted small"));
    let [y,m]=todayIST().split("-").map(Number);
    const title=el("strong");
    const move=k=>{m+=k;if(m<1){m=12;y--;}if(m>12){m=1;y++;}draw();};
    head.append(button("◀",()=>move(-1)),title,button("▶",()=>move(1)));
    grid.style.cssText="display:grid;grid-template-columns:repeat(7,1fr);gap:3px;margin:8px 0";
    const months=["जनवरी","फ़रवरी","मार्च","अप्रैल","मई","जून","जुलाई","अगस्त","सितंबर","अक्टूबर","नवंबर","दिसंबर"];
    async function show(iso,events){
      detail.replaceChildren(el("h4",hindiDate(iso)));
      for(const e of events){
        const box=el("div");box.style.cssText="border-left:4px solid "+KIND[e.kind][1]+";padding:4px 8px;margin:6px 0";
        box.append(el("div",e.name,""),el("div",KIND[e.kind][0]+" · "+e.vaar+" · "+e.tithi,"muted small"),el("div",badge(e),"small"));
        if(e.note)box.append(el("div",e.note,"muted small"));
        if(e.shubh_rashi&&e.shubh_rashi.length)box.append(el("div","✨ विशेष शुभ राशियाँ (गोचर अनुसार): "+e.shubh_rashi.join(", "),"small"));
        detail.append(box);
      }
      const status=el("div","","small"), wanted=events.some(e=>e.video);
      if(!wanted){detail.append(el("p","इस तारीख के लिए वीडियो नहीं बनती (जैसे भारत में न दिखने वाला ग्रहण)।","muted small"));return;}
      const make=button("🎬 अभी बनाओ",async()=>{
        if(!token()){status.textContent="पहले GitHub token जोड़ें।";return;}
        make.disabled=true;
        try{await request("/actions/workflows/festival-videos.yml/dispatches",{ref:"main",inputs:{date:iso}});
          status.textContent="अनुरोध स्वीकार हुआ। लगभग 30–45 मिनट में Short और लंबी वीडियो तैयार होंगी; नीचे गैलरी में दिखेंगी।";
        }catch(e){problem(status,e);}finally{make.disabled=false;}
      });
      make.classList.add("primary");
      detail.append(make,status);
      if(!token()){status.textContent=events.some(e=>e.auto_video)?"वीडियो 2 दिन पहले अपने आप बनेगी।":"⚠ जाँच बाकी, इसलिए अपने आप नहीं बनेगी — चाहें तो “अभी बनाओ” दबाएँ।";return;}
      try{
        const r=await request("/releases?per_page=60");
        const found=(Array.isArray(r)?r:[]).find(x=>!x.draft&&String(x.name||"").startsWith("sanatan: पर्व "+iso));
        status.textContent=found?"✅ वीडियो तैयार है — नीचे गैलरी में “"+found.name+"”।":
          events.some(e=>e.auto_video)?"वीडियो "+hindiDate(addDays(iso,-2))+" को अपने आप बनेगी।":"⚠ जाँच बाकी, इसलिए अपने आप नहीं बनेगी — चाहें तो “अभी बनाओ” दबाएँ।";
      }catch(e){problem(status,e);}
    }
    async function draw(){
      title.textContent=" "+months[m-1]+" "+y+" ";
      grid.replaceChildren(...["सो","मं","बु","गु","शु","श","र"].map(d=>{const c=el("div",d,"muted small");c.style.textAlign="center";return c;}));
      detail.replaceChildren(el("p","लोड हो रहा है…","muted small"));
      const data=await calendarYear(y);
      if(!data){detail.replaceChildren(el("p",y+" का कैलेंडर अभी उपलब्ध नहीं है।","muted small"));return;}
      const key=y+"-"+String(m).padStart(2,"0");
      const byDay={};
      for(const e of data.events)if(e.date.startsWith(key))(byDay[e.date]=byDay[e.date]||[]).push(e);
      const first=new Date(Date.UTC(y,m-1,1)).getUTCDay(), days=new Date(Date.UTC(y,m,0)).getUTCDate();
      for(let i=0;i<(first+6)%7;i++)grid.append(el("div"));
      const today=todayIST();
      for(let d=1;d<=days;d++){
        const iso=key+"-"+String(d).padStart(2,"0"), evs=byDay[iso]||[];
        const cell=el("button","","");cell.type="button";
        cell.style.cssText="min-height:52px;padding:2px;border-radius:8px;border:1px solid "+(iso===today?"#e8590c":"rgba(128,128,128,.3)")+";background:transparent;color:inherit;font-size:12px;text-align:left;overflow:hidden";
        cell.append(el("div",String(d),""));
        for(const e of evs.slice(0,2)){const chip=el("div",e.name.split(" — ")[0].slice(0,14),"");chip.style.cssText="background:"+KIND[e.kind][1]+";color:#fff;border-radius:4px;font-size:9px;padding:0 2px;margin-top:1px;white-space:nowrap;overflow:hidden";cell.append(chip);}
        if(evs.length>2)cell.append(el("div","+"+(evs.length-2),"muted small"));
        if(evs.length)cell.onclick=()=>show(iso,evs);else cell.disabled=true;
        grid.append(cell);
      }
      const upcoming=Object.keys(byDay).sort().find(k=>k>=today)||Object.keys(byDay).sort()[0];
      if(upcoming)show(upcoming,byDay[upcoming]);else detail.replaceChildren(el("p","इस महीने कोई पर्व नहीं मिला।","muted small"));
    }
    const legend=el("div","","small");
    for(const k of Object.keys(KIND)){const s=el("span"," "+KIND[k][0]+" ","");s.style.cssText="background:"+KIND[k][1]+";color:#fff;border-radius:4px;margin-right:4px;padding:0 4px";legend.append(s);}
    card.append(head,legend,grid,detail);
    draw();
    return card;
  }
  // 🎞️ The owner's own short clips (e.g. 8-second clips made in the Gemini app) → one video of about a minute.
  // Clips go to a temporary GitHub pre-release (or, if this phone blocks that upload, a temporary folder on the
  // clip-uploads branch); the makeover-clips workflow joins them with Hindi narration and music, then removes them.
  async function gh(method, url, body, raw){
    const headers={Accept:"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28",Authorization:"Bearer "+token()};
    if(body!==undefined) headers["Content-Type"]=raw?"video/mp4":"application/json";
    const payload=body===undefined?undefined:(raw?body:JSON.stringify(body));
    let status,text;
    try{const r=await fetch(url,{method,headers,body:payload,cache:"no-store"});status=r.status;text=await r.text();}
    catch(e){ if(!IS_APP||raw) throw e;
      const r=await nativeCall("http",method,url,JSON.stringify(headers),payload||"");status=r.status;text=r.text||""; }
    let json=null;try{json=text?JSON.parse(text):null;}catch(e){/* not JSON */}
    return {status,json};
  }
  // Owner: "us video ko delete bhi kr sku". A deleted Rashifal leaves a marker tag deleted-rashifal-<DAY>,
  // so the scheduled run never makes that day again (independent-studios.yml `already`).
  const RASHIFAL_NAME="sanatan: दैनिक राशिफल ";
  async function removeRelease(release){
    const ok=(r,extra=[])=>{if(!(r.status>=200&&r.status<300)&&r.status!==404&&!extra.includes(r.status))throw new Error("GitHub "+r.status+(r.json&&r.json.message?": "+r.json.message:""));};
    const name=String(release.name||"");
    if(name.startsWith(RASHIFAL_NAME)){
      const day=name.slice(RASHIFAL_NAME.length).trim();
      if(/^\d{4}-\d{2}-\d{2}$/.test(day)){
        const head=await gh("GET",API+"/git/ref/heads/main");ok(head);
        ok(await gh("POST",API+"/git/refs",{ref:"refs/tags/deleted-rashifal-"+day,sha:head.json.object.sha}),[422]);   // 422: marker already there
      }
    }
    ok(await gh("DELETE",API+"/releases/"+release.id));
    if(release.tag_name) ok(await gh("DELETE",API+"/git/refs/tags/"+encodeURIComponent(release.tag_name)),[422]);
  }
  function base64(buffer){
    const bytes=new Uint8Array(buffer);let s="";
    for(let i=0;i<bytes.length;i+=0x8000)s+=String.fromCharCode.apply(null,bytes.subarray(i,i+0x8000));
    return btoa(s);
  }
  function clipsCard(){
    const card=el("div","","card"), info=el("p","","small"), list=el("div");
    card.append(el("h3","🎙️ हिंदी आवाज़ वाली वीडियो (अपनी क्लिप से)"),
      el("p","Magic Makeover में Flow से बनी वही 5 क्लिप (जुड़ी हुई MP4 नहीं) यहाँ उसी क्रम में चुनिए और वही विषय चुनिए। 3–12 क्लिप चल सकती हैं। हम उन्हें क्रम से जोड़कर हिंदी आवाज़, कैप्शन, अपना बनाया संगीत और “पहले | बाद में” के साथ एक वीडियो बनाएँगे।","muted small"));
    const topic=el("input");topic.maxLength=180;topic.placeholder="जैसे: पुराने बेडरूम का नया रूप";
    const tl=el("label","वीडियो का विषय","field");tl.append(topic);
    // Magic Makeover topics: the same five Flow steps guide the Hindi narration of those clips.
    const flow=el("select"), fl=el("label","✨ Magic Makeover का विषय (Flow से बनी 5 क्लिप)","field");
    flow.append(Object.assign(el("option","— अपना विषय ऊपर लिखा है —"),{value:""}));
    let topics=[];
    fetch("js/makeover-topics.json").then(r=>r.json()).then(list=>{topics=Array.isArray(list)?list:[];
      for(const t of topics) flow.append(Object.assign(el("option",t.label),{value:t.id}));}).catch(()=>{fl.hidden=true;});
    flow.onchange=()=>{const t=topics.find(x=>x.id===flow.value); if(t) topic.value=t.title;};
    fl.append(flow);
    const pick=el("input");pick.type="file";pick.accept="video/*,.mp4,.mov";pick.multiple=true;
    const pl=el("label","वीडियो टुकड़े चुनें","field");pl.append(pick);
    let files=[];
    const draw=()=>{list.replaceChildren();files.forEach((f,i)=>{const row=el("div","","row");
      row.append(el("span",(i+1)+". "+f.name+" ("+(f.size/1048576).toFixed(1)+" MB)","small"),
        button("↑",()=>{if(i){[files[i-1],files[i]]=[files[i],files[i-1]];draw();}}),
        button("↓",()=>{if(i<files.length-1){[files[i+1],files[i]]=[files[i],files[i+1]];draw();}}),
        button("✕",()=>{files.splice(i,1);draw();}));list.append(row);});};
    pick.onchange=()=>{files=files.concat(Array.from(pick.files||[]));pick.value="";draw();};
    const make=button("🎬 टुकड़े जोड़कर वीडियो बनाओ",async()=>{
      const t=topic.value.trim();
      if(!token()){info.textContent="पहले GitHub token जोड़ें।";return;}
      if(!t){info.textContent="पहले विषय लिखें।";return;}
      if(files.length<3||files.length>12){info.textContent="3 से 12 टुकड़े चुनें।";return;}
      if(files.some(f=>f.size>60*1048576)){info.textContent="हर टुकड़ा 60 MB से छोटा होना चाहिए।";return;}
      if(!confirm("यहाँ से क्लिप सार्वजनिक GitHub पर अपलोड होंगी और Git history में रह सकती हैं। क्या आप सहमत हैं?"))return;
      make.disabled=true;
      const tag="clips-"+Date.now();
      try{
        let viaRelease=true, rel;
        try{
          info.textContent="तैयारी…";
          rel=await gh("POST",API+"/releases",{tag_name:tag,name:"(अस्थायी) "+t,prerelease:true,body:"Temporary clips for a makeover video; removed automatically."});
          if(rel.status!==201) throw new Error("release "+rel.status);
          for(let i=0;i<files.length;i++){
            info.textContent=`टुकड़ा ${i+1}/${files.length} भेज रहे हैं…`;
            const up=await gh("POST",`https://uploads.github.com/repos/${REPOSITORY}/releases/${rel.json.id}/assets?name=clip-${String(i+1).padStart(2,"0")}.mp4`,await files[i].arrayBuffer(),true);
            if(up.status!==201) throw new Error("upload "+up.status);
          }
        }catch(e){            // this phone blocked the direct upload: temporary folder on the clip-uploads branch instead
          viaRelease=false;
          if(rel&&rel.json&&rel.json.id) await gh("DELETE",API+"/releases/"+rel.json.id).catch(()=>{});
          await gh("DELETE",API+"/git/refs/tags/"+tag).catch(()=>{});
          if(files.some(f=>f.size>40*1048576)) throw new Error("इस फ़ोन से हर टुकड़ा 40 MB से छोटा होना चाहिए।");
          const branch=await gh("GET",API+"/git/ref/heads/clip-uploads");
          if(branch.status===404){const main=await gh("GET",API+"/git/ref/heads/main");
            const made=await gh("POST",API+"/git/refs",{ref:"refs/heads/clip-uploads",sha:main.json.object.sha});
            if(made.status!==201) throw new Error("branch "+made.status);}
          for(let i=0;i<files.length;i++){
            info.textContent=`टुकड़ा ${i+1}/${files.length} भेज रहे हैं…`;
            const put=await gh("PUT",`${API}/contents/${tag}/clip-${String(i+1).padStart(2,"0")}.mp4`,
              {message:"Temporary makeover clip",branch:"clip-uploads",content:base64(await files[i].arrayBuffer())});
            if(put.status!==201) throw new Error("टुकड़ा "+(i+1)+" नहीं गया (GitHub "+put.status+")");
          }
        }
        await request("/actions/workflows/makeover-clips.yml/dispatches",{ref:"main",inputs:{tag,topic:t,steps:flow.value}});
        info.textContent="✅ सारे टुकड़े पहुँच गए। वीडियो बनने में लगभग 10–15 मिनट लगेंगे; नीचे गैलरी में ↻ दबाकर देखें।"+(viaRelease?"":" (दूसरे रास्ते से भेजे)");
        files=[];draw();
      }catch(e){info.textContent="❌ "+e.message;}finally{make.disabled=false;}
    });
    make.classList.add("primary");
    card.append(fl,tl,pl,list,make,button("निर्माण स्थिति",()=>openLink("https://github.com/"+REPOSITORY+"/actions/workflows/makeover-clips.yml")),info);
    return card;
  }
  // 🎬 Kahani series (studio/kahani.py, kahani-series.yml): an imaginary bhakti story in three ~1 minute Shorts
  // that stop at a turning point, with moving, realistic scenes. The release holds part1-3.mp4 and thumbnails.
  function kahaniCard(){
    const card=el("div","","card"), info=el("div","","small");
    card.append(el("h3","🎬 कहानी सीरीज़ (3 भाग)"),el("p","काल्पनिक भक्ति कहानी या देव-असुर कथा, तीन Short (लगभग 1 मिनट)। भाग 1 और 2 रोचक मोड़ पर रुकते हैं। दृश्य गहराई में चलते हैं। लगभग 30–45 मिनट लगते हैं।","muted small"));
    const idea=el("input");idea.placeholder="कहानी का विचार";idea.maxLength=120;
    const il=el("label","💡 कहानी का विचार","field");il.append(idea);
    const ideas=el("div","","row");
    for(const t of ["गरीब भक्त और भगवान","मंदिर की आख़िरी घंटी","बूढ़ी माँ का दीया","भूखे साधु की परीक्षा"]) ideas.append(button(t,()=>{idea.value=t;}));
    const want=()=>idea.value.trim();
    const make=button("🎬 कहानी बनाओ",async()=>{
      if(!token()){info.textContent="पहले GitHub token जोड़ें।";return;}
      if(want().length<3){info.textContent="कहानी का विचार लिखें या ऊपर से चुनें।";return;}
      make.disabled=true;
      try{await request("/actions/workflows/kahani-series.yml/dispatches",{ref:"main",inputs:{idea:want(),test:false}});
        info.textContent="अनुरोध स्वीकार हुआ। लगभग 30–45 मिनट में तीनों भाग तैयार होंगे; फिर ↻ दबाएँ।";
      }catch(e){problem(info,e);}finally{make.disabled=false;}
    });
    make.classList.add("primary");
    // ⚔️ देव-असुर कथाएँ: fixed Puranic events (studio/paurani.py), told cinematically with war drums
    const kathas=el("div","","row");
    for(const [key,name] of [["mahishasura","माँ दुर्गा और महिषासुर"],["narasimha","नृसिंह अवतार"],["samudra-manthan","समुद्र मंथन"],["raktabija","माँ काली और रक्तबीज"],["kamsa","श्रीकृष्ण और कंस"]]){
      const b=button("⚔️ "+name,async()=>{
        if(!token()){info.textContent="पहले GitHub token जोड़ें।";return;}
        b.disabled=true;
        try{await request("/actions/workflows/kahani-series.yml/dispatches",{ref:"main",inputs:{idea:"",katha:key,test:false}});
          info.textContent="अनुरोध स्वीकार हुआ: "+name+"। लगभग 30–45 मिनट में तीनों भाग तैयार होंगे; फिर ↻ दबाएँ।";
        }catch(e){problem(info,e);}finally{b.disabled=false;}
      });
      kathas.append(b);
    }
    const kl=el("div","","field");kl.append(el("p","⚔️ देव-असुर कथाएँ (पुराण पर आधारित, युद्ध के सिनेमाई दृश्य और ढोल-नगाड़े)","small"),kathas);
    // 🎞️ 10 minute episode (studio/episode.py, kahani-episode.yml): a 16:9 long video in five chapters + three Shorts
    const episode=button("🎞️ 10 मिनट एपिसोड (+3 Shorts)",async()=>{
      if(!token()){info.textContent="पहले GitHub token जोड़ें।";return;}
      if(want().length<3){info.textContent="एपिसोड का विचार लिखें या ऊपर से चुनें।";return;}
      episode.disabled=true;
      try{await request("/actions/workflows/kahani-episode.yml/dispatches",{ref:"main",inputs:{idea:want(),katha:"",gpu:true}});
        info.textContent="अनुरोध स्वीकार हुआ। लगभग 30–40 मिनट में 10 मिनट का एपिसोड और 3 Shorts तैयार होंगे; फिर ↻ दबाएँ।";
      }catch(e){problem(info,e);}finally{episode.disabled=false;}
    });
    const check=async()=>{
      info.textContent="जाँच रहे हैं…";
      try{
        const releases=await request("/releases?per_page=50");
        const found=(Array.isArray(releases)?releases:[]).filter(r=>!r.draft&&String(r.name||"").startsWith("sanatan: कहानी ")||String(r.name||"").startsWith("sanatan: एपिसोड ")).slice(0,3);
        const runs=await request("/actions/workflows/kahani-series.yml/runs?per_page=10");
        const eps=await request("/actions/workflows/kahani-episode.yml/runs?per_page=10").catch(()=>({}));
        const busy=[...(runs.workflow_runs||[]),...(eps.workflow_runs||[])].filter(x=>x.status!=="completed").length;
        info.replaceChildren(el("p",busy?"⏳ "+busy+" कहानी अभी बन रही है।":"","small"));
        if(!found.length){info.append(el("p","अभी कोई कहानी नहीं बनी।","small"));return;}
        for(const r of found){
          info.append(el("p","✅ "+r.name.replace("sanatan: ",""),"small"));
          for(const a of (r.assets||[]).filter(a=>a.name.endsWith(".mp4")&&safeAsset(a.browser_download_url))){
            const row=el("div","","row");
            row.append(button("▶ "+a.name,()=>{const v=el("video");v.controls=true;v.playsInline=true;v.style.width="100%";v.src=a.browser_download_url;const old=info.querySelector("video");if(old)old.remove();info.append(v);}),
                       button("⬇ डाउनलोड",()=>openLink(a.browser_download_url)));
            info.append(row);
          }
        }
      }catch(e){problem(info,e);}
    };
    card.append(il,ideas,make,episode,kl," ",button("↻ स्थिति",check),info);
    return card;
  }
  function render(channel){
    const b=BRANDS[channel]; if(!b)return;
    const root=el("div","","wrap");
    const heading=el("h2",b.icon+" "+b.name);root.append(heading,el("p",b.sub,"muted"));
    if(channel==="sanatan") root.append(festivalCard(),rashifalCard());
    if(channel==="makeover"){
      const join=el("div","","card");
      join.append(el("h3","🎬 Magic Makeover — Google Flow"),el("p","पाँच 8 सेकंड की MP4 जोड़ें, कट के दोनों फ्रेम देखें और पूरी वीडियो डाउनलोड करें। यह एडिटर Chrome में चलता है; क्लिप फोन से बाहर नहीं जातीं।","muted small"));
      const launch=button("Import Videos → Download MP4",()=>openLink("https://sunny1991-co.github.io/Ai--assistant-/makeover-join.html"));
      launch.classList.add("primary");
      join.append(button("Open Google Flow",()=>openLink("https://labs.google/fx/tools/flow")),launch,
        el("p","हिंदी आवाज़, कैप्शन और संगीत चाहिए? वही 5 क्लिप नीचे “🎙️ हिंदी आवाज़ वाली वीडियो” में भेजिए।","muted small"));
      root.append(join);
      const legacy=el("details"),summary=el("summary","🎙️ हिंदी आवाज़ वाली वीडियो — वही 5 क्लिप (GitHub upload)");
      legacy.append(summary,el("p","सावधानी: यहाँ भेजी क्लिप और बनी वीडियो सार्वजनिक GitHub पर जा सकती हैं। निजी सामग्री यहाँ न भेजें।","muted small"),clipsCard());
      root.append(legacy);
    }
    if(channel==="sanatan"){
      const seriesCard=el("div","","card");
      seriesCard.append(el("h3","📖 दैनिक कथा सीरीज़"),el("p","रोज लगभग 10 मिनट। कहानी पिछले पूर्ण भाग से आगे बढ़ेगी। सुबह 7 बजे भारतीय समय पर श्रीराम कथा निर्धारित है; श्रीकृष्ण कथा का क्रम अलग है।","muted small"));
      const series=el("select");
      for(const [value,label] of [["ram","श्रीराम कथा — रामचरितमानस"],["krishna","श्रीकृष्ण कथा — श्रीमद्भागवत"]]){
        const option=el("option",label);option.value=value;series.append(option);
      }
      const label=el("label","कथा चुनें","field");label.append(series);seriesCard.append(label);
      const msg=el("p","","small");
      const next=button("अगला भाग बनाओ",async()=>{
        if(!token()){msg.textContent="पहले GitHub token जोड़ें।";return;}
        next.disabled=true;
        try{await request("/actions/workflows/daily-katha.yml/dispatches",{ref:"main",inputs:{series:series.value}});
          msg.textContent="अनुरोध स्वीकार हुआ। आज का भाग पूरा है तो नया भाग नहीं बनेगा।";
        }catch(e){msg.textContent=e.message;}finally{next.disabled=false;}
      });
      next.classList.add("primary");
      seriesCard.append(next,button("निर्माण स्थिति",()=>openLink("https://github.com/"+REPOSITORY+"/actions/workflows/daily-katha.yml")),msg);
      root.append(seriesCard,kahaniCard());
    }
    const form=el("div","","card");
    form.append(el("h3","नया वीडियो"),el("p","एक विषय से हिंदी Short और लंबा वीडियो। AI दृश्य हैं, प्रकाशित करने से पहले जाँचें।","muted small"));
    if(channel==="makeover") form.append(el("p","पहले पुरानी चीज़, फिर काम कैसे हुआ (हर कदम), आखिर में नया रूप। कैमरा पीछे से, पूरी स्क्रीन पर, धीरे-धीरे घूमता हुआ। कमरा, घर बाहर से, किचन, गार्डन, बाइक, कपड़े — कुछ भी।","muted small"));
    const topic=el("input");topic.maxLength=180;topic.placeholder="अपना विषय लिखें";
    const label=el("label","वीडियो का विषय","field");label.append(topic);form.append(label);
    const options=el("div","","row");
    const chosenCategory=channel==="makeover"?lifestylePicker(form,topic):()=>"";
    if(channel!=="makeover"){b.topics.forEach(t=>options.append(button(t,()=>{topic.value=t;})));form.append(options);}
    topic.oninput=()=>{delete topic.dataset.lifestyleCategory;};
    const mode=el("select");
    for(const [value,label] of [["short","पहले सिर्फ Short (कम API खर्च)"],["both","Short + Long"]]){const option=el("option",label);option.value=value;mode.append(option);}
    if(channel==="sanatan") options.append(button("आज की 12 राशियाँ",()=>{
      const day=new Intl.DateTimeFormat("en-CA",{timeZone:"Asia/Kolkata",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());
      const part=t=>day.find(x=>x.type===t).value;
      topic.value="दैनिक राशिफल "+[part("year"),part("month"),part("day")].join("-");
      mode.value="short";
    }));
    const modeLabel=el("label","वीडियो का प्रकार","field");modeLabel.append(mode);form.append(modeLabel);
    const status=el("p","","small");
    const create=button("🎬 वीडियो बनाओ",async()=>{
      const t=topic.value.trim();if(!t){status.textContent="पहले विषय लिखें।";return;}
      if(channel==="sanatan" && /^दैनिक राशिफल \d{4}-\d{2}-\d{2}$/.test(t) && mode.value!=="short"){status.textContent="दैनिक राशिफल के लिए Short चुनें।";return;}
      if(channel==="makeover" && !chosenCategory()){status.textContent="अपना विषय लिखने के साथ सही Lifestyle कैटेगरी भी चुनें।";return;}
      if(!token()){status.textContent="पहले Khoj Studio में अपना GitHub token जोड़ें; यह सिर्फ साझा authentication है।";return;}
      create.disabled=true;status.textContent="GitHub को अनुरोध भेज रहे हैं…";
      try{await request("/actions/workflows/independent-studios.yml/dispatches",{ref:"main",inputs:{channel,topic:t,which:mode.value,category:chosenCategory() || ""}});
        status.textContent="अनुरोध स्वीकार हुआ। नीचे स्थिति Refresh करें। वीडियो तैयार होने की पुष्टि अभी नहीं हुई है।";
      }catch(e){status.textContent=e.message;}finally{create.disabled=false;}
    });create.classList.add("primary");
    form.append(create,status,el("p","GitHub पर वीडियो पैकेज सार्वजनिक होगा; YouTube पर स्वतः अपलोड नहीं होगा। मौजूदा AI सेवाओं की quota साझा है। API सीमा खत्म होने पर उसी रन को रीसेट के बाद दोबारा चलाएँ।","muted small"));
    const jobs=el("div","","card"), gallery=el("div","","card");
    const update=async()=>{
      jobs.replaceChildren(el("h3","वीडियो की स्थिति"),el("p","जाँच रहे हैं…","muted small"));
      gallery.replaceChildren(el("h3","मेरी वीडियो गैलरी"),el("p","जाँच रहे हैं…","muted small"));
      try{
        const r=await request("/actions/workflows/independent-studios.yml/runs?per_page=50");
        jobs.replaceChildren(el("h3","वीडियो की स्थिति"));
        const runs=(r.workflow_runs||[]).filter(x=>String(x.display_title||"").startsWith(channel+" · "));
        if(!runs.length)jobs.append(el("p","इस स्टूडियो का कोई काम नहीं मिला।","muted"));
        const states={queued:"कतार में",in_progress:"बन रहा है",completed:"पूरा",success:"तैयार",failure:"रुका — विवरण देखें",cancelled:"रद्द",timed_out:"समय सीमा पूरी"};
        runs.slice(0,8).forEach(x=>{
          const item=el("div","","card");
          item.append(el("p",x.display_title+" — "+(states[x.conclusion||x.status]||x.conclusion||x.status),"small"));
          if(Number.isSafeInteger(x.id)&&x.id>0){
            const controls=el("div","","row");
            controls.append(button("विवरण देखें",()=>openLink("https://github.com/"+REPOSITORY+"/actions/runs/"+x.id)));
            if(token()&&["failure","timed_out"].includes(x.conclusion)){
              const retry=button("दोबारा प्रयास",async()=>{
                if(!confirm("यदि API की दैनिक सीमा खत्म है, तो उसके रीसेट होने के बाद ही दोबारा प्रयास करें। अभी चलाएँ?"))return;
                retry.disabled=true;
                try{await request("/actions/runs/"+x.id+"/rerun-failed-jobs",{});toast("दोबारा प्रयास भेज दिया");await update();}
                catch(e){toast(e.message);retry.disabled=false;}
              });
              controls.append(retry);
            }
            item.append(controls);
          }
          jobs.append(item);
        });
      }catch(e){const p=el("p","","small");problem(p,e);jobs.replaceChildren(el("h3","वीडियो की स्थिति"),p);}
      try{
        const r=await request("/releases?per_page=50");
        gallery.replaceChildren(el("h3","मेरी वीडियो गैलरी"));
        const releases=(Array.isArray(r)?r:[]).filter(x=>String(x.tag_name||"").startsWith(channel+"-")&&!x.draft);
        if(channel==="makeover") gallery.append(el("p","पुरानी वीडियो में नक्शा या पुरानी आवाज हो सकती है। नए संस्करण की गुणवत्ता जाँचकर ही प्रकाशित करें।","muted small"));
        if(channel==="sanatan") gallery.append(el("p","कथा सीरीज़ के भाग क्रमांक शीर्षक में हैं। पुराने भाग GitHub Releases में देखें।","muted small"),button("सभी पुराने भाग",()=>openLink("https://github.com/"+REPOSITORY+"/releases")));
        if(!releases.length)gallery.append(el("p","अभी तैयार वीडियो नहीं मिले।","muted"));
        for(const release of releases){
          const card=el("div","","card");card.append(el("h3",release.name||release.tag_name));
          const assets=(release.assets||[]).filter(a=>safeAsset(a.browser_download_url));
          const thumb=assets.find(a=>a.name==="thumbnail.jpg");
          if(thumb){const img=el("img");img.src=thumb.browser_download_url;img.alt="वीडियो थंबनेल";img.loading="lazy";img.style.cssText="width:100%;border-radius:10px";card.append(img);}
          for(const a of assets){
            const url=a.browser_download_url;
            const row=el("div","","row");
            row.append(button("⬇ "+a.name,()=>openLink(url)));
            if(a.name.endsWith(".mp4"))row.append(button("▶ चलाएँ",()=>{
              const prev=card.querySelector("video");if(prev)prev.remove();
              const player=el("video");player.controls=true;player.playsInline=true;player.preload="metadata";player.style.width="100%";player.src=url;
              player.onerror=()=>{player.replaceWith(el("p","यहाँ नहीं चला। डाउनलोड करके फोन के MP4 player में खोलें।","small"));};
              card.append(player);
            }));
            row.append(button("Share link",async()=>{try{if(navigator.share)await navigator.share({title:a.name,url});else if(navigator.clipboard)await navigator.clipboard.writeText(url);else openLink(url);}catch(e){toast("Share नहीं हुआ");}}));card.append(row);
          }
          const del=button("🗑 हटाएँ",async()=>{
            if(!token()){toast("Settings में GitHub token डालें");return;}
            if(!confirm("“"+(release.name||release.tag_name)+"” हमेशा के लिए हट जाएगी। पक्का?"))return;
            del.disabled=true;
            try{await removeRelease(release);toast("✅ हटा दी");update();}
            catch(e){del.disabled=false;toast("❌ "+e.message,5000);}
          });
          card.append(del);
          gallery.append(card);
        }
      }catch(e){gallery.replaceChildren(el("h3","मेरी वीडियो गैलरी"),el("p",e.message,"small"));}
    };
    root.append(form,button("↻ Refresh",update),jobs,gallery,
      ChannelKeys.card(channel==="sanatan"?"_SANATAN":"_MAKEOVER", channel==="sanatan"?"👩 पत्नी का चैनल: कथा + भजन/आरती":"🏡 नया रूप"));
    // owner (15 Dec): one channel per kind of video, each run by its own person with their own keys
    if(channel==="sanatan") root.append(ChannelKeys.card("_PARV","🪔 पर्व"),ChannelKeys.card("_KAHANI","📖 कहानी"));
    $("#view").replaceChildren(root);update();
  }
  return {render};
})();