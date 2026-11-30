// ✍️ Script writers (owner: fully automatic, free, sharper scripts). Besides Gemini, the owner can add free keys for
// Sarvam AI (Indian, Hindi-first), OpenRouter (free models) and Groq. Every script is written by all of them in parallel,
// then an AI judge picks the funniest/smartest one. Any writer that fails is simply skipped (Gemini stays the backup).
"use strict";
const Writers = (() => {
  const P = {
    sarvam: { name: "🇮🇳 Sarvam", key: "wk.sarvam", url: "https://api.sarvam.ai/v1/chat/completions", link: "https://sarvam.ai/developers",
      headers: k => ({ "api-subscription-key": k, Authorization: "Bearer " + k }), models: async () => ["sarvam-105b", "sarvam-30b"] }, // sarvam-m is deprecated (400)
    openrouter: { name: "🌐 OpenRouter (free)", key: "wk.openrouter", url: "https://openrouter.ai/api/v1/chat/completions", link: "https://openrouter.ai/keys",
      headers: k => ({ Authorization: "Bearer " + k, "X-Title": "Sahayak" }),
      models: async k => {
        const c = S.get("wr.ormodels2", null); if (c && Date.now() - c.at < 864e5 && c.list.length) return c.list;
        let ids = []; try { const r = await req("GET", "https://openrouter.ai/api/v1/models", null, { Authorization: "Bearer " + k }); ids = (JSON.parse(r.text).data || []).map(m => m.id).filter(id => /:free$/.test(id)); } catch (e) { ids = []; }
        // tiny models (1.7B, 3B, 8B…) write poor Hindi comedy: skip them
        const small = id => /(^|[-_/:])(0\.\d+|1(\.\d+)?|2|3|4|7|8|9)b\b/i.test(id) || /mini|nano|tiny|small/i.test(id);
        const big = ids.filter(id => !small(id));
        const pref = [/deepseek.*(v3|chat|r1)/i, /qwen3?.*(235|max|72|32)/i, /gpt-oss-120b/i, /llama-3\.3-70b|llama-4/i, /kimi|glm/i, /gemma-3-27b/i, /mistral.*(large|medium)/i];
        const list = pref.map(re => big.find(id => re.test(id))).filter(Boolean).concat(big).filter((x, i, a) => a.indexOf(x) === i).slice(0, 4);
        S.set("wr.ormodels2", { at: Date.now(), list }); return list;
      } },
    groq: { name: "⚡ Groq", key: "wk.groq", url: "https://api.groq.com/openai/v1/chat/completions", link: "https://console.groq.com/keys",
      headers: k => ({ Authorization: "Bearer " + k }),
      models: async k => {
        let ids = []; try { const r = await req("GET", "https://api.groq.com/openai/v1/models", null, { Authorization: "Bearer " + k }); ids = (JSON.parse(r.text).data || []).map(m => m.id); } catch (e) { ids = []; }
        const pref = ["openai/gpt-oss-120b", "moonshotai/kimi-k2-instruct", "llama-3.3-70b-versatile", "qwen/qwen3-32b"];
        const list = pref.filter(m => !ids.length || ids.includes(m)); return list.length ? list : pref;
      } },
  };
  // fetch first; the phone app falls back to native HTTP (no CORS there)
  async function req(method, url, body, headers) {
    const h = { "Content-Type": "application/json", ...(headers || {}) };
    try { const res = await fetch(url, { method, headers: h, body: body ? JSON.stringify(body) : undefined }); return { status: res.status, text: await res.text() }; }
    catch (e) { if (!IS_APP) throw e; const r = await nativeCall("http", method, url, JSON.stringify(h), body ? JSON.stringify(body) : ""); return { status: r.status, text: r.text }; }
  }
  const keyOf = id => String(S.get(P[id].key, "") || "").trim();
  const active = () => Object.keys(P).filter(id => keyOf(id));
  const clean = t => String(t || "").replace(/<think>[\s\S]*?<\/think>/gi, "").trim();
  async function chat(id, system, user, maxTok) {
    const p = P[id], k = keyOf(id); if (!k) throw new Error("key nahi");
    const errs = [];
    for (const model of (await p.models(k)).slice(0, 3)) {
      try {
        // reasoning models spend part of max_tokens on thinking: never ask for too few
        const r = await req("POST", p.url, { model, messages: [{ role: "system", content: system }, { role: "user", content: user }], temperature: 0.9, max_tokens: Math.max(1500, maxTok || 8000) }, p.headers(k));
        if (r.status !== 200) { let why = ""; try { const e = JSON.parse(r.text).error; why = e && (e.message || e.code) ? " " + String(e.message || e.code).slice(0, 60) : ""; } catch (x) { /* plain text */ } errs.push(model + ": " + r.status + why); continue; }
        const j = JSON.parse(r.text), m = ((j.choices || [])[0] || {}).message || {}, t = clean(m.content);
        if (t) return { text: t, model };
        if (maxTok && maxTok < 100 && (m.reasoning_content || m.reasoning)) return { text: "(soch raha tha) OK", model }; // test call: it answered, only with thinking
        errs.push(model + ": khaali");
      } catch (e) { errs.push(model + ": " + (e.message || "net")); }
    }
    throw new Error(errs.join("; ") || "koi model nahi");
  }
  // safety net (owner wants masaala, never vulgar): strong gaali / sexual words — such a script is never picked
  const BAD = /(^|[^\p{L}])(chutiy\w*|madarchod\w*|behe?nchod\w*|bhench\w*|bhosd\w*|gaand\w*|lund|randi\w*|fuck\w*|bitch\w*|bastard\w*|asshole\w*|pussy|sex\w*|porn\w*|चूतिया|चुतिया|मादरचोद|बहनचोद|भेनचोद|भोसड़\p{L}*|गांड\p{L}*|लंड|रंडी|चोद\p{L}*|सेक्स\p{L}*)(?![\p{L}])/iu;
  const dirty = t => BAD.test(String(t || ""));
  const flat = contents => contents.map(c => (c.parts || []).map(x => x.text || "").join("\n")).join("\n\n");
  // the main entry: same result shape as G.ask ({text, finish}) + who wrote it
  async function script(contents, system, say, parse) {
    const ids = S.get("writerMode", "best") === "gemini" ? [] : active();
    if (!ids.length) { const r = await G.ask(contents, { system, web: false, json: true, onPart: () => {}, onStatus: say }); return { ...r, who: "" }; }
    say && say(`✍️ ${ids.length + 1} AI ek saath script likh rahe hain (Gemini + ${ids.map(i => P[i].name).join(", ")})…`);
    const user = flat(contents);
    const jobs = [G.ask(contents, { system, web: false, json: true, onPart: () => {} }).then(r => ({ text: r.text, who: "✨ Gemini", finish: r.finish }))]
      .concat(ids.map(id => chat(id, system + "\nSirf valid JSON lautao — koi aur text, markdown ya ``` nahi.", user).then(r => ({ text: r.text, who: P[id].name + " · " + r.model, finish: "STOP" }))));
    const res = (await Promise.allSettled(jobs)).filter(x => x.status === "fulfilled").map(x => x.value).filter(x => { const p = parse(x.text); return p && ((p.lines || p.slides || []).length >= 3); });
    const clean = res.filter(x => !dirty(x.text)); if (clean.length) res.splice(0, res.length, ...clean);
    if (!res.length) { const r = await G.ask(contents, { system, web: false, json: true, onPart: () => {}, onStatus: say }); return { ...r, who: "✨ Gemini" }; }
    if (res.length === 1) return { ...res[0], cands: 1 };
    say && say(`🏆 ${res.length} script mili — AI judge sabse mazedaar chun raha hai…`);
    const show = (x, i) => { const p = parse(x.text), L = (p.lines || p.slides || []).slice(0, 30).map(l => `${l.who || ""}: ${l.text || l.narration || ""}`).join("\n"); return `### SCRIPT ${i + 1}\nTitle: ${p.title || ""}\n${L}`; };
    try {
      const j = await G.call([{ role: "user", parts: [{ text: "Neeche ek hi vishay par kai scripts hain. Inme se wo chuno jo YouTube par 18-40 saal ke Indian darshakon ko sabse zyada pasand aayegi: pehli line ka hook, smart desi comedy (vyang, twist, relatable — bachchon wali nahi)" + (S.get("comedyLevel", "masala") === "masala" ? ", bade logon wala masaala (pati-patni, rishte, office, tez taane/roast) — par gaali, double meaning ya ashleel ishaara ho to wo script BILKUL mat chuno" : "") + ", natural Hinglish bolchaal, punch ant mein, kaam ki baat ek smart line mein, aur niyam (lambai, kirdaar, saaf bhasha) ka paalan.\n\n" + res.map(show).join("\n\n") + `\n\nSirf JSON: {"best":(1-${res.length}),"why":"(ek line Hinglish)"}` }] }], { system: "Tum ek sakht YouTube comedy editor ho. Sirf valid JSON lautate ho.", json: true });
      const t = String(j.text || ""), o = JSON.parse(t.slice(t.indexOf("{"), t.lastIndexOf("}") + 1)), k = Math.max(1, Math.min(res.length, +o.best || 1)) - 1;
      return { ...res[k], why: String(o.why || ""), cands: res.length };
    } catch (e) {
      const k = res.map(x => (parse(x.text).lines || []).length).reduce((b, n, i, a) => n > a[b] ? i : b, 0); // judge failed: the fullest script
      return { ...res[k], cands: res.length };
    }
  }
  async function test() { const out = {}; for (const id of Object.keys(P)) { if (!keyOf(id)) { out[id] = "— key nahi"; continue; } try { const r = await chat(id, "Short answers.", "Sirf likho: OK", 20); out[id] = "✅ " + r.model; } catch (e) { out[id] = "❌ " + (e.message || "nahi chala"); } } return out; }
  return { P, script, test, active, chat, dirty };
})();
