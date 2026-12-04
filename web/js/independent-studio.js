// Independent video studios: no Khoji state, mascot or release tags.
"use strict";
const IndependentStudio = (() => {
  const REPOSITORY = "sunny1991-co/Ai--assistant-";
  const API = "https://api.github.com/repos/" + REPOSITORY;
  const BRANDS = {
    makeover: {icon:"🏡", name:"नया रूप", sub:"पुराना घर, नया अंदाज़", topics:["छोटे पुराने बेडरूम को आधुनिक और आरामदायक बनाना","पुराने कमरे का आधुनिक मेकओवर","छोटे किचन का नया डिजाइन","बालकनी का नया रूप","छोटे बेडरूम में ज्यादा जगह","पुराने घर की लाइटिंग","छत का गार्डन"]},
    sanatan: {icon:"🛕", name:"सनातन रहस्य", sub:"प्राचीन कथाएँ, अनसुने रहस्य", topics:["रामायण की संजीवनी बूटी की कथा","पंचमुखी हनुमान की कथा","शिव के तीसरे नेत्र की कथा","जगन्नाथ मंदिर की परंपराएँ","विष्णु के दस अवतार","संजीवनी की कथा","केदारनाथ मंदिर का इतिहास"]}
  };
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
    if (status < 200 || status >= 300) throw new Error("GitHub HTTP " + status + " — token, permission या internet जाँचें।");
    return raw ? JSON.parse(raw) : null;
  }
  const el=(tag,text,cls) => {const e=document.createElement(tag); if(text)e.textContent=text; if(cls)e.className=cls; return e;};
  function button(text,fn){const b=el("button",text,"btn"); b.type="button"; b.onclick=fn; return b;}
  function safeAsset(url){try{const u=new URL(url);return u.protocol==="https:" && u.hostname==="github.com" && u.pathname.toLowerCase().startsWith("/"+REPOSITORY.toLowerCase()+"/releases/download/");}catch(e){return false;}}
  function render(channel){
    const b=BRANDS[channel]; if(!b)return;
    const root=el("div","","wrap");
    const heading=el("h2",b.icon+" "+b.name);root.append(heading,el("p",b.sub,"muted"));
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
      root.append(seriesCard);
    }
    const form=el("div","","card");
    form.append(el("h3","नया वीडियो"),el("p","एक विषय से हिंदी Short और लंबा वीडियो। AI दृश्य हैं, प्रकाशित करने से पहले जाँचें।","muted small"));
    const topic=el("input");topic.maxLength=180;topic.placeholder="अपना विषय लिखें";
    const label=el("label","वीडियो का विषय","field");label.append(topic);form.append(label);
    const options=el("div","","row");
    b.topics.forEach(t=>options.append(button(t,()=>{topic.value=t;})));form.append(options);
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
      if(!token()){status.textContent="पहले Khoj Studio में अपना GitHub token जोड़ें; यह सिर्फ साझा authentication है।";return;}
      create.disabled=true;status.textContent="GitHub को अनुरोध भेज रहे हैं…";
      try{await request("/actions/workflows/independent-studios.yml/dispatches",{ref:"main",inputs:{channel,topic:t,which:mode.value}});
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
      }catch(e){jobs.replaceChildren(el("h3","वीडियो की स्थिति"),el("p",e.message,"small"));}
      try{
        const r=await request("/releases?per_page=50");
        gallery.replaceChildren(el("h3","मेरी वीडियो गैलरी"));
        const releases=(Array.isArray(r)?r:[]).filter(x=>String(x.tag_name||"").startsWith(channel+"-")&&!x.draft);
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
          gallery.append(card);
        }
      }catch(e){gallery.replaceChildren(el("h3","मेरी वीडियो गैलरी"),el("p",e.message,"small"));}
    };
    root.append(form,button("↻ Refresh",update),jobs,gallery);
    $("#view").replaceChildren(root);update();
  }
  return {render};
})();