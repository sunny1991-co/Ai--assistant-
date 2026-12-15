// 📺 YouTube private upload (master workflow step 5). The owner connects each channel once here; the keys go
// straight into GitHub Secrets (encrypted, never shown again). studio/youtube_upload.py uploads every new video as
// PRIVATE only; the owner checks it in YouTube Studio and presses Publish there.
"use strict";
const YouTubeConnect = (() => {
  const API = "https://api.github.com/repos/sunny1991-co/Ai--assistant-";
  const REDIRECT = "https://sunny1991-co.github.io/Ai--assistant-/yt-callback.html";
  const SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly";
  const NAMES = { KHOJI: "🔍 खोजी (सच समझो)", ADHYATMIK: "🛕 आध्यात्मिक (सनातन रहस्य)" };
  const STATUS = "studio/status/youtube.json";

  async function call(method, url, headers, body) {
    let status, text;
    try {
      const r = await fetch(url, { method, headers, body, cache: "no-store" });
      status = r.status; text = await r.text();
    } catch (e) {
      if (!IS_APP) throw new Error("Internet tak nahi pahunch paye");
      const r = await nativeCall("http", method, url, JSON.stringify(headers), body || "");
      status = r.status; text = r.text || "";
    }
    let j = null; try { j = text ? JSON.parse(text) : null; } catch (e) { /* not JSON */ }
    return { status, j };
  }
  async function gh(method, path, body) {
    const headers = { Authorization: "Bearer " + S.get("ghToken", ""), Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" };
    if (body) headers["Content-Type"] = "application/json";
    const { status, j } = await call(method, API + path, headers, body ? JSON.stringify(body) : undefined);
    if (status >= 400) { const e = new Error(status === 403 ? "Token ko permission nahi (Secrets / Contents: Read and write)" : (j && j.message) || "HTTP " + status); e.status = status; throw e; }
    return j;
  }
  async function saveSecrets(pairs) {
    const pk = await gh("GET", "/actions/secrets/public-key");
    for (const [n, v] of pairs) await gh("PUT", "/actions/secrets/" + n, { encrypted_value: sealBox(pk.key, v), key_id: pk.key_id });
  }
  async function readStatus() {
    try { const f = await gh("GET", `/contents/${STATUS}?ref=main`);
          return { sha: f.sha, data: JSON.parse(decodeURIComponent(escape(atob(f.content.replace(/\n/g, ""))))) }; }
    catch (e) { if (e.status === 404) return { sha: null, data: {} }; throw e; }
  }
  async function writeStatus(data, msg) {
    const fresh = await readStatus();
    await gh("PUT", "/contents/" + STATUS, { message: msg + " (Sahayak)", branch: "main",
      content: btoa(unescape(encodeURIComponent(JSON.stringify(data, null, 1) + "\n"))), ...(fresh.sha ? { sha: fresh.sha } : {}) });
  }

  function card(channel) {
    const box = document.createElement("div");
    box.className = "card";
    box.innerHTML = `<h3>📺 YouTube — ${esc(NAMES[channel])}</h3><div class="small">⏳…</div>`;
    const body = box.querySelector("div");
    async function draw() {
      if (!S.get("ghToken", "")) { body.textContent = "GitHub token pehle lagao (Khoj Studio / Settings)."; return; }
      let have = [], st;
      try { [have, st] = await Promise.all([gh("GET", "/actions/secrets?per_page=100").then(x => (x.secrets || []).map(s => s.name)), readStatus()]); }
      catch (e) { body.textContent = "❌ " + e.message; return; }
      const client = have.includes("YT_CLIENT_ID") && have.includes("YT_CLIENT_SECRET");
      const linked = have.includes("YT_REFRESH_" + channel) && have.includes("YT_CHANNEL_" + channel);
      const auto = !!st.data.auto, cid = S.get("ytClientId", "");
      body.innerHTML = `<p class="muted small">हर वीडियो <b>private</b> जाती है। YouTube Studio में देखकर <b>Publish</b> आप ख़ुद दबाएँ। चैनल: ${linked ? "✅ जुड़ा हुआ" : "⬜ नहीं जुड़ा"} · Auto upload: ${auto ? "✅ चालू" : "⏸ बंद"}</p>
        <details ${client && cid ? "" : "open"}><summary>1️⃣ Google OAuth client ${client && cid ? "✅" : ""}</summary>
          <ol class="small"><li>console.cloud.google.com → नया project → <b>YouTube Data API v3</b> Enable।</li>
          <li>OAuth consent screen: External, अपना Gmail <b>Test user</b> में जोड़ें।</li>
          <li>Credentials → OAuth client ID → <b>Web application</b> → Authorized redirect URI:<br><code>${REDIRECT}</code></li>
          <li>Client ID और Client secret नीचे चिपकाएँ।</li></ol>
          <label class="field">Client ID<input data-cid autocomplete="off" value="${esc(cid)}"></label>
          <label class="field">Client secret<input data-csec type="password" autocomplete="off" placeholder="${client ? "रखा हुआ — बदलने को नया चिपकाएँ" : ""}"></label>
          <button class="btn" data-csave>💾 Client रखें</button></details>
        <details ${linked ? "" : "open"}><summary>2️⃣ चैनल जोड़ें ${linked ? "✅" : ""}</summary>
          <p class="small">उसी Google खाते से login करें जिसके पास ${esc(NAMES[channel])} चैनल है। अनुमति के बाद जो कोड दिखे, उसे यहाँ चिपकाएँ।</p>
          <button class="btn" data-open>🔗 Google पर अनुमति दें</button>
          <label class="field">कोड<input data-code type="password" autocomplete="off"></label>
          <button class="btn primary" data-link>✅ चैनल जोड़ें</button></details>
        <div class="row" style="margin-top:8px"><button class="btn${auto ? "" : " primary"}" data-auto>${auto ? "⏸ Auto upload बंद करें" : "▶️ Auto upload (private) चालू करें"}</button></div>
        <p class="small" role="status" data-msg></p>`;
      const q = k => body.querySelector("[data-" + k + "]"), msg = t => { q("msg").textContent = t; };
      q("csave").onclick = async () => {
        const id = q("cid").value.trim(), sec = q("csec").value.trim();
        if (!/\.apps\.googleusercontent\.com$/.test(id)) { msg("Client ID ...apps.googleusercontent.com पर ख़त्म होता है"); return; }
        try { await saveSecrets(sec ? [["YT_CLIENT_ID", id], ["YT_CLIENT_SECRET", sec]] : [["YT_CLIENT_ID", id]]);
              S.set("ytClientId", id); if (sec) S.set("ytClientSecret", sec); toast("✅ Client रख दिया"); draw(); }
        catch (e) { msg("❌ " + e.message); }
      };
      q("open").onclick = () => {
        const id = S.get("ytClientId", "");
        if (!id) { msg("पहले 1️⃣ में Client ID रखें"); return; }
        openLink("https://accounts.google.com/o/oauth2/v2/auth?" + new URLSearchParams({ client_id: id, redirect_uri: REDIRECT,
          response_type: "code", scope: SCOPES, access_type: "offline", prompt: "consent", state: channel }));
      };
      q("link").onclick = async () => {
        const code = q("code").value.trim(), id = S.get("ytClientId", ""), sec = S.get("ytClientSecret", "");
        if (!code || !id || !sec) { msg("कोड, और 1️⃣ में Client ID + secret चाहिए (इसी फ़ोन पर)"); return; }
        q("link").disabled = true; msg("⏳ Google से जुड़ रहे हैं…");
        try {
          const t = await call("POST", "https://oauth2.googleapis.com/token", { "Content-Type": "application/x-www-form-urlencoded" },
            new URLSearchParams({ code, client_id: id, client_secret: sec, redirect_uri: REDIRECT, grant_type: "authorization_code" }).toString());
          if (t.status !== 200 || !t.j || !t.j.refresh_token) throw new Error("Google ने मना किया: " + ((t.j && (t.j.error_description || t.j.error)) || t.status) + " — फिर से 'अनुमति दें' से शुरू करें");
          const c = await call("GET", "https://youtube.googleapis.com/youtube/v3/channels?part=id,snippet&mine=true", { Authorization: "Bearer " + t.j.access_token });
          const items = (c.j && c.j.items) || [];
          if (!items.length) throw new Error("इस Google खाते में कोई YouTube चैनल नहीं मिला");
          const pick = items[0];
          if (!confirm(`यह चैनल ${NAMES[channel]} के लिए जोड़ें?\n\n"${pick.snippet.title}"\n\nइसी पर private वीडियो जाएँगी।`)) { msg("रद्द किया"); return; }
          await saveSecrets([["YT_REFRESH_" + channel, t.j.refresh_token], ["YT_CHANNEL_" + channel, pick.id]]);
          q("code").value = ""; toast("✅ " + pick.snippet.title + " जुड़ गया"); draw();
        } catch (e) { msg("❌ " + e.message); }
        finally { const b = q("link"); if (b) b.disabled = false; }
      };
      q("auto").onclick = async () => {
        if (!auto && !confirm("हर नई वीडियो YouTube पर PRIVATE जाएगी (कोई देख नहीं सकेगा)। Publish आप Studio में ख़ुद करेंगे। चालू करें?")) return;
        try { await writeStatus({ ...st.data, auto: !auto }, auto ? "YouTube auto upload: off" : "YouTube auto upload (private): on");
              toast(auto ? "⏸ बंद" : "✅ चालू"); draw(); }
        catch (e) { msg("❌ " + e.message); }
      };
    }
    draw();
    return box;
  }
  return { card };
})();
