// 🎬 Khoj Studio: "सच समझो" videos with Khoji. The heavy work (AI script, pictures, voice, video)
// runs on GitHub Actions in this repo (studio/); this screen starts it, shows the script, and gives the downloads.
// Uses the owner's own GitHub token (kept only on this device).
"use strict";
const Khoj = (() => {
  const R = "sunny1991-co/Ai--assistant-", API = "https://api.github.com/repos/" + R;
  const tok = () => S.get("ghToken", "");
  const MOOD = { "सामान्य": "🙂", "खुश": "😄", "हँसी": "😂", "दुख": "😢", "गुस्सा": "😠", "हैरानी": "😲", "शर्म": "☺️" };
  let timer = 0;

  async function gh(method, path, body) {
    const url = path.startsWith("http") ? path : API + path;
    const headers = { Authorization: "Bearer " + tok(), Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" };
    if (body) headers["Content-Type"] = "application/json";
    let status, text;
    try {
      const r = await fetch(url, { method, headers, body: body ? JSON.stringify(body) : undefined, cache: "no-store" });
      status = r.status; text = await r.text();
    } catch (e) {
      if (!IS_APP) throw new Error("Internet / GitHub tak nahi pahunch paye");
      const r = await nativeCall("http", method, url, JSON.stringify(headers), body ? JSON.stringify(body) : "");
      status = r.status; text = r.text || "";
    }
    let j = null; try { j = text ? JSON.parse(text) : null; } catch (e) { /* not JSON */ }
    if (status >= 400) {
      const m = (j && j.message) || "HTTP " + status;
      const e = new Error(status === 401 ? "GitHub token galat ya purana hai — naya token lagao" : status === 403 ? "Token ko is kaam ki permission nahi (" + m + ")" : status === 404 ? "Nahi mila (" + m + ")" : m);
      e.status = status; throw e;
    }
    return j;
  }
  const b64dec = s => decodeURIComponent(escape(atob(String(s).replace(/\s/g, ""))));
  const b64enc = s => btoa(unescape(encodeURIComponent(s)));
  const ago = iso => { const m = Math.round((Date.now() - new Date(iso)) / 60000); return m < 1 ? "abhi" : m < 60 ? m + " min" : Math.round(m / 60) + " ghante"; };

  function render() {
    clearTimeout(timer);
    const has = !!tok();
    $("#view").innerHTML = `<div class="wrap"><h2 style="margin:6px 0">🎬 Khoj Studio</h2>
      <p class="muted small">Kheti, business, khaana, itihaas ya rozmarra ki koi khoj likho. Script ki jaanch ke baad Hindi aur English mein Short aur lambi video banengi. Phone par har version alag download karein.</p>
      <div id="freeAarti" class="card"></div>
      <div class="card"><h3>🔗 GitHub se jodna ${has ? "✅" : "(ek baar)"}</h3>
        ${has ? "" : `<ol class="small">
          <li>Neeche button se GitHub kholo (login) → <b>Generate new token</b>.</li>
          <li>Naam: <b>Sahayak Khoj</b> · Expiration: <b>Custom → 1 saal</b>.</li>
          <li>Repository access: <b>Only select repositories → Ai--assistant-</b>.</li>
          <li>Permissions → Repository: <b>Actions</b>, <b>Contents</b>, <b>Secrets</b> — teeno <b>Read and write</b>.</li>
          <li><b>Generate token</b> → copy → neeche paste.</li></ol>
          <button class="btn" id="kgo">🌐 GitHub token page kholo</button>`}
        <label class="field">GitHub token<input id="ktok" type="password" autocomplete="off" placeholder="${has ? "✅ laga hua (badalna ho to naya paste karo)" : "github_pat_…"}"></label>
        <button class="btn primary" id="ksave">💾 Save + check</button> <span id="kmsg" class="small"></span>
        <p class="muted small">Token sirf is phone mein rehta hai. Kisi ko mat bhejna.</p></div>
      <div id="kbody">${has ? '<p class="muted">⏳ Load ho raha hai…</p>' : ""}</div></div>`;
    FreeAarti.mount($("#freeAarti"));
    const g = $("#kgo"); if (g) g.onclick = () => openLink("https://github.com/settings/personal-access-tokens/new");
    $("#ksave").onclick = async () => {
      const t = $("#ktok").value.trim();
      if (t) S.set("ghToken", t);
      if (!tok()) { toast("Token paste karo"); return; }
      $("#kmsg").textContent = "⏳ Check…";
      try { await gh("GET", ""); render(); toast("✅ GitHub juda"); } catch (e) { $("#kmsg").textContent = "❌ " + e.message; }
    };
    if (has) body();
  }

  const DISCOVERY = {
    all:["interesting science facts India","India discoveries technology","India agriculture inventions"],
    gold:["भारत में सोने के भंडार","gold exploration India geology","सोने की खान भारत"],
    science:["science experiments everyday life","अनोखे विज्ञान के तथ्य"],
    farming:["नई कृषि तकनीक भारत","खेती से बाजार तक"],
    business:["भारत में चीजें कैसे बनती हैं","small business manufacturing process India"],
    transport:["भारतीय रेल तकनीक","अनोखी गाड़ियों की तकनीक"],
    nature:["भारत के प्राकृतिक रहस्य","interesting geology India"],
    cyber:["ऑनलाइन ठगी से बचाव","नई साइबर सुरक्षा जानकारी"],
    history:["भारत की ऐतिहासिक खोज","भारतीय प्राचीन विज्ञान"]
  };
  function bindDiscovery(){
    const category=$("#kcategory"),query=$("#ksearch"),out=$("#kideas"),status=$("#ksearchmsg");
    const search=$("#kfind"),live=$("#klive");
    function show(items,liveFeed){
      out.replaceChildren();
      for(const item of items){
        const row=document.createElement("div");row.className="list-item";row.style.display="block";
        const title=document.createElement("b");title.textContent=item.q;row.append(title);
        const meta=document.createElement("p");meta.className="muted small";meta.textContent=liveFeed?("Google Trends India"+(item.date?" · "+item.date:"")):("Search suggestion · "+item.where);row.append(meta);
        const pick=document.createElement("button");pick.className="btn primary";pick.type="button";pick.textContent="इस विषय को चुनें";
        pick.onclick=()=>{$("#ktopic").value=item.q;$("#ktopic").scrollIntoView({block:"center"});toast("विषय चुना गया। अब वीडियो या स्क्रिप्ट बनाएं।");};
        const verify=document.createElement("button");verify.className="btn";verify.type="button";verify.textContent="स्रोत खोजें";verify.onclick=()=>openLink("https://www.google.com/search?q="+encodeURIComponent(item.q+" India reliable sources"));
        row.append(pick,verify);out.append(row);
      }
      if(!items.length)status.textContent="कोई लाइव परिणाम नहीं मिला। नीचे बाहरी खोज या अपना विषय इस्तेमाल करें।";
    }
    const run=async liveFeed=>{
      search.disabled=live.disabled=true;out.replaceChildren();status.textContent="खोज रहे हैं…";
      try{
        const q=query.value.trim();
        const items=liveFeed?await Trends.indiaTrending():await Trends.discovery(q?[q]:DISCOVERY[category.value]);
        status.textContent=liveFeed?"आज की सामान्य भारतीय ट्रेंड सूची — केवल उपयुक्त, तथ्यात्मक विषय चुनें।":"Google/YouTube के सुझाव — ये search-volume या वायरल होने की गारंटी नहीं हैं।";
        show(items,liveFeed);
      }catch(e){status.textContent="लाइव खोज उपलब्ध नहीं है। बाहरी Google Trends या YouTube खोज खोलें।";}
      finally{search.disabled=live.disabled=false;}
    };
    search.onclick=()=>run(false);live.onclick=()=>run(true);
    $("#ktrendslink").onclick=()=>openLink("https://trends.google.com/trending?geo=IN");
    $("#kyoutube").onclick=()=>openLink("https://www.youtube.com/results?search_query="+encodeURIComponent(query.value.trim()||DISCOVERY[category.value][0]));
    $("#kusecustom").onclick=()=>{const q=query.value.trim();if(!q){toast("पहले खोज में विषय लिखें");return;}$("#ktopic").value=q;$("#ktopic").scrollIntoView({block:"center"});};
  }

  async function body() {
    const box = $("#kbody"); if (!box) return;
    box.innerHTML = `
      <div class="card"><h3>🔋 आज की free limit</h3><p class="muted small">हर घंटे अपने आप जाँच होती है: कौन-सी free सेवा आज बची है, और GitHub ने जो रन छोड़ दिया, वो खुद शुरू हुआ या नहीं।</p><div id="klimits" class="small">⏳…</div></div>
      <div class="card"><h3>🗓️ आज की सच समझो वीडियो</h3><p class="muted small">हर शाम लोग YouTube पर जो सबसे ज़्यादा खोज रहे हैं, उसमें से चैनल के लायक विषय चुनकर वीडियो अपने आप बनती है (रोज़ Short, सोमवार और गुरुवार को लंबी भी)। पसंद न आए तो 🗑 से हटा दें।</p><div id="kdaily" class="small">⏳…</div></div>
      <div class="card"><h3>🔎 खोजी — आज का विषय खोजें</h3>
        <label class="field">कैटेगरी<select id="kcategory"><option value="all">सभी खोज / नई तकनीक</option><option value="gold">सोना, खनिज और भूविज्ञान</option><option value="science">विज्ञान</option><option value="farming">खेती</option><option value="business">बिजनेस और उत्पादन</option><option value="transport">परिवहन</option><option value="nature">प्रकृति और रहस्य</option><option value="cyber">साइबर जागरूकता</option><option value="history">इतिहास</option></select></label>
        <label class="field">अपना विषय खोजें<input id="ksearch" maxlength="160" placeholder="जैसे भारत में सोने के भंडार"></label>
        <div class="row"><button class="btn primary" id="kfind">🔎 विषय खोजें</button><button class="btn" id="klive">🔥 भारत में अभी ट्रेंडिंग</button><button class="btn" id="kusecustom">अपना विषय चुनें</button></div>
        <div class="row"><button class="btn" id="ktrendslink">Google Trends</button><button class="btn" id="kyoutube">YouTube Search</button></div>
        <p id="ksearchmsg" class="muted small" role="status">लाइव सुझाव के लिए अलग paid API या YouTube key नहीं चाहिए।</p><div id="kideas"></div>
      </div>
      <div class="card"><h3>✍️ चुना हुआ विषय</h3>
        <label class="field">Vishay<input id="ktopic" maxlength="180" placeholder="Jaise: khet ka aaloo chips ke packet tak kaise pahunchta hai?"></label>
        <p class="muted small">Ek dikhne wala suraag ho to Short ka lakshya 25–35 second hai. Kai kadam hon to 45–55 second. Lambi video ka thumbnail chunne ke liye script mein मुखचित्र-दृश्य ka scene number badal sakte hain.</p>
        <label class="field">बनाने का तरीका<select id="kauto"><option value="auto">स्क्रिप्ट + जाँच + वीडियो अपने आप</option><option value="review">पहले केवल स्क्रिप्ट, फिर मैं वीडियो बनाऊँगा</option></select></label><button class="btn primary" id="kscript">🎬 चुने हुए विषय से बनाओ</button>
        <p class="muted small">एक स्क्रिप्ट से चार वीडियो बनेंगे — हिंदी Short और लंबी, English Short और लंबी।</p></div>
      <div class="card"><h3>🪔 Paid AI aarti</h3><label class="field">Kis devta ki aarti?<input id="kdeity" maxlength="120" placeholder="Jaise: Ganesh ji"></label><p class="small">AI Hindi bol, gaayan aur mandir ki jhanki banayega. Gemini music API ka paid access chahiye.</p><button class="btn primary" id="kaarti">🪔 Aarti video banao</button></div>
      <div class="card"><h3>⏳ Kaam chal raha hai</h3><div id="kruns" class="small">⏳…</div></div>
      <div class="card"><h3>📚 Mere vishay</h3><div id="ktopics" class="small">⏳…</div></div>
      <div id="kkeys"></div>`;
    bindDiscovery();
    $("#kaarti").onclick = async e => {
      const button = e.currentTarget;
      const deity = $("#kdeity").value.trim();
      if (!deity) { toast("Devta ka naam likho"); return; }
      button.disabled = true;
      try {
        await gh("POST", "/actions/workflows/khoj-aarti.yml/dispatches", { ref: "main", inputs: { deity } });
        $("#kdeity").value = ""; toast("🪔 Aarti ban rahi hai…"); setTimeout(runs, 4000);
      } catch (err) { toast("❌ " + err.message, 5000); }
      finally { button.disabled = false; }
    };
    $("#kscript").onclick = async () => {
      const t = $("#ktopic").value.trim(); if (!t || t.length>180) { toast("1–180 अक्षरों का विषय चुनें"); return; }
      const b=$("#kscript"),auto=$("#kauto").value==="auto";b.disabled=true;
      try {
        await gh("POST", "/actions/workflows/khoj-script.yml/dispatches", { ref: "main", inputs: { topic: t, auto_video:auto?"true":"false" } });
        toast(auto?"🎬 स्क्रिप्ट और जाँच के बाद वीडियो का अनुरोध":"✍️ पहले स्क्रिप्ट का अनुरोध भेजा गया"); setTimeout(runs, 4000);
      } catch (e) { toast("❌ " + e.message, 5000); }
      finally{b.disabled=false;}
    };
    runs(); topics(); daily(); freeLimits();
    { const kc = ChannelKeys.card("_KHOJ", "🔍 सच समझो"); $("#kkeys").replaceWith(kc); kc.after(YouTubeConnect.card("KHOJI")); }
  }

  async function runs() {
    clearTimeout(timer);
    const el = $("#kruns"); if (!el) return;
    try {
      const j = await gh("GET", "/actions/runs?per_page=12");
      const list = (j.workflow_runs || []).filter(r => /^Khoj/.test(r.name || "")).slice(0, 6);
      if (!list.length) { el.innerHTML = '<span class="muted">Abhi kuch nahi chal raha.</span>'; return; }
      const rows = await Promise.all(list.map(async r => {
        let step = "";
        if (r.status !== "completed") {
          try { const jb = await gh("GET", "/actions/runs/" + r.id + "/jobs"); const st = ((jb.jobs || [])[0] || {}).steps || []; const cur = st.find(s => s.status === "in_progress"); step = cur ? cur.name : ""; } catch (e) { /* ignore */ }
        }
        const icon = r.status !== "completed" ? "⏳" : r.conclusion === "success" ? "✅" : r.conclusion === "cancelled" ? "⏹️" : "❌";
        const title = r.display_title && r.display_title !== r.name ? r.display_title : r.name;
        return `<div class="list-item" style="display:block"><div class="row" style="justify-content:space-between;flex-wrap:nowrap"><span>${icon} <b>${esc(title)}</b> · ${ago(r.created_at)} pehle</span><button class="btn" data-rdel="${r.id}" data-busy="${r.status !== "completed" ? 1 : 0}" title="Hatao" aria-label="Hatao">✖</button></div>${step ? `<br><span class="muted">abhi: ${esc(step)}</span>` : ""}
          ${r.conclusion === "success" && r.path?.endsWith("/khoj-aarti.yml") ? `<br><button class="btn" data-run="https://github.com/${R}/releases/download/aarti-${r.id}/aarti.mp4">🪔 Aarti MP4</button>` : ""}
          ${r.conclusion === "failure" ? `<br><button class="btn" data-run="${esc(r.html_url)}">Kya galat hua? dekho</button>` : ""}</div>`;
      }));
      el.innerHTML = rows.join("");
      $$("[data-run]", el).forEach(b => b.onclick = () => openLink(b.dataset.run));
      $$("[data-rdel]", el).forEach(b => b.onclick = () => removeRun(b.dataset.rdel, b.dataset.busy === "1"));
      const busy = list.some(r => r.status !== "completed");
      const was = el.dataset.busy === "1"; el.dataset.busy = busy ? "1" : "0";
      if (was && !busy) topics();
      if (busy) timer = setTimeout(runs, 15000);
    } catch (e) { el.textContent = "❌ " + e.message; }
  }

  // ✖ on a job: a finished one is deleted from the list; a running one is stopped first, then deleted.
  function removeRun(id, busy) {
    openSheet(`<h3>✖ ${busy ? "Ye kaam rok kar hatao?" : "Ye kaam list se hatao?"}</h3>
      <p class="small">${busy ? "Chalta hua kaam rok diya jayega. Jo tasveerein ban chuki hain, wo save rehti hain." : "Sirf is list se hatega. Script aur videos (Mere vishay) par asar nahi."}</p>
      <div class="row"><button class="btn primary" id="krd" style="background:#c62828;border-color:#c62828">✖ Haan, hatao</button><button class="btn" id="kx">Nahi</button></div>`, root => {
      $("#kx", root).onclick = closeSheet;
      $("#krd", root).onclick = async () => {
        const b = $("#krd", root); b.disabled = true; b.textContent = busy ? "⏳ Rok rahe hain…" : "⏳ Hata rahe hain…";
        try {
          if (busy) {
            try { await gh("POST", "/actions/runs/" + id + "/cancel"); } catch (e) { if (e.status !== 409) throw e; }
            let done = false;
            for (let i = 0; i < 20 && !done; i++) {
              await new Promise(r => setTimeout(r, 3000));
              done = (await gh("GET", "/actions/runs/" + id)).status === "completed";
            }
            if (!done) { closeSheet(); toast("Rok diya — thodi der baad ✖ dobara dabao", 5000); runs(); return; }
          }
          await gh("DELETE", "/actions/runs/" + id);
          closeSheet(); toast("✅ Hata diya"); runs();
        } catch (e) { closeSheet(); toast("❌ " + e.message, 5000); }
      };
    });
  }

  async function topics() {
    const el = $("#ktopics"); if (!el) return;
    try {
      const j = await gh("GET", "/contents/studio/topics?ref=main");
      const dirs = (j || []).filter(x => x.type === "dir").map(x => x.name).reverse();
      if (!dirs.length) { el.innerHTML = '<span class="muted">Abhi koi vishay nahi.</span>'; return; }
      el.innerHTML = dirs.map(d => `<div class="list-item" style="display:block"><div class="row" style="justify-content:space-between"><b>${esc(d)}</b><button class="btn" data-a="del" data-s="${esc(d)}" title="Hatao" aria-label="Hatao">✖</button></div><div class="row" style="margin-top:6px">
        <button class="btn" data-a="read" data-s="${esc(d)}">📖 Script</button>
        <button class="btn" data-a="edit" data-s="${esc(d)}">✏️ स्क्रिप्ट बदलो</button>
        <button class="btn primary" data-a="make" data-s="${esc(d)}">🎬 Video banao</button>
        <button class="btn" data-a="get" data-s="${esc(d)}">⬇️ Download</button></div>
        <div class="kout row" style="margin-top:6px" data-o="${esc(d)}"></div></div>`).join("");
      $$("[data-a]", el).forEach(b => b.onclick = () => act(b.dataset.a, b.dataset.s));
    } catch (e) { el.textContent = e.status === 404 ? "Abhi koi vishay nahi." : "❌ " + e.message; }
  }

  // Owner (15 Dec): "free limit aur paid GPU ka sahi combination". studio/watchdog.py writes studio/status/limits.json
  // every hour from the notes each video run leaves (studio/limits.py).
  const LIMIT_INFO = {
    gemini: { name: "🎙️ पंडित जी की आवाज़ (Gemini)", reset: [13, 30] },
    cloudflare: { name: "🖼️ तस्वीरें (Cloudflare)", reset: [5, 30] },
    kaggle: { name: "🎞️ चलती वीडियो क्लिप (Kaggle GPU)" },
    huggingface: { name: "⚡ Hugging Face GPU", hours: 24 },
    modal: { name: "💳 Paid GPU (Modal)" },
    youtube: { name: "📺 YouTube private upload" }
  };
  const LIMIT_STATE = { ok: "✅ मिल रही है", "used-up": "⛔ आज की सीमा ख़त्म", late: "⏳ समय पर नहीं आई", failed: "✖ नहीं चली", spent: "💳 इस्तेमाल हुआ" };
  function lastReset(hm, now) {            // the latest daily reset (IST) before now
    const ist = new Date(now.getTime() + 330 * 60000);
    const r = Date.UTC(ist.getUTCFullYear(), ist.getUTCMonth(), ist.getUTCDate(), hm[0], hm[1]) - 330 * 60000;
    return new Date(r > now.getTime() ? r - 86400000 : r);
  }
  const istTime = d => new Date(d).toLocaleString("hi-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", day: "numeric", month: "short" });
  async function freeLimits() {
    const el = $("#klimits"); if (!el) return;
    let data;
    try { data = JSON.parse(b64dec((await gh("GET", "/contents/studio/status/limits.json?ref=main")).content)); }
    catch (e) {
      el.innerHTML = (e.status === 404 ? '<span class="muted">पहली जाँच अगले घंटे में होगी।</span>' : "❌ " + esc(e.message)) + '<hr><div id="kpaid">⏳…</div>';
      paidGpu(); return;
    }
    const now = new Date(), s = data.services || {};
    const rows = Object.keys(LIMIT_INFO).map(k => {
      const info = LIMIT_INFO[k], x = s[k];
      if (!x) return `<p><b>${info.name}</b><br><span class="muted">आज अभी इस्तेमाल नहीं हुई</span></p>`;
      let state = LIMIT_STATE[x.state] || esc(x.state);
      if (x.state === "used-up" && info.reset && new Date(x.at) < lastReset(info.reset, now)) state = "♻️ सीमा फिर से मिल गई";
      const when = info.reset ? ` · रोज़ ${info.reset[0]}:${String(info.reset[1]).padStart(2, "0")} बजे नई` : info.hours ? " · पहले इस्तेमाल के 24 घंटे बाद नई" : "";
      return `<p><b>${info.name}</b><br>${state}${x.detail ? " — " + esc(x.detail) : ""}<br><span class="muted">${istTime(x.at)} · ${esc(x.video || "")}${when}</span></p>`;
    });
    const log = (data.watchdog || []).map(w => `<p>⏰ ${istTime(w.at)}: ${esc(w.did)} खुद शुरू किया — ${esc(w.why)}</p>`);
    el.innerHTML = rows.join("") + (log.length ? `<hr>${log.join("")}` : '<p class="muted">आज GitHub ने कोई रन नहीं छोड़ा।</p>')
      + `<p class="muted">आख़िरी जाँच: ${esc(istTime(data.updated || now))}</p><hr><div id="kpaid">⏳…</div>`;
    paidGpu();
  }

  // Owner (15 Dec): paid GPU (Modal) at most ₹750 a month (₹250 kept as reserve), allowed once a month here,
  // stopped any time. studio/gpu_budget.py reads paid_gpu.json; the watchdog writes gpu_budget.json.
  const PAID_LIMIT = 750, PAID_NOTICE = 525, PAID_WARN = 675;   // 70 % and 90 % (master workflow)
  async function readJson(path) {
    try { const f = await gh("GET", `/contents/${path}?ref=main`); return { sha: f.sha, data: JSON.parse(b64dec(f.content)) }; }
    catch (e) { if (e.status === 404) return { sha: null, data: {} }; throw e; }
  }
  async function paidGpu() {
    const el = $("#kpaid"); if (!el) return;
    const month = new Date(Date.now() + 330 * 60000).toISOString().slice(0, 7);
    let sw, led;
    try { [sw, led] = await Promise.all([readJson("studio/status/paid_gpu.json"), readJson("studio/status/gpu_budget.json")]); }
    catch (e) { el.textContent = "❌ " + e.message; return; }
    const spent = led.data.month === month ? Number(led.data.spent_inr || 0) : 0;
    const today = led.data.month === month ? Number((led.data.days || {})[new Date(Date.now() + 330 * 60000).toISOString().slice(0, 10)] || 0) : 0;
    const on = sw.data.enabled !== false && sw.data.approved_month === month;
    el.innerHTML = `<p><b>💳 Paid GPU (Modal) — ${esc(month)}</b><br>इस महीने ₹${spent.toFixed(0)} / ₹${PAID_LIMIT} · आज ₹${today.toFixed(0)}
      ${spent >= PAID_WARN ? '<br><b>⚠️ 90% खर्च — अब केवल ज़रूरी hook क्लिप</b>' : spent >= PAID_NOTICE ? '<br><b>⚠️ 70% खर्च हो चुका</b>' : ""}<br>
      <span class="muted">${on ? "✅ इस महीने चालू: सिर्फ़ Short के पहले (hook) क्लिप पर, जब free GPU न बना पाए। रोज़ का हिस्सा बराबर बँटता है।" : "⏸ बंद — इस महीने की इजाज़त नहीं दी गई।"}</span></p>
      <div class="row">${on ? '<button class="btn" id="kpaidoff">⏸ Paid GPU बंद करें</button>'
        : `<button class="btn primary" id="kpaidon">✅ ${esc(month)} में ₹${PAID_LIMIT} तक इजाज़त दें</button>`}</div>`;
    const save = async (data, msg) => {
      const fresh = await readJson("studio/status/paid_gpu.json");
      await gh("PUT", "/contents/studio/status/paid_gpu.json", { message: msg + " (Sahayak)",
        content: btoa(unescape(encodeURIComponent(JSON.stringify(data, null, 1) + "\n"))), branch: "main", ...(fresh.sha ? { sha: fresh.sha } : {}) });
    };
    const on1 = $("#kpaidon"), off1 = $("#kpaidoff");
    if (on1) on1.onclick = async () => {
      if (!confirm(`${month} में paid GPU पर ज़्यादा से ज़्यादा ₹${PAID_LIMIT} खर्च हो सकते हैं (सिर्फ़ Short के hook क्लिप पर)। इजाज़त दें?`)) return;
      on1.disabled = true;
      try { await save({ enabled: true, approved_month: month, limit_inr: PAID_LIMIT }, `Paid GPU: allowed for ${month}`); toast("✅ इस महीने के लिए चालू"); paidGpu(); }
      catch (e) { on1.disabled = false; toast("❌ " + e.message, 5000); }
    };
    if (off1) off1.onclick = async () => {
      off1.disabled = true;
      try { await save({ enabled: false, approved_month: sw.data.approved_month || "", limit_inr: PAID_LIMIT }, "Paid GPU: stopped"); toast("⏸ Paid GPU बंद"); paidGpu(); }
      catch (e) { off1.disabled = false; toast("❌ " + e.message, 5000); }
    };
  }

  // Owner (14 Dec): fully automatic from what viewers search most; 🗑 deletes a video. khoj-daily.yml writes the evening's topic
  // into studio/topics/daily.json (state "waiting"); ✅ makes only the Short, ✖ drops it.
  async function daily() {
    const el = $("#kdaily"); if (!el) return;
    let f;
    try { f = await gh("GET", "/contents/studio/topics/daily.json?ref=main"); }
    catch (e) { el.innerHTML = e.status === 404 ? '<span class="muted">पहला विषय आज शाम आएगा।</span>' : "❌ " + esc(e.message); return; }
    let items = []; try { items = JSON.parse(b64dec(f.content)); } catch (e) { /* broken file: show nothing */ }
    const NAME = { waiting: "⏳ मंज़ूरी बाकी", approved: "🎬 बन रही है", made: "✅ बन गई", rejected: "✖ छोड़ा",
      failed: "✖ स्क्रिप्ट जाँच में फेल", deleted: "🗑 हटाई" };
    const recent = items.slice(-7).reverse();
    if (!recent.length) { el.innerHTML = '<span class="muted">पहला विषय आज शाम आएगा।</span>'; return; }
    el.innerHTML = recent.map(x => `<div class="list-item" style="display:block"><b>${esc(x.topic || x.slug)}</b>
      <p class="muted small">${esc(x.date || "")} · ${esc(x.category || "")} · ${x.which === "both" ? "Short + लंबी · " : ""}${NAME[x.state] || esc(x.state || "")}</p>
      ${x.demand ? `<p class="muted small">🔎 लोग खोज रहे हैं: ${esc(x.demand)}</p>` : ""}
      ${x.why ? `<p class="muted small">${esc(x.why)}</p>` : ""}
      <div class="row">${x.slug && x.state !== "deleted" ? `<button class="btn" data-d="read" data-s="${esc(x.slug)}">📖 Script</button>` : ""}
      ${x.state === "waiting" ? `<button class="btn" data-d="edit" data-s="${esc(x.slug)}">✏️ बदलो</button>
        <button class="btn primary" data-d="ok" data-s="${esc(x.slug)}">✅ मंज़ूर — Short बनाओ</button>
        <button class="btn" data-d="no" data-s="${esc(x.slug)}">✖ नामंज़ूर</button>` : ""}
      ${x.state === "made" ? `<button class="btn" data-d="get" data-s="${esc(x.slug)}">⬇️ Download</button>` : ""}
      ${x.slug && (x.state === "made" || x.state === "approved") ? `<button class="btn" data-d="del" data-s="${esc(x.slug)}">🗑 हटाएँ</button>` : ""}</div>
      <div class="kout row" style="margin-top:6px" data-o="${esc(x.slug)}"></div></div>`).join("");
    $$("[data-d]", el).forEach(b => b.onclick = async () => {
      const slug = b.dataset.s, a = b.dataset.d;
      if (a === "read" || a === "edit" || a === "get") { act(a, slug); return; }
      if (a === "del" && !confirm("यह वीडियो हमेशा के लिए हट जाएगी और यह विषय दोबारा नहीं बनेगा। पक्का?")) return;
      b.disabled = true;
      try {
        if (a === "del") {
          await removeVideo(slug); await setDaily(slug, "deleted");
          toast("✅ हटा दी"); daily(); return;
        }
        if (a === "ok") await gh("POST", "/actions/workflows/khoj-video.yml/dispatches", { ref: "main", inputs: { slug, which: "short" } });
        await setDaily(slug, a === "ok" ? "approved" : "rejected");
        toast(a === "ok" ? "🎬 Short बन रही है…" : "✖ यह विषय छोड़ दिया"); daily(); setTimeout(runs, 4000);
      } catch (e) { b.disabled = false; toast("❌ " + e.message, 5000); }
    });
  }

  async function setDaily(slug, state) {
    for (let i = 0; i < 3; i++) {
      const f = await gh("GET", "/contents/studio/topics/daily.json?ref=main");
      const items = JSON.parse(b64dec(f.content));
      items.forEach(x => { if (x.slug === slug) x.state = state; });
      try {
        await gh("PUT", "/contents/studio/topics/daily.json", { message: "Khoj daily: " + slug + " " + state + " (Sahayak)",
          content: b64enc(JSON.stringify(items, null, 1) + "\n"), sha: f.sha, branch: "main" });
        return;
      } catch (e) { if (e.status !== 409) throw e; }      // changed meanwhile: read again
    }
    throw new Error("सूची अभी बदल रही है, थोड़ी देर बाद फिर दबाएँ");
  }

  async function getScript(slug) {
    const f = await gh("GET", "/contents/studio/topics/" + encodeURIComponent(slug) + "/script.md?ref=main");
    return { text: b64dec(f.content), sha: f.sha };
  }

  function pretty(md) {
    let html = "", block = null, sec = "";
    const flush = () => { if (block) { html += `<div class="list-item" style="display:block">${block.join("<br>")}</div>`; block = null; } };
    for (const raw of md.split("\n")) {
      const l = raw.trim(); if (!l) continue;
      if (l.startsWith("### ")) { flush(); block = [`<b>${esc(sec)} ${esc(l.slice(4))}</b>`]; continue; }
      if (l.startsWith("## ")) { flush(); sec = /SHORT/.test(l) ? "Short" : /LONG/.test(l) ? "Lambi" : ""; html += `<h3>${esc(l.slice(3))}</h3>`; continue; }
      if (l.startsWith("# ")) { html += `<h3>${esc(l.slice(2))}</h3>`; continue; }
      const m = l.match(/^([^\s:]+)\s*:\s*(.*)$/);
      if (block && m) {
        const [, k, v] = m;
        if (k === "भाव") block[0] += " " + (MOOD[v] || "") + " <span class='muted'>" + esc(v) + "</span>";
        else if (k === "अंदाज़") block[0] += ` <span class="chip">${v === "शायरी" ? "🌹 शायरी" : "🎬 फ़िल्मी"}</span>`;
        else if (k === "बोल") block.push(esc(v).replace(/ \/ /g, "<br>"));
        else if (k === "चित्र") block.push(`<span class="muted">🖼 ${esc(v)}</span>`);
        else if (k === "बैज") block.push(`🏷 <b>${esc(v)}</b>`);
        else if (k === "कदम") block[0] += ` <span class="chip">${esc(v)}</span>`;
        continue;
      }
      if (!block) html += `<p>${esc(l)}</p>`;
    }
    flush();
    return html;
  }

  async function act(a, slug) {
    const out = $(`.kout[data-o="${slug}"]`);
    try {
      if (a === "read") {
        const { text } = await getScript(slug);
        openSheet(`<h3>📖 ${esc(slug)}</h3><div class="small">${pretty(text)}</div>
          <div class="row"><button class="btn" id="kx">Band karo</button></div>`, root => { $("#kx", root).onclick = closeSheet; });
      } else if (a === "edit") {
        openSheet(`<h3>✏️ स्क्रिप्ट बदलो</h3><p class="small">${esc(slug)}</p>
          <label class="field">बोल, भाव या चित्र की पंक्ति बदलें<textarea id="ked" rows="9" disabled></textarea></label>
          <p id="kstatus" class="small" role="status">स्क्रिप्ट खुल रही है…</p>
          <div class="row"><button class="btn primary" id="ksv" disabled>💾 सेव करें</button>
          <button class="btn" id="kretry" hidden>फिर खोलें</button><button class="btn" id="kx">बंद करें</button></div>`, root => {
          const editor = $("#ked", root), save = $("#ksv", root), status = $("#kstatus", root);
          const retry = $("#kretry", root), close = $("#kx", root);
          let sha;
          async function read() {
            retry.hidden = true;
            status.textContent = "स्क्रिप्ट खुल रही है…";
            try {
              const script = await getScript(slug);
              sha = script.sha;
              editor.value = script.text;
              editor.disabled = save.disabled = false;
              status.textContent = "";
            } catch (e) {
              status.textContent = "स्क्रिप्ट खुल नहीं सकी। " + e.message;
              retry.hidden = false;
            }
          }
          close.onclick = closeSheet;
          retry.onclick = read;
          save.onclick = async () => {
            if (!editor.value.trim()) { status.textContent = "पहले स्क्रिप्ट लिखें।"; return; }
            save.disabled = editor.disabled = true;
            status.textContent = "सेव हो रही है…";
            try {
              await gh("PUT", "/contents/studio/topics/" + encodeURIComponent(slug) + "/script.md", {
                message: "Khoj script edit (Sahayak): " + slug, content: b64enc(editor.value), sha, branch: "main"
              });
              if (root.isConnected) closeSheet();
              toast("✅ स्क्रिप्ट सेव हो गई");
            } catch (e) {
              status.textContent = e.status === 409 ? "दूसरी जगह से स्क्रिप्ट बदल गई है। अपना बदलाव कॉपी करके स्क्रिप्ट दोबारा खोलें।" : "सेव नहीं हुई। " + e.message;
              save.disabled = editor.disabled = false;
            }
          };
          read();
        });
      } else if (a === "make") {
        openSheet(`<h3>🎬 Video banao: ${esc(slug)}</h3>
          <label class="field">Kaun-si<select id="kw"><option value="both">Dono (Short + lambi)</option><option value="short">Sirf Short</option><option value="long">Sirf lambi</option></select></label>
          <p class="muted small">हर चुना हुआ फ़ॉर्मैट हिंदी और English दोनों में बनेगा। Tasveerein roz ki muft seema tak banti hain; seema khatam ho to bani tasveerein save rehti hain — agle din dobara dabao.</p>
          <div class="row"><button class="btn primary" id="kgo2">🎬 Shuru</button><button class="btn" id="kx">Band karo</button></div>`, root => {
          $("#kx", root).onclick = closeSheet;
          $("#kgo2", root).onclick = async () => {
            try {
              await gh("POST", "/actions/workflows/khoj-video.yml/dispatches", { ref: "main", inputs: { slug, which: $("#kw", root).value } });
              closeSheet(); toast("🎬 Hindi aur English videos ban rahi hain…"); setTimeout(runs, 4000);
            } catch (e) { toast("❌ " + e.message, 5000); }
          };
        });
      } else if (a === "del") {
        openSheet(`<h3>✖ Vishay hatao: ${esc(slug)}</h3>
          <p class="small">Is vishay ki <b>script, tasveerein aur bani hui videos</b> GitHub se hat jayengi. Ye wapas nahi aayega.</p>
          <div class="row"><button class="btn primary" id="kdel" style="background:#c62828;border-color:#c62828">✖ Haan, hatao</button><button class="btn" id="kx">Nahi</button></div>`, root => {
          $("#kx", root).onclick = closeSheet;
          $("#kdel", root).onclick = async () => {
            $("#kdel", root).disabled = true; $("#kdel", root).textContent = "⏳ Hata rahe hain…";
            try { await removeTopic(slug); closeSheet(); toast("✅ Hata diya: " + slug); topics(); }
            catch (e) { closeSheet(); toast("❌ " + e.message, 5000); }
          };
        });
      } else if (a === "get") {
        out.innerHTML = "⏳…";
        try {
          const rel = await gh("GET", "/releases/tags/khoj-" + encodeURIComponent(slug));
          const as = (rel.assets || []).sort((x, y) => x.name.localeCompare(y.name));
          const label = n => ({ "short.mp4": "📱 हिंदी Short", "long.mp4": "🎞️ हिंदी लंबी", "short-en.mp4": "📱 English Short", "long-en.mp4": "🎞️ English Long", "thumbnail.jpg": "🖼 Thumbnail", "youtube.txt": "📝 YouTube text" })[n] || n;
          out.innerHTML = as.length ? as.map(x => `<button class="btn" data-u="${esc(x.browser_download_url)}">${label(x.name)} <span class="muted">(${Math.max(1, Math.round(x.size / 1e6))} MB)</span></button>`).join(" ") : "Abhi file nahi.";
          $$("[data-u]", out).forEach(b => b.onclick = () => {
            if (b.dataset.u.endsWith("/thumbnail.jpg") && window.Native?.downloadKhojThumbnail?.(b.dataset.u)) {
              toast("Thumbnail download shuru. Downloads/Sahayak mein dekhein.");
            } else {
              openLink(b.dataset.u);
            }
          });
        } catch (e) { out.textContent = e.status === 404 ? "Abhi video nahi bani — pehle 🎬 Video banao." : "❌ " + e.message; }
      }
    } catch (e) { toast("❌ " + e.message, 5000); }
  }

  // Owner: "usme delete karne ka option bhi ho": the video's release and tag go; the script stays in the repo
  // (so the topic is never made again).
  async function removeVideo(slug) {
    try { const rel = await gh("GET", "/releases/tags/khoj-" + encodeURIComponent(slug)); await gh("DELETE", "/releases/" + rel.id); } catch (e) { if (e.status !== 404) throw e; }
    try { await gh("DELETE", "/git/refs/tags/khoj-" + encodeURIComponent(slug)); } catch (e) { if (e.status !== 404 && e.status !== 422) throw e; }
  }

  // Delete a topic folder in ONE commit (git trees API: sha null = delete), plus its release and tag.
  async function removeTopic(slug) {
    const ref = await gh("GET", "/git/ref/heads/main"), head = ref.object.sha;
    const commit = await gh("GET", "/git/commits/" + head);
    const tree = await gh("GET", "/git/trees/" + commit.tree.sha + "?recursive=1");
    if (tree.truncated) throw new Error("Repo bahut bada hai — GitHub par folder hatao");
    const pre = "studio/topics/" + slug + "/";
    const files = (tree.tree || []).filter(x => x.type === "blob" && x.path.startsWith(pre));
    if (files.length) {
      const nt = await gh("POST", "/git/trees", { base_tree: commit.tree.sha, tree: files.map(x => ({ path: x.path, mode: x.mode, type: "blob", sha: null })) });
      const nc = await gh("POST", "/git/commits", { message: "Khoj: remove topic " + slug + " (Sahayak)", tree: nt.sha, parents: [head] });
      await gh("PATCH", "/git/refs/heads/main", { sha: nc.sha });
    }
    try { const rel = await gh("GET", "/releases/tags/khoj-" + encodeURIComponent(slug)); await gh("DELETE", "/releases/" + rel.id); } catch (e) { if (e.status !== 404) throw e; }
    try { await gh("DELETE", "/git/refs/tags/khoj-" + encodeURIComponent(slug)); } catch (e) { if (e.status !== 404 && e.status !== 422) throw e; }
  }

  return { render };
})();
