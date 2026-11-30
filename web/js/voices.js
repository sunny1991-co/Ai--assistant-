// 🎧 Automatic voice casting (owner: "jaise script automatic hai, waise hi voice bhi"). For every Hindi character the app
// makes short samples with Google Gemini voices and Sarvam's Indian "Bulbul" voices (when a Sarvam key is set), then
// Gemini LISTENS to them and picks the most natural, Indian-sounding voice that fits the character. Videos then use it.
"use strict";
const Voices = (() => {
  const SV = { m: ["shubh", "aditya", "rahul", "rohan", "amit", "dev"], f: ["ritu", "priya", "neha", "pooja", "simran", "kavya", "ishita", "shreya"] };
  const GM = { m: ["Puck", "Charon", "Fenrir", "Orus"], f: ["Kore", "Aoede", "Leda"] };
  const PERSONA = {
    pappu: { g: "m", d: "26 saal ka jawaan ladka, confident, halka sarcastic" }, chacha: { g: "m", d: "50 saal ke samajhdaar aadmi, thehri gehri awaaz" },
    dadi: { g: "f", d: "70 saal ki buzurg dadi, tez-tarraar" }, gurpreet: { g: "m", d: "30 saal ka Punjabi mast dost, josh wala" },
    zoya: { g: "f", d: "25 saal ki smart corporate ladki" }, meera: { g: "f", d: "35 saal ki samajhdaar teacher" }, prof: { g: "m", d: "55 saal ke gyaani professor" },
  };
  const LINE = { m: "Arre yaar, salary aayi aur EMI ne turant welcome kar diya! Ab mahine ke baaki din jugaad se chalenge.", f: "Suno na, sale wala kurta photo mein kuch aur tha, ghar aakar kuch aur nikla! Ab return ka chakkar." };
  const label = v => /^mv:/.test(v) ? "🎙️ " + ((myGet(v.slice(3)) || {}).name || "Meri awaaz") : /^sv:/.test(v) ? "🇮🇳 Sarvam · " + v.slice(3) : "✨ Gemini · " + v;
  // ⏳ Gemini's free voice has a small daily limit (about 10 requests, per Google project). Once it says "limit", stop
  // asking until it resets at midnight Pacific (08:00 UTC ≈ 1:30 PM IST) — videos then use Sarvam (owner: Gemini first, Sarvam backup).
  const gemOutUntil = () => +S.get("ttsOutUntil", 0) || 0;
  const gemOut = () => Date.now() < gemOutUntil();
  function markGemOut() { const d = new Date(); d.setUTCHours(8, 0, 0, 0); if (d <= new Date()) d.setUTCDate(d.getUTCDate() + 1); S.set("ttsOutUntil", d.getTime()); }
  const gemBackAt = () => new Date(gemOutUntil()).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
  // a Sarvam voice for every character (used when Gemini is out): from the AI casting, else this default
  const DEF_SV = { pappu: "shubh", chacha: "aditya", gurpreet: "rahul", prof: "amit", dadi: "ritu", zoya: "priya", meera: "neha" };
  const svOf = id => { const c = (S.get("voiceCast", {}) || {})[id]; return "sv:" + ((c && c.sv) || (c && /^sv:/.test(c.v) ? c.v.slice(3) : "") || DEF_SV[id] || "shubh"); };
  const hasSarvam = () => !!String(S.get("wk.sarvam", "") || "").trim();
  // voice samples are the same line every month: keep them, so re-casting does not spend Gemini's daily limit again
  const sampleDb = (() => { let p = null; const open = () => p || (p = new Promise((ok, no) => { try { const r = indexedDB.open("sahayak-vsamples", 1); r.onupgradeneeded = () => r.result.createObjectStore("s"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); } catch (e) { no(e); } }));
    const tx = (m, fn) => open().then(db => new Promise((ok, no) => { const t = db.transaction("s", m), r = fn(t.objectStore("s")); t.oncomplete = () => ok(r && r.result); t.onerror = () => no(t.error); }));
    return { get: k => tx("readonly", st => st.get(k)).catch(() => null), put: (k, v) => tx("readwrite", st => st.put(v, k)).catch(() => {}) }; })();
  async function sample(v, g) {
    const k = v + "|" + g, old = await sampleDb.get(k); if (old) return old;
    const b64 = bufb64(/^sv:/.test(v) ? await sarvam(LINE[g], v.slice(3)) : await gemini(LINE[g], v));
    sampleDb.put(k, b64); return b64;
  }
  // ---------- helpers ----------
  async function req(method, url, body, headers) {
    const h = { "Content-Type": "application/json", ...(headers || {}) };
    try { const res = await fetch(url, { method, headers: h, body: body ? JSON.stringify(body) : undefined }); return { status: res.status, text: await res.text() }; }
    catch (e) { if (!IS_APP) throw e; const r = await nativeCall("http", method, url, JSON.stringify(h), body ? JSON.stringify(body) : ""); return { status: r.status, text: r.text }; }
  }
  const b64buf = b64 => { const bin = atob(b64), a = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) a[i] = bin.charCodeAt(i); return a.buffer; };
  const bufb64 = buf => { const a = new Uint8Array(buf); let s = ""; for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode.apply(null, a.subarray(i, i + 0x8000)); return btoa(s); };
  function wav(pcm, rate) { // 16-bit mono PCM → WAV
    const n = pcm.byteLength, b = new ArrayBuffer(44 + n), v = new DataView(b), w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
    w(0, "RIFF"); v.setUint32(4, 36 + n, true); w(8, "WAVE"); w(12, "fmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, "data"); v.setUint32(40, n, true);
    new Uint8Array(b, 44).set(new Uint8Array(pcm)); return b;
  }
  const isWav = buf => buf.byteLength > 12 && String.fromCharCode(...new Uint8Array(buf, 0, 4)) === "RIFF";
  // ---------- 🇮🇳 Sarvam Bulbul TTS ----------
  const svKey = () => String(S.get("wk.sarvam", "") || "").trim();
  async function sarvam(text, speaker, mood, toon) {
    const k = svKey(); if (!k) throw new Error("Sarvam key nahi");
    // cartoon comedy reels: quicker and livelier (owner: "voice sabse zaroori"); explainer slides keep the calm pace
    const pace = toon ? ({ funny: 1.2, daant: 1.18, serious: 1.0, shayari: 0.95 }[mood] || 1.14) : mood === "funny" ? 1.08 : mood === "serious" ? 0.95 : 1.03;
    let last = "";
    for (const model of [S.get("svTtsModel", "bulbul:v3"), "bulbul:v3", "bulbul:v2"].filter((x, i, a) => a.indexOf(x) === i)) {
      for (const langKey of ["target_language_code", "language_code"]) {
        const body = { text: String(text || " ").slice(0, 2400), [langKey]: "hi-IN", speaker, model, pace, speech_sample_rate: 24000 };
        if (toon && model === "bulbul:v3") body.temperature = 0.85; // more expressive delivery (v3 only)
        const r = await req("POST", "https://api.sarvam.ai/text-to-speech", body, { "api-subscription-key": k });
        if (r.status === 200) {
          const j = JSON.parse(r.text), a = (j.audios && j.audios[0]) || j.audio || ""; if (!a) { last = "khaali"; break; }
          S.set("svTtsModel", model); const buf = b64buf(a); return isWav(buf) ? buf : wav(buf, 24000);
        }
        last = r.status + " " + String(r.text).slice(0, 80);
        if (!(r.status === 400 && /language/i.test(r.text) && langKey === "target_language_code")) break; // only retry for the field name
      }
    }
    throw new Error("Sarvam awaaz: " + last);
  }
  // ---------- 🎙️ owner's own cloned voices (Sarvam Instant Voice Cloning, beta) ----------
  // owner: "15 sec ladies ya gents ki recording karunga, phir AI usi hisab se voice ho" — record once, every video speaks in it.
  // Characters store "mv:<our id>"; re-recording keeps the same id and only swaps Sarvam's voice_id, so every character follows.
  const myList = () => (S.get("myVoices", []) || []).filter(v => v && v.id && v.vid);
  const myGet = id => myList().find(v => v.id === id);
  function mpart(fields) { // multipart/form-data as bytes, so it also goes through the app's native http (base64 body)
    const enc = new TextEncoder(), B = "----sahayak" + Date.now().toString(36) + Math.random().toString(36).slice(2), parts = [];
    for (const [k, v] of Object.entries(fields)) {
      if (v == null) continue;
      if (v.bytes) parts.push(enc.encode(`--${B}\r\nContent-Disposition: form-data; name="${k}"; filename="${v.name || "awaaz.wav"}"\r\nContent-Type: ${v.type || "audio/wav"}\r\n\r\n`), new Uint8Array(v.bytes), enc.encode("\r\n"));
      else parts.push(enc.encode(`--${B}\r\nContent-Disposition: form-data; name="${k}"\r\n\r\n${v}\r\n`));
    }
    parts.push(enc.encode(`--${B}--\r\n`));
    const out = new Uint8Array(parts.reduce((a, p) => a + p.length, 0)); let o = 0; parts.forEach(p => { out.set(p, o); o += p.length; });
    return { body: out, type: "multipart/form-data; boundary=" + B };
  }
  async function svForm(method, path, fields) {
    const k = svKey(); if (!k) throw new Error("Sarvam key nahi — ⚙️ Settings mein Sarvam key lagao");
    const url = "https://api.sarvam.ai" + path, mp = fields ? mpart(fields) : null;
    try { const res = await fetch(url, { method, headers: { "api-subscription-key": k, ...(mp ? { "Content-Type": mp.type } : {}) }, body: mp ? mp.body : undefined }); return { status: res.status, text: await res.text() }; }
    catch (e) { if (!IS_APP) throw e; const r = await nativeCall("http", method, url, JSON.stringify({ "api-subscription-key": k, ...(mp ? { "Content-Type": mp.type, "X-Body-B64": "1" } : {}) }), mp ? bufb64(mp.body.buffer) : ""); return { status: r.status, text: r.text }; }
  }
  const svErr = r => { try { const j = JSON.parse(r.text); return String((j.error && j.error.message) || j.message || r.text).slice(0, 140); } catch (e) { return String(r.text || "").slice(0, 140); } };
  async function myCreate(name, gender, wavBuf, replaceId) {
    const r = await svForm("POST", "/voices/create", { name: ("sahayak-" + name).slice(0, 100), language: "hi-IN", remove_background_noise: "true", file: { bytes: wavBuf, name: "awaaz.wav", type: "audio/wav" } });
    if (r.status !== 200 && r.status !== 201) throw new Error(r.status === 422 ? "Recording saaf nahi thi (shor, bahut chhoti, ya ek se zyada log bol rahe the) — shaant jagah dobara record karo" : r.status === 403 ? "Sarvam mein clone ki jagah khatam — koi purani awaaz 🗑️ hatao" : r.status === 401 ? "Sarvam key galat hai — ⚙️ Settings mein jaancho" : "Clone nahi bana: " + r.status + " " + svErr(r));
    let vid = ""; try { vid = (JSON.parse(r.text).data || {}).voice_id || ""; } catch (e) { /* below */ }
    if (!vid) throw new Error("Clone nahi bana (Sarvam ne voice_id nahi diya)");
    const list = S.get("myVoices", []) || [], old = replaceId && list.find(v => v.id === replaceId);
    if (old) { const prev = old.vid; Object.assign(old, { vid, name, g: gender, at: Date.now() }); S.set("myVoices", list); svForm("DELETE", "/voices/delete/" + encodeURIComponent(prev)).catch(() => {}); return old.id; }
    const id = "v" + Date.now().toString(36); list.push({ id, vid, name, g: gender, at: Date.now() }); S.set("myVoices", list); return id;
  }
  async function myDelete(id) {
    const list = S.get("myVoices", []) || [], v = list.find(x => x.id === id); S.set("myVoices", list.filter(x => x.id !== id));
    if (v) try { await svForm("DELETE", "/voices/delete/" + encodeURIComponent(v.vid)); } catch (e) { /* removed here anyway */ }
  }
  async function mySpeak(text, id, mood, toon) {
    const v = myGet(id); if (!v) throw new Error("Ye recording wali awaaz hata di gayi — kirdaar ke liye doosri awaaz chuno");
    const pace = toon ? ({ funny: 1.15, daant: 1.12, serious: 1.0, shayari: 0.95 }[mood] || 1.1) : 1.0;
    let r = { status: 0, text: "" };
    for (let a = 0; a < 3; a++) {
      r = await svForm("POST", "/voices/clone", { voice_id: v.vid, text: String(text || " ").slice(0, 1000), language_code: "hi-IN", pace: String(pace), output_audio_codec: "wav", speech_sample_rate: "24000" });
      if (r.status === 200) { const j = JSON.parse(r.text), b = j.audio_b64 || j.audio; if (!b) throw new Error("Clone awaaz khaali aayi"); const buf = b64buf(b); return isWav(buf) ? buf : wav(buf, 24000); }
      if (![429, 502, 503, 504].includes(r.status)) break;
      await new Promise(ok => setTimeout(ok, 2000 * (a + 1)));
    }
    throw new Error("🎙️ " + v.name + " ki awaaz nahi bani: " + r.status + " " + svErr(r) + (r.status === 402 ? " (Sarvam credit khatam?)" : ""));
  }
  // ---------- ✨ Gemini TTS (samples only; videos use the app's own Gemini voice path) ----------
  async function gemini(text, voice) {
    const k = S.get("key", ""); if (!k) throw new Error("Gemini key nahi");
    if (gemOut()) throw new Error("Gemini awaaz aaj khatam");
    const body = { contents: [{ role: "user", parts: [{ text: "Aam Hindi-Hinglish bolchaal mein, natural andaaz se bolo: " + text }] }], generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: voice } } } } };
    let last = "";
    for (const m of [S.get("ttsModel", ""), "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"].filter((x, i, a) => x && a.indexOf(x) === i)) {
      const r = await req("POST", "https://generativelanguage.googleapis.com/v1beta/models/" + m + ":generateContent", body, { "x-goog-api-key": k });
      if (r.status !== 200) { last = m + ": " + r.status; if (r.status === 429 && /PerDay|per day|limit: ?0\b/i.test(r.text)) { markGemOut(); break; } continue; }
      const part = ((((JSON.parse(r.text).candidates || [])[0] || {}).content || {}).parts || []).find(p => p.inlineData || p.inline_data), d = part && (part.inlineData || part.inline_data);
      if (!d) { last = m + ": khaali"; continue; }
      const mt = d.mimeType || d.mime_type || "", buf = b64buf(d.data);
      return /wav/i.test(mt) ? buf : wav(buf, +((mt.match(/rate=(\d+)/) || [0, 24000])[1]));
    }
    throw new Error("Gemini awaaz: " + last);
  }
  // ---------- 🎧 auto casting ----------
  const cast = () => S.get("voiceCast", {});
  const castOf = id => (S.get("voiceAuto", true) && cast()[id] && cast()[id].v) || "";
  async function autoCast(say, ids) {
    ids = (ids || Object.keys(PERSONA)).filter(id => PERSONA[id]);
    const samples = { m: [], f: [] };
    for (const g of ["m", "f"]) {
      if (!ids.some(id => PERSONA[id].g === g)) continue;
      for (const v of GM[g]) { say && say(`🎧 Sample: ✨ Gemini ${v}…`); try { samples[g].push({ v, b64: await sample(v, g) }); } catch (e) { /* limit / not available */ } }
      if (svKey()) for (const s of SV[g]) { say && say(`🎧 Sample: 🇮🇳 Sarvam ${s}…`); try { samples[g].push({ v: "sv:" + s, b64: await sample("sv:" + s, g) }); } catch (e) { /* speaker not available */ } }
    }
    const out = cast(), used = new Set(), usedSv = new Set(); let done = 0;
    for (const id of ids) {
      const p = PERSONA[id], c = samples[p.g]; if (c.length < 2) continue;
      say && say(`👂 AI sun kar ${ROSTER_NAME(id)} ke liye awaaz chun raha hai…`);
      try {
        const parts = [{ text: `Ek Hindi cartoon comedy ke kirdaar "${ROSTER_NAME(id)}" (${p.d}) ke liye awaaz chunni hai. Neeche ${c.length} awaazon mein ek hi Hinglish line hai. Dhyaan se SUNO aur rank karo: kaunsi awaaz sabse natural, asli BHARATIYA lehje wali (videshi accent nahi), saaf Hindi uchcharan wali, aur is kirdaar ki umar/swabhaav se mel khaati hai. Robot jaisi awaaz neeche.` }];
        c.forEach((x, i) => { parts.push({ text: `Awaaz ${i + 1}:` }); parts.push({ inline_data: { mime_type: "audio/wav", data: x.b64 } }); });
        parts.push({ text: `Sirf JSON: {"order":[(sabse achhi se kharab tak awaaz number, kam se kam 3)],"why":"(ek line Hinglish: pehli kyun best)"}` });
        const r = await G.call([{ role: "user", parts }], { system: "Tum ek Bharatiya voice-casting director ho. Sirf valid JSON lautate ho.", json: true });
        const t = String(r.text || ""), j = JSON.parse(t.slice(t.indexOf("{"), t.lastIndexOf("}") + 1));
        const order = (j.order || []).map(n => c[+n - 1]).filter(Boolean), pick = order.find(x => !used.has(x.v)) || order[0];
        const svPick = order.find(x => /^sv:/.test(x.v) && !usedSv.has(x.v)) || order.find(x => /^sv:/.test(x.v)); // backup voice for days Gemini is out
        if (svPick) usedSv.add(svPick.v);
        if (pick) { used.add(pick.v); out[id] = { v: pick.v, sv: svPick ? svPick.v.slice(3) : "", why: String(j.why || ""), at: Date.now() }; done++; }
      } catch (e) { /* judge failed for this one: keep the old choice */ }
    }
    S.set("voiceCast", out); S.set("voiceCastAt", Date.now());
    return { done, tried: samples.m.length + samples.f.length };
  }
  const ROSTER_NAME = id => ({ pappu: "Pappu", chacha: "Chacha", dadi: "Dadi", gurpreet: "Gurpreet", zoya: "Zoya", meera: "Meera", prof: "Professor Rao" }[id] || id);
  // options for the editor's voice pickers
  const options = () => myList().map(v => ["mv:" + v.id, "🎙️ " + v.name + (v.g === "f" ? " (aurat)" : " (aadmi)") + " — recording se clone"])
    .concat(svKey() ? SV.m.map(s => ["sv:" + s, "🇮🇳 Sarvam — " + s + " (aadmi)"]).concat(SV.f.map(s => ["sv:" + s, "🇮🇳 Sarvam — " + s + " (aurat)"])) : []);
  return { myList, myGet, myCreate, myDelete, mySpeak, sarvam, gemini, autoCast, castOf, cast, options, label, PERSONA, ROSTER_NAME, svOf, hasSarvam, gemOut, markGemOut, gemBackAt };
})();
