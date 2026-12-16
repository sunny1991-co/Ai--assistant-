// 🔑 Studio keys, kept as GitHub secrets. Each channel screen shows only its own card, so keys never mix:
// GEMINI_API_KEY_MAKEOVER etc. A channel without its own key uses the shared key (Settings), never another channel's.
"use strict";
const ChannelKeys = (() => {
  const API = "https://api.github.com/repos/sunny1991-co/Ai--assistant-";
  const KEYS = [
    ["CF_ACCOUNT_ID", "Cloudflare Account ID (tasveerein)", "5f6b56446b2304e619ea2a79656f5d6a"],
    ["CF_API_TOKEN", "Cloudflare API token (tasveerein)", ""],
    ["SARVAM_API_KEY", "Sarvam API key (awaaz / backup script)", ""],
    ["GEMINI_API_KEY", "Gemini key (script)", ""],
    ["GEMINI_API_KEY_2", "Gemini Key 2 (auto quota switch)", ""],
    ["GEMINI_API_KEY_3", "Gemini Key 3 (last automatic backup)", ""],
  ];
  // Free GPU accounts: only on a channel's card (owner, 15 Dec: wife → Sanatan, mother → Sach Samjho, brother → Music Studio). The channel
  // tries its own account first, then the common one; the common Kaggle account may be saved as MUSIC_KAGGLE_*.
  const GPU_KEYS = [
    ["KAGGLE_USERNAME", "Kaggle username (free GPU)", "", ["MUSIC_KAGGLE_USERNAME"]],
    ["KAGGLE_API_TOKEN", "Kaggle API token (kaggle.com → Settings → API → Generate New Token)", "", ["MUSIC_KAGGLE_TOKEN", "KAGGLE_KEY"]],
    ["HF_TOKEN", "Hugging Face token, Read (free GPU)", ""],
  ];
  async function gh(method, path, body) {
    const headers = { Authorization: "Bearer " + S.get("ghToken", ""), Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" };
    if (body) headers["Content-Type"] = "application/json";
    let status, text;
    try {
      const r = await fetch(API + path, { method, headers, body: body ? JSON.stringify(body) : undefined, cache: "no-store" });
      status = r.status; text = await r.text();
    } catch (e) {
      if (!IS_APP) throw new Error("Internet / GitHub tak nahi pahunch paye");
      const r = await nativeCall("http", method, API + path, JSON.stringify(headers), body ? JSON.stringify(body) : "");
      status = r.status; text = r.text || "";
    }
    let j = null; try { j = text ? JSON.parse(text) : null; } catch (e) { /* not JSON */ }
    if (status >= 400) throw new Error(status === 401 ? "GitHub token galat ya purana hai — naya token lagao" : status === 403 ? "Token ko permission nahi — \"Secrets: Read and write\" chahiye" : (j && j.message) || "HTTP " + status);
    return j;
  }

  // suffix: "" (shared) or a channel: "_SANATAN" (wife's channel: katha + songs; the Rashifal uses the shared keys), "_PARV", "_KAHANI", "_KHOJ", "_MUSIC", "_MAKEOVER"; label: e.g. "🏡 नया रूप"
  function card(suffix, label) {
    const box = document.createElement("div");
    box.className = "card";
    box.dataset.keys = suffix || "SHARED";
    box.innerHTML = `<h3>🔑 ${esc(label)} की चाबियाँ</h3><div class="small">⏳…</div>`;
    const body = box.querySelector("div");
    async function draw() {
      let have = [];
      try { have = ((await gh("GET", "/actions/secrets?per_page=100")).secrets || []).map(s => s.name); }
      catch (e) { body.innerHTML = `❌ ${esc(e.message)}`; return; }
      body.innerHTML = (suffix
          ? `<p class="muted small">Ye chaabiyan sirf <b>${esc(label)}</b> ke liye hain. Khaali ho to saajha chaabi (⚙️ Settings) lagegi — kisi doosre channel ki nahi.</p>`
          : `<p class="muted small">Saajha (backup) chaabiyan: jis channel ki apni chaabi nahi hai, wahi inhe use karta hai.</p>`) +
        (suffix ? KEYS.concat(GPU_KEYS) : KEYS).map(([base, d, def, alt]) => {
          const n = base + suffix, own = have.includes(n), dv = suffix ? "" : def;
          const shared = suffix && [base].concat(alt || []).some(k => have.includes(k));
          return `<label class="field">${own ? "✅" : shared ? "↪️" : "⬜"} ${esc(d)}
            <input data-key="${n}" type="${dv && !own ? "text" : "password"}" autocomplete="off" value="${own ? "" : esc(dv)}"
              placeholder="${own ? "laga hua — badalne ko naya paste karo" : shared ? "saajha lagi hai — alag ke liye paste karo" : "paste karo"}"></label>`;
        }).join("") +
        (S.get("key", "") ? `<button class="btn" type="button" data-gem>✨ App wali Gemini key bharo</button> ` : "") +
        `<button class="btn primary" type="button" data-save>💾 ${esc(label)} की चाबियाँ रखो</button>
         <p class="muted small">Chaabiyan GitHub mein band (encrypted) rehti hain; dobara dikhti nahi. Cloudflare: dash.cloudflare.com → My Profile → API Tokens. Sarvam: dashboard.sarvam.ai → API Keys. Gemini: aistudio.google.com.${suffix ? " Kaggle (phone verify zaroori): kaggle.com → Settings → API. Hugging Face: huggingface.co → Settings → Access Tokens → Read. Sirf usi ka account jo is channel par kaam karta hai." : ""}</p>`;
      const gem = body.querySelector("[data-gem]");
      if (gem) gem.onclick = () => { body.querySelector(`[data-key="GEMINI_API_KEY${suffix}"]`).value = S.get("key", ""); toast("Gemini key bhar di — ab 💾 dabao"); };
      body.querySelector("[data-save]").onclick = async ev => {
        const todo = [...body.querySelectorAll("[data-key]")].map(i => [i.dataset.key, i.value.trim()]).filter(x => x[1]);
        if (!todo.length) { toast("Koi chaabi nahi bhari"); return; }
        ev.currentTarget.disabled = true;
        try {
          const pk = await gh("GET", "/actions/secrets/public-key");
          for (const [n, v] of todo) await gh("PUT", "/actions/secrets/" + n, { encrypted_value: sealBox(pk.key, v), key_id: pk.key_id });
          toast(`✅ ${label}: ${todo.length} chaabi rakh di`); draw();
        } catch (e) { toast("❌ " + e.message, 5000); ev.currentTarget.disabled = false; }
      };
    }
    if (!S.get("ghToken", "")) body.innerHTML = "GitHub token pehle lagao (Khoj Studio / Settings).";
    else draw();
    return box;
  }
  return { card };
})();
