// 🧠🔎🤖 Sahayak "super assistant": memory that records itself, search everywhere (Google, YouTube, Telegram,
// Instagram/Facebook/X public posts via Google, Reddit, News), agent mode (Gemini function calling) and deep research.
// The swing-trading (NSE) app is deliberately NOT connected here (owner's choice).
"use strict";

// ---------- 🧠 Memory ----------
const Mem = (() => {
  let dbp = null;
  const open = () => dbp || (dbp = new Promise((ok, no) => { try { const r = indexedDB.open("sahayak-mem", 1); r.onupgradeneeded = () => r.result.createObjectStore("m", { keyPath: "id" }); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); } catch (e) { no(e); } }));
  const tx = (mode, fn) => open().then(db => new Promise((ok, no) => { const t = db.transaction("m", mode), st = t.objectStore("m"), r = fn(st); t.oncomplete = () => ok(r && r.result); t.onerror = () => no(t.error); }));
  const all = () => tx("readonly", st => st.getAll()).then(a => (a || []).sort((x, y) => y.at - x.at)).catch(() => []);
  const put = it => tx("readwrite", st => st.put(it)).catch(() => {});
  const del = id => tx("readwrite", st => st.delete(id)).catch(() => {});
  const clear = () => tx("readwrite", st => st.clear()).catch(() => {});
  const KINDS = { fact: "📌 Baat", pasand: "❤️ Pasand", vyakti: "👤 Log", kaam: "✅ Kaam", ghatna: "📅 Ghatna", baat: "💬 Pichhli baat" };
  const words = t => new Set(String(t || "").toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, " ").split(/\s+/).filter(w => w.length > 1));
  const kw = (a, b) => { const A = words(a), B = words(b); if (!A.size || !B.size) return 0; let n = 0; A.forEach(w => { if (B.has(w)) n++; }); return n / Math.sqrt(A.size * B.size); };
  const cos = (a, b) => { let d = 0, x = 0, y = 0; for (let i = 0; i < a.length; i++) { d += a[i] * b[i]; x += a[i] * a[i]; y += b[i] * b[i]; } return d / (Math.sqrt(x * y) || 1); };
  async function add(text, kind, src) {
    text = String(text || "").trim().slice(0, 500); if (text.length < 4) return null;
    const items = await all(), dup = items.find(x => kw(x.text, text) > 0.82);
    if (dup) { dup.at = Date.now(); await put(dup); return dup; }
    let emb = null; try { [emb] = await G.embed([text]); } catch (e) { emb = null; }
    const it = { id: uid(), text, kind: KINDS[kind] ? kind : "fact", at: Date.now(), src: src || "chat", emb };
    await put(it); return it;
  }
  async function update(id, text) { const it = (await all()).find(x => x.id === id); if (!it) return; it.text = String(text).trim().slice(0, 500); it.at = Date.now(); try { [it.emb] = await G.embed([it.text]); } catch (e) { it.emb = null; } await put(it); }
  // the memories that fit this question (meaning search when embeddings work, words otherwise)
  async function recall(q, k) {
    const items = await all(); if (!items.length) return [];
    let qe = null; if (items.some(x => x.emb)) { try { [qe] = await G.embed([q || ""]); } catch (e) { qe = null; } }
    const scored = items.map(x => { const s = qe && x.emb && x.emb.length === qe.length ? cos(qe, x.emb) : kw(q, x.text) + 0.2; const boost = x.kind === "pasand" || x.kind === "vyakti" ? 0.06 : 0; return [x, s + boost + Math.max(0, 0.04 - (Date.now() - x.at) / 864e5 * 0.001)]; });
    const cut = qe ? 0.55 : 0.3;
    return scored.filter(([, s]) => s >= cut).sort((a, b) => b[1] - a[1]).slice(0, k || 8).map(([x]) => x);
  }
  // after an answer: keep what is worth remembering (skips small talk)
  async function extract(userText, reply) {
    if (!S.get("mem.auto", true) || String(userText || "").length < 8) return [];
    try {
      const r = await G.call([{ role: "user", parts: [{ text: `User ka sandesh:\n${String(userText).slice(0, 1500)}\n\nSahayak ka jawab (chhota):\n${String(reply || "").slice(0, 800)}\n\nIsme USER ke baare mein aage kaam aane wali PAKKI baatein nikaalo (naam, kaam, shehar, pasand-napasand, parivaar, chal rahe case/project, aane wali tareekh, lakshya). Aam gyaan, sawaal ya Sahayak ki salah mat likho. Kuch na ho to khaali list.\nSirf JSON: {"items":[{"text":"(ek chhota vakya, Hinglish)","kind":"fact|pasand|vyakti|kaam|ghatna"}]}` }] }],
        { system: "Tum ek yaaddaasht sahayak ho. Sirf valid JSON lautate ho.", json: true });
      const t = String(r.text || ""), j = JSON.parse(t.slice(t.indexOf("{"), t.lastIndexOf("}") + 1));
      const out = []; for (const x of (j.items || []).slice(0, 5)) { const it = await add(x.text, x.kind, "chat"); if (it) out.push(it); }
      return out;
    } catch (e) { return []; }
  }
  async function migrate() {
    const a = S.get("aboutMe", ""); if (!a || S.get("mem.migrated", false)) return;
    S.set("mem.migrated", true); for (const line of a.split(/\n+/).map(x => x.trim()).filter(Boolean).slice(0, 20)) await add(line, "pasand", "aboutMe");
  }
  const asText = list => list.length ? "\n\nTUMHE USER KE BAARE MEIN YE YAAD HAI (zaroorat ho to istemaal karo, zabardasti mat thoonso):\n" + list.map(x => "- " + x.text).join("\n") : "";
  return { all, add, update, del, clear, recall, extract, migrate, asText, KINDS };
})();

// ---------- 🔎 Search everywhere ----------
const Search = (() => {
  const SRC = { google: "🌐 Google", youtube: "▶️ YouTube", telegram: "✈️ Telegram", instagram: "📸 Instagram", facebook: "📘 Facebook", x: "𝕏 X", reddit: "👽 Reddit", news: "📰 News" };
  async function get(url, raw) {
    if (IS_APP) {
      const r = await nativeCall("http", "GET", url, JSON.stringify({ "User-Agent": "Mozilla/5.0 (Linux; Android 14) Sahayak", "Accept-Language": "hi-IN,en-IN;q=0.8" }), "");
      if (r.status !== 200) throw new Error("web " + r.status); return r.text;
    }
    try { const res = await fetch(url); if (res.ok) return res.text(); } catch (e) { /* CORS: use the reader */ }
    const res = await fetch("https://r.jina.ai/" + url, { headers: { "X-Return-Format": raw ? "html" : "html" } });
    if (!res.ok) throw new Error("web " + res.status); return res.text();
  }
  const dom = t => new DOMParser().parseFromString(t, "text/html");
  const clean = t => String(t || "").replace(/\s+/g, " ").trim();
  // DuckDuckGo HTML results (no AI call): used for site: searches
  async function ddg(q) {
    const d = dom(await get("https://html.duckduckgo.com/html/?q=" + encodeURIComponent(q)));
    return [...d.querySelectorAll(".result")].slice(0, 10).map(r => {
      const a = r.querySelector(".result__a"); if (!a) return null;
      let href = a.getAttribute("href") || ""; const m = href.match(/[?&]uddg=([^&]+)/); if (m) href = decodeURIComponent(m[1]); if (href.startsWith("//")) href = "https:" + href;
      return { title: clean(a.textContent), url: href, snippet: clean((r.querySelector(".result__snippet") || {}).textContent) };
    }).filter(x => x && /^https?:/.test(x.url));
  }
  async function google(q) {
    const r = await G.ask([{ role: "user", parts: [{ text: `Google par taaza jaankari dhundho: ${q}\nJo mila uske 5-8 sabse kaam ke nateeje chhote points mein likho (har point: kya likha hai, kab, kahan).` }] }],
      { system: "Tum ek search sahayak ho. Sirf search mein mili baatein likho, apni taraf se mat jodo.", web: true, query: q, onPart: () => {} });
    return { summary: r.text, items: (r.sources || []).map(s => ({ title: s.title, url: s.uri, snippet: "", source: "google" })) };
  }
  async function site(q, host, source) {
    let items = []; try { items = await ddg(`site:${host} ${q}`); } catch (e) { items = []; }
    items = items.filter(x => x.url.includes(host)).map(x => ({ ...x, source }));
    if (!items.length) { const g = await google(`${q} site:${host}`); return { summary: g.summary, items: g.items.map(x => ({ ...x, source })) }; }
    return { items };
  }
  async function youtube(q) {
    const yk = S.get("ytKey", ""); if (!yk) throw new Error("YouTube key nahi lagi (📊 Mera channel)");
    const base = "https://www.googleapis.com/youtube/v3/", fj = async u => { const t = IS_APP ? await get(u) : await (await fetch(u)).text(); return JSON.parse(t); };
    const s = await fj(base + "search?part=snippet&type=video&maxResults=8&regionCode=IN&relevanceLanguage=hi&q=" + encodeURIComponent(q) + "&key=" + yk);
    const ids = (s.items || []).map(x => x.id.videoId).filter(Boolean); if (!ids.length) return { items: [] };
    const v = await fj(base + "videos?part=snippet,statistics&id=" + ids.join(",") + "&key=" + yk);
    const items = (v.items || []).map(x => ({ title: x.snippet.title, url: "https://www.youtube.com/watch?v=" + x.id, snippet: `${x.snippet.channelTitle} · ${(+x.statistics.viewCount || 0).toLocaleString("en-IN")} views · ${String(x.snippet.publishedAt).slice(0, 10)} — ${clean(x.snippet.description).slice(0, 160)}`, source: "youtube", id: x.id }));
    for (const it of items.slice(0, 2)) { try { const c = typeof Trends !== "undefined" && Trends.topComments ? await Trends.topComments(it.id, 4) : []; if (c.length) it.snippet += " | Log keh rahe: " + c.map(x => `"${x.t.slice(0, 90)}"`).join(" · "); } catch (e) { /* comments off */ } }
    return { items };
  }
  // public Telegram channels: find them via search, then read their web preview (t.me/s/<channel>?q=)
  async function telegram(q) {
    let found = []; try { found = await ddg(`site:t.me ${q}`); } catch (e) { found = []; }
    const chans = [...new Set(found.map(x => (x.url.match(/t\.me\/(?:s\/)?([A-Za-z0-9_]{4,})/) || [])[1]).filter(c => c && !/^(joinchat|addstickers|share|s)$/i.test(c)))].slice(0, 3);
    const items = [];
    for (const ch of chans) {
      try {
        const d = dom(await get(`https://t.me/s/${ch}?q=${encodeURIComponent(q)}`, true));
        [...d.querySelectorAll(".tgme_widget_message")].slice(-5).forEach(m => { const txt = clean((m.querySelector(".tgme_widget_message_text") || {}).textContent); if (!txt) return;
          const post = m.getAttribute("data-post") || ch, time = (m.querySelector("time") || { getAttribute: () => "" }).getAttribute("datetime") || "";
          items.push({ title: "@" + ch, url: "https://t.me/" + post, snippet: (time ? time.slice(0, 10) + " — " : "") + txt.slice(0, 280), source: "telegram" }); });
      } catch (e) { /* channel preview off */ }
    }
    if (!items.length) found.forEach(x => items.push({ ...x, source: "telegram" }));
    return { items: items.slice(0, 10) };
  }
  async function reddit(q) {
    const t = await get("https://www.reddit.com/search.json?sort=relevance&t=month&limit=8&q=" + encodeURIComponent(q));
    const j = JSON.parse(t.slice(t.indexOf("{")));
    return { items: ((j.data || {}).children || []).map(c => c.data).map(p => ({ title: p.title, url: "https://www.reddit.com" + p.permalink, snippet: `r/${p.subreddit} · ${p.score}👍 · ${p.num_comments} comments — ${clean(p.selftext).slice(0, 200)}`, source: "reddit" })) };
  }
  async function news(q) {
    const d = new DOMParser().parseFromString(await get("https://news.google.com/rss/search?hl=hi&gl=IN&ceid=IN:hi&q=" + encodeURIComponent(q)), "text/xml");
    return { items: [...d.getElementsByTagName("item")].slice(0, 8).map(it => { const g = n => clean((it.getElementsByTagName(n)[0] || {}).textContent); return { title: g("title"), url: g("link"), snippet: g("pubDate").slice(0, 16), source: "news" }; }) };
  }
  async function readPage(url) {
    if (!/^https:\/\//.test(url)) throw new Error("sirf https link");
    const d = dom(await get(url)); d.querySelectorAll("script,style,noscript,svg,nav,footer,header,form").forEach(n => n.remove());
    return { title: clean((d.querySelector("title") || {}).textContent), text: clean((d.body || {}).textContent).slice(0, 6000) };
  }
  const BY = { google: q => google(q), youtube, telegram, instagram: q => site(q, "instagram.com", "instagram"), facebook: q => site(q, "facebook.com", "facebook"), x: q => site(q, "x.com", "x"), reddit, news };
  async function one(src, q) { const f = BY[src]; if (!f) throw new Error("source?"); const r = await f(q); r.items = (r.items || []).map(x => ({ ...x, source: x.source || src })); return r; }
  async function many(q, srcs, say) {
    const out = {}; await Promise.all(srcs.map(async s => { say && say(`${SRC[s] || s} par dhundh raha hoon…`); try { out[s] = await one(s, q); } catch (e) { out[s] = { items: [], error: e.message || "nahi chala" }; } }));
    return out;
  }
  return { SRC, one, many, readPage, ddg };
})();

// ---------- 🤖 Agent mode ----------
const Agent = (() => {
  const STR = d => ({ type: "STRING", description: d });
  const TOOLS = [
    { name: "search_google", description: "Google par taaza jaankari dhundho (khabar, tathya, daam, niyam).", parameters: { type: "OBJECT", properties: { query: STR("kya dhundhna hai") }, required: ["query"] } },
    { name: "search_youtube", description: "YouTube videos dhundho (views, channel, log comments mein kya bol rahe).", parameters: { type: "OBJECT", properties: { query: STR("kya dhundhna hai") }, required: ["query"] } },
    { name: "search_telegram", description: "Public Telegram channels ke posts mein dhundho.", parameters: { type: "OBJECT", properties: { query: STR("kya dhundhna hai") }, required: ["query"] } },
    { name: "search_social", description: "Instagram, Facebook ya X (Twitter) ke PUBLIC posts dhundho (Google ke zariye).", parameters: { type: "OBJECT", properties: { query: STR("kya dhundhna hai"), site: { type: "STRING", enum: ["instagram", "facebook", "x"] } }, required: ["query", "site"] } },
    { name: "search_reddit", description: "Reddit par log kya baat kar rahe hain.", parameters: { type: "OBJECT", properties: { query: STR("kya dhundhna hai") }, required: ["query"] } },
    { name: "search_news", description: "Google News ki taaza khabrein.", parameters: { type: "OBJECT", properties: { query: STR("kya dhundhna hai") }, required: ["query"] } },
    { name: "read_page", description: "Kisi https link ka poora text padho.", parameters: { type: "OBJECT", properties: { url: STR("https link") }, required: ["url"] } },
    { name: "remember", description: "User ke baare mein koi zaroori baat hamesha ke liye yaad rakho.", parameters: { type: "OBJECT", properties: { text: STR("yaad rakhne wali baat"), kind: { type: "STRING", enum: ["fact", "pasand", "vyakti", "kaam", "ghatna"] } }, required: ["text"] } },
    { name: "recall", description: "Yaaddaasht mein dhundho ki user ke baare mein kya pata hai.", parameters: { type: "OBJECT", properties: { query: STR("kis baare mein") }, required: ["query"] } },
    { name: "set_reminder", description: "Phone par reminder lagao (user se pooch kar).", parameters: { type: "OBJECT", properties: { when: STR("kab — ISO tareekh-samay jaise 2026-12-01T18:30 ya 'in 30 minutes'"), text: STR("kya yaad dilana hai") }, required: ["when", "text"] } },
    { name: "make_video", description: "Video banao screen par is vishay ki script taiyaar karo (user se pooch kar).", parameters: { type: "OBJECT", properties: { topic: STR("vishay"), style: { type: "STRING", enum: ["gangfun", "gang", "cartoon", "slides"] }, length: { type: "STRING", enum: ["short", "mid", "long"] } }, required: ["topic"] } },
    { name: "list_cases", description: "User ke case diary ke case aur agli tareekh dekho.", parameters: { type: "OBJECT", properties: {} } },
    { name: "add_case_note", description: "Kisi case ke notes mein baat jodo (user se pooch kar).", parameters: { type: "OBJECT", properties: { case_title: STR("case ka naam (milta-julta)"), note: STR("jodni wali baat") }, required: ["case_title", "note"] } },
    { name: "open_screen", description: "App ki koi screen kholo.", parameters: { type: "OBJECT", properties: { name: { type: "STRING", enum: ["chat", "cases", "tools", "video", "global", "channel", "trends", "finance", "health", "settings", "memory"] } }, required: ["name"] } },
    { name: "calc", description: "Hisaab lagao (sirf numbers aur + - * / ( ) % .).", parameters: { type: "OBJECT", properties: { expression: STR("jaise (500000*0.09)/12") }, required: ["expression"] } },
  ];
  const NEEDS_OK = { set_reminder: 1, make_video: 1, add_case_note: 1 };
  const label = c => ({ search_google: "🌐 Google", search_youtube: "▶️ YouTube", search_telegram: "✈️ Telegram", search_social: (Search.SRC[c.args.site] || "📱 Social"), search_reddit: "👽 Reddit", search_news: "📰 News", read_page: "📄 Page padh raha", remember: "🧠 Yaad rakh raha", recall: "🧠 Yaad kar raha", set_reminder: "⏰ Reminder", make_video: "🎬 Video", list_cases: "📁 Case diary", add_case_note: "📁 Case note", open_screen: "📱 Screen", calc: "🧮 Hisaab" }[c.name] || c.name) + (c.args.query ? `: "${String(c.args.query).slice(0, 60)}"` : c.args.url ? `: ${String(c.args.url).slice(0, 60)}` : "");
  const when = w => { w = String(w || "").trim(); const m = w.match(/in\s+(\d+)\s*(min|minute|hour|ghante|din|day)/i); if (m) { const n = +m[1], u = m[2].toLowerCase(); return Date.now() + n * (/^h|ghan/.test(u) ? 3600e3 : /^d/.test(u) ? 864e5 : 60e3); } const t = Date.parse(w); return isNaN(t) ? 0 : t; };
  async function run1(c, ui, srcOut) {
    const a = c.args || {};
    if (NEEDS_OK[c.name] && !(await ui.confirm(`${label(c)} — ${c.name === "set_reminder" ? `"${a.text}" · ${new Date(when(a.when) || Date.now()).toLocaleString("en-IN")}` : c.name === "make_video" ? `"${a.topic}" (${a.style || "gangfun"}, ${a.length || "short"})` : `"${a.case_title}": ${a.note}`}`))) return { error: "User ne mana kar diya" };
    const pack = r => { (r.items || []).forEach(x => srcOut.push(x)); return { summary: r.summary || "", results: (r.items || []).slice(0, 8).map(x => ({ title: x.title, url: x.url, text: x.snippet })) }; };
    switch (c.name) {
      case "search_google": return pack(await Search.one("google", a.query));
      case "search_youtube": return pack(await Search.one("youtube", a.query));
      case "search_telegram": return pack(await Search.one("telegram", a.query));
      case "search_social": return pack(await Search.one(a.site || "instagram", a.query));
      case "search_reddit": return pack(await Search.one("reddit", a.query));
      case "search_news": return pack(await Search.one("news", a.query));
      case "read_page": { const r = await Search.readPage(a.url); srcOut.push({ title: r.title || a.url, url: a.url, source: "page" }); return r; }
      case "remember": { const it = await Mem.add(a.text, a.kind, "agent"); return { ok: !!it }; }
      case "recall": return { memories: (await Mem.recall(a.query, 8)).map(x => x.text) };
      case "set_reminder": { const t = when(a.when); if (!t || t < Date.now()) return { error: "samay samajh nahi aaya ya beet chuka" }; if (IS_APP && window.Native && window.Native.remind) window.Native.remind("agent:" + uid(), t, "⏰ Sahayak", String(a.text).slice(0, 120)); else return { error: "reminder sirf phone app mein" }; return { ok: true, at: new Date(t).toString() }; }
      case "make_video": { if (typeof Video === "undefined" || !Video.prepare) return { error: "video screen nahi mili" }; const ok = await Video.prepare(a.topic, a.style || "gangfun", a.length || "short"); return { ok: !!ok, note: "Video screen par script taiyaar hai — user wahan 🎬 Video banao dabayega" }; }
      case "list_cases": return { cases: S.get("cases", []).filter(x => !x.closed).slice(0, 20).map(x => ({ title: x.title, court: x.court || "", next: x.next || "", notes: String(x.notes || "").slice(0, 200) })) };
      case "add_case_note": { const list = S.get("cases", []), q = String(a.case_title || "").toLowerCase(), cs = list.find(x => String(x.title).toLowerCase().includes(q)) || list.find(x => q.includes(String(x.title).toLowerCase())); if (!cs) return { error: "case nahi mila" }; cs.notes = (cs.notes ? cs.notes + "\n" : "") + ymd() + ": " + a.note; S.set("cases", list); return { ok: true, case: cs.title }; }
      case "open_screen": setTimeout(() => App.go(a.name), 600); return { ok: true };
      case "calc": { const e = String(a.expression || ""); if (!/^[\d\s+\-*/().%]+$/.test(e)) return { error: "sirf numbers" }; try { return { result: Function('"use strict";return (' + e + ")")() }; } catch (x) { return { error: "galat hisaab" }; } }
    }
    return { error: "ye tool nahi hai" };
  }
  const SYS = () => [
    "Tum 'Sahayak' ke AGENT ho: user ka kaam khud steps mein poora karte ho. Pehle socho kaam ke liye kya chahiye, phir tools chalao, nateeje dekho, zaroorat ho to aur tools, phir saaf final jawab.",
    "Taaza baat/khabar/daam/trend ho to ZAROOR search tools chalao — andaaze se mat batao. Ek se zyada jagah (Google, YouTube, Telegram, social, Reddit, News) se milao jahan kaam ka ho.",
    "Final jawab: user ki bhasha mein, pehle seedha jawab, phir points; har tathya ke saath [1], [2] jaisa source number (jo results mile unke kram se). Jo pakka na ho wo saaf bolo.",
    "Reminder, video ya case badalne jaise kaam se pehle app user se poochta hai — tum seedha tool chalao.",
    "Trading/share market account ya NSE app se juda koi kaam tum nahi kar sakte.",
    "Aaj: " + new Date().toLocaleString("en-IN") + ". Desh: Bharat.",
  ].join("\n");
  async function run(goal, ui, extraSystem, history) {
    const srcs = [], steps = [], contents = (history || []).concat([{ role: "user", parts: [{ text: goal }] }]);
    let thoughts = "";
    for (let i = 0; i < 10; i++) {
      ui.step(i ? "🤔 Aage soch raha hoon…" : "🤔 Kaam samajh raha hoon…", true);
      const r = await G.call(contents, { system: SYS() + (extraSystem || ""), tools: TOOLS, think: "deep", signal: ui.signal });
      if (r.thoughts) thoughts += (thoughts ? "\n\n" : "") + r.thoughts;
      contents.push({ role: "model", parts: r.parts.length ? r.parts : [{ text: r.text || "…" }] });
      if (!r.calls.length) return { text: r.text || "(khaali jawab)", sources: srcs, thoughts, steps };
      const resp = [];
      for (const c of r.calls) {
        const l = label(c); steps.push(l); ui.step(l);
        let out; try { out = await run1(c, ui, srcs); } catch (e) { out = { error: e.message || "nahi chala" }; }
        resp.push({ functionResponse: { name: c.name, response: { result: out } } });
      }
      contents.push({ role: "user", parts: resp });
    }
    ui.step("✍️ Ab tak ke nateejon se jawab likh raha hoon…", true);
    contents.push({ role: "user", parts: [{ text: "Bas, ab aur tool mat chalao. Ab tak jo mila usse poora final jawab do (source numbers ke saath)." }] });
    const f = await G.call(contents, { system: SYS() + (extraSystem || ""), think: "deep", signal: ui.signal });
    return { text: f.text || "(khaali jawab)", sources: srcs, thoughts: thoughts + (f.thoughts ? "\n\n" + f.thoughts : ""), steps };
  }
  return { run, TOOLS };
})();

// ---------- 🔬 Deep research (all sources → one report) ----------
const Research = (() => {
  async function run(q, srcs, ui, extraSystem) {
    ui.step("🧭 Sawaal ko chhote hisson mein baant raha hoon…", true);
    let subs = [q];
    try { const r = await G.call([{ role: "user", parts: [{ text: `Is sawaal par poori khoj karni hai: "${q}"\nIske liye 3-5 alag search sawaal banao (alag pehlu: taaza khabar, log kya keh rahe, tathya/niyam, anubhav). Sirf JSON: {"queries":["..."]}` }] }], { system: "Sirf valid JSON lautate ho.", json: true, signal: ui.signal });
      const t = String(r.text || ""), j = JSON.parse(t.slice(t.indexOf("{"), t.lastIndexOf("}") + 1)); if (Array.isArray(j.queries) && j.queries.length) subs = j.queries.slice(0, 5).map(String); } catch (e) { /* use the question itself */ }
    const found = {}; let calls = 0;
    for (const s of srcs) found[s] = [];
    await Promise.all(srcs.map(async s => {
      const qs = s === "google" ? subs.slice(0, 3) : subs.slice(0, 2);
      for (const sq of qs) { if (calls++ > 22) break; ui.step(`${Search.SRC[s] || s}: "${sq.slice(0, 50)}"`); try { const r = await Search.one(s, sq); (r.items || []).forEach(x => { if (!found[s].some(y => y.url === x.url)) found[s].push(x); }); if (r.summary) found[s].push({ title: "Google ka saar", url: "", snippet: r.summary.slice(0, 1200), source: s }); } catch (e) { /* this source failed */ } }
    }));
    const pages = [];
    for (const x of (found.google || []).concat(found.news || []).filter(x => /^https:/.test(x.url)).slice(0, 4)) { ui.step(`📄 Padh raha hoon: ${x.title.slice(0, 50)}`); try { const p = await Search.readPage(x.url); if (p.text.length > 300) pages.push({ ...x, text: p.text.slice(0, 3000) }); } catch (e) { /* skip */ } }
    const all = []; srcs.forEach(s => (found[s] || []).forEach(x => { if (x.url) all.push(x); }));
    const ref = x => { const i = all.findIndex(y => y.url === x.url); return i >= 0 ? `[${i + 1}]` : ""; };
    const body = srcs.map(s => `### ${Search.SRC[s] || s}\n` + ((found[s] || []).slice(0, 10).map(x => `${ref(x)} ${x.title}: ${x.snippet || ""}`).join("\n") || "(kuch nahi mila)")).join("\n\n") +
      (pages.length ? "\n\n### Padhe gaye page\n" + pages.map(p => `${ref(p)} ${p.title}:\n${p.text}`).join("\n\n") : "");
    ui.step("✍️ Report likh raha hoon (gehri soch ke saath)…", true);
    const r = await G.ask([{ role: "user", parts: [{ text: `Sawaal: ${q}\n\nAlag-alag jagah se mili jaankari (number = source):\n${body}\n\nIsse ek saaf REPORT likho (user ki bhasha mein):\n1) Saar (3-5 line, seedha jawab)\n2) Har jagah se kya pata chala — Google / News / YouTube par log kya bol rahe / Telegram / Instagram-Facebook-X / Reddit (jo mila wahi)\n3) Kahan baatein takraati hain ya pakka nahi\n4) Aapke liye kya matlab / agla kadam\nHar tathya ke saath [n] source number. Jo source mein nahi, wo apni taraf se mat jodo.` }] }],
      { system: "Tum ek savdhan research analyst ho. Sirf diye gaye sources se likhte ho." + (extraSystem || ""), think: "deep", signal: ui.signal, onPart: p => ui.partial && ui.partial(p.text) });
    return { text: r.text, sources: all, thoughts: r.thoughts || "" };
  }
  return { run };
})();

// ---------- 🧠 Memory screen ----------
const MemView = (() => {
  async function render() {
    const items = await Mem.all();
    $("#view").innerHTML = `<div class="wrap"><h2 style="margin:6px 0">🧠 Yaaddaasht</h2>
      <div class="card"><p class="small muted">Sahayak baaton se aapke baare mein zaroori cheezein khud yaad rakhta hai (naam, kaam, pasand, case, tareekh) aur aage jawab dete waqt istemaal karta hai. Sab sirf is phone mein rehta hai.</p>
        <label class="row small"><input type="checkbox" id="mauto" ${S.get("mem.auto", true) ? "checked" : ""}> Apne aap yaad rakho</label>
        <div class="row" style="align-items:flex-end"><label class="field" style="flex:1">Khud jodo<input id="madd" placeholder="Jaise: Mera YouTube channel 'Kanoon Aasaan' hai"></label><button class="btn primary" id="maddb">➕</button></div>
        <input class="field" id="mq" placeholder="🔍 Yaad mein dhoondho" style="width:100%;padding:10px;border-radius:12px;border:1px solid var(--line);background:var(--bg)">
        <div class="row" style="margin-top:8px"><button class="btn" id="mexp">⬇️ Export</button><button class="btn" id="mimp">⬆️ Import</button><button class="btn bad" id="mclr">🗑️ Sab bhool jao</button></div></div>
      <div id="mlist"></div></div>`;
    const draw = q => {
      const list = items.filter(x => !q || x.text.toLowerCase().includes(q.toLowerCase()));
      $("#mlist").innerHTML = list.length ? list.map(x => `<div class="list-item" style="display:block"><span class="chip">${Mem.KINDS[x.kind] || "📌"}</span> <span data-mt="${x.id}">${esc(x.text)}</span>
        <div class="row small muted" style="justify-content:space-between"><span>${new Date(x.at).toLocaleDateString("en-IN")} · ${esc(x.src || "")}</span><span><button class="btn" data-me="${x.id}">✏️</button> <button class="btn" data-md="${x.id}">🗑️</button></span></div></div>`).join("")
        : `<p class="muted small" style="padding:8px">${items.length ? "Kuch nahi mila" : "Abhi kuch yaad nahi — chat karte raho, Sahayak khud seekhega."}</p>`;
      $$("[data-md]").forEach(b => b.onclick = async () => { await Mem.del(b.dataset.md); render(); });
      $$("[data-me]").forEach(b => b.onclick = () => { const it = items.find(x => x.id === b.dataset.me); const sp = $(`[data-mt="${it.id}"]`); sp.innerHTML = `<input class="field" value="${esc(it.text)}" style="width:100%"> <button class="btn primary">💾</button>`; sp.querySelector("button").onclick = async () => { await Mem.update(it.id, sp.querySelector("input").value); render(); }; });
    };
    draw("");
    $("#mq").oninput = e => draw(e.target.value);
    $("#mauto").onchange = e => S.set("mem.auto", e.target.checked);
    $("#maddb").onclick = async () => { const v = $("#madd").value.trim(); if (!v) return; await Mem.add(v, "fact", "khud"); render(); };
    $("#mexp").onclick = () => saveFile("Sahayak-yaaddaasht-" + ymd() + ".json", "application/json", JSON.stringify(items.map(x => ({ text: x.text, kind: x.kind, at: x.at })), null, 1));
    $("#mimp").onclick = () => { const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".json,application/json"; inp.onchange = async () => { try { const arr = JSON.parse(await inp.files[0].text()); for (const x of arr.slice(0, 500)) await Mem.add(x.text, x.kind, "import"); toast("✅ Import ho gaya"); } catch (e) { toast("File sahi nahi"); } render(); }; inp.click(); };
    const c = $("#mclr"); c.onclick = async () => { if (!Chat.confirmTwice(c)) return; await Mem.clear(); render(); };
  }
  return { render };
})();
