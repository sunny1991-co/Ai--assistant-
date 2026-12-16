"use strict";
const FreeAarti = (() => {
  async function picture(file) {
    const url = URL.createObjectURL(file);
    try {
      const image = new Image();
      image.src = url;
      await image.decode();
      const frame = document.createElement("canvas");
      frame.width = 1280; frame.height = 720;
      const ctx = frame.getContext("2d");
      ctx.fillStyle = "#20150e"; ctx.fillRect(0, 0, 1280, 720);
      const scale = Math.min(1280 / image.width, 720 / image.height);
      const w = image.width * scale, h = image.height * scale;
      ctx.drawImage(image, (1280 - w) / 2, (720 - h) / 2, w, h);
      return frame;
    } finally { URL.revokeObjectURL(url); }
  }

  async function record(file, photos, status) {
    const mime = window.MediaRecorder && ["video/mp4;codecs=avc1.42E01E,mp4a.40.2","video/mp4"]
      .find(type => MediaRecorder.isTypeSupported(type));
    if (!mime) throw new Error("MP4 export ke liye Android System WebView ya Chrome update karein.");
    const ac = new AudioContext();
    let stream, recorder, timer;
    try {
      await ac.resume();
      const audio = await ac.decodeAudioData(await file.arrayBuffer());
      const frames = [];
      for (const photo of photos) frames.push(await picture(photo));
      const canvas = document.createElement("canvas");
      canvas.width = 1280; canvas.height = 720;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(frames[0], 0, 0);
      stream = canvas.captureStream(15);
      const sound = ac.createMediaStreamDestination();
      const source = ac.createBufferSource();
      source.buffer = audio; source.connect(sound);
      stream.addTrack(sound.stream.getAudioTracks()[0]);
      recorder = new MediaRecorder(stream, {mimeType: mime, videoBitsPerSecond: 1600000});
      const chunks = [];
      const stopped = new Promise((resolve, reject) => {
        recorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
        recorder.onerror = e => reject(e.error || new Error("MP4 export ruk gaya."));
        recorder.onstop = resolve;
      });
      source.onended = () => { if (recorder.state === "recording") recorder.stop(); };
      recorder.start(1000);
      const start = ac.currentTime;
      source.start();
      timer = setInterval(() => {
        const fraction = Math.min(0.999999, (ac.currentTime - start) / audio.duration);
        const at = fraction * frames.length;
        const zoom = 1 + 0.045 * (at % 1);
        ctx.drawImage(frames[Math.floor(at)], 640 * (1 - zoom), 360 * (1 - zoom), 1280 * zoom, 720 * zoom);
        status.textContent = "Video ban rahi hai · " + Math.floor(fraction * 100) + "%";
      }, 100);
      await stopped;
      const video = new Blob(chunks, {type:"video/mp4"});
      if (!video.size) throw new Error("Video khaali hai. Dobara koshish karein.");
      return video;
    } finally {
      clearInterval(timer);
      if (recorder && recorder.state !== "inactive") recorder.stop();
      if (stream) stream.getTracks().forEach(track => track.stop());
      await ac.close();
    }
  }

  async function save(video, name) {
    name = name || "Aarti-" + Date.now() + ".mp4";
    if (!IS_APP) {
      const url = URL.createObjectURL(video);
      const a = document.createElement("a"); a.href = url; a.download = name; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      return;
    }
    const step = 192 * 1024;
    for (let i = 0; i < video.size; i += step) {
      const bytes = new Uint8Array(await video.slice(i,i+step).arrayBuffer());
      let raw = "";
      for (let j=0; j<bytes.length; j+=8192) raw += String.fromCharCode(...bytes.subarray(j,j+8192));
      const result = await nativeCall("saveChunk", name, "video/mp4", btoa(raw), i === 0, i+step >= video.size);
      if (!result.ok) throw new Error("Video save nahi hui. Phone ki storage check karein.");
      if (result.uri) return result.uri;
    }
  }

  // Music Studio (master workflow step 3): ACE-Step 1.5 on Kaggle's free GPU via the music-studio workflow.
  // Owner (15 Dec): "bs main bhajan aur song likhun aur pura song automatic bane" — own lyrics, then the whole song.
  const REPO = "https://api.github.com/repos/sunny1991-co/Ai--assistant-";
  async function api(method, path, body) {
    const token = S.get("ghToken", "");
    if (!token && method !== "GET") throw new Error("Pehle Khoj Studio mein GitHub token save karein.");
    const headers = {Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"};
    if (token) headers.Authorization = "Bearer " + token;
    if (body) headers["Content-Type"] = "application/json";
    let status, text;
    try { const r = await fetch(REPO + path, {method, headers, body, cache: "no-store"}); status = r.status; text = await r.text(); }
    catch (e) { if (!IS_APP) throw e; const r = await nativeCall("http", method, REPO + path, JSON.stringify(headers), body || ""); status = r.status; text = r.text || ""; }
    return {status, text};
  }
  async function studio(inputs) {
    const {status} = await api("POST", "/actions/workflows/music-studio.yml/dispatches", JSON.stringify({ref: "main", inputs}));
    if (status !== 204) throw new Error("GitHub ne mana kiya (" + status + "). Token mein Actions: Read and write chahiye.");
  }

  // 🎵 Mere gaane: the finished songs (release page), each playable here or in the phone's own MP4 player.
  async function songs(box) {
    box.innerHTML = "<h3>🎵 Mere gaane</h3><p class='muted small'>⏳ Load ho raha hai…</p>";
    let list = [];
    try {
      const {status, text} = await api("GET", "/releases?per_page=40");
      if (status !== 200) throw new Error("HTTP " + status);
      list = JSON.parse(text).filter(r => /^sanatan-music-/.test(r.tag_name) && !r.draft);
    } catch (e) { box.innerHTML = "<h3>🎵 Mere gaane</h3><p class='small'>❌ List nahi aayi: " + esc(e.message) + "</p>"; return; }
    const asset = (r, name) => (r.assets || []).find(a => a.name === name);
    box.innerHTML = "<h3>🎵 Mere gaane</h3>" + (list.length ? "" : "<p class='muted small'>Abhi koi gaana nahi bana.</p>") +
      list.slice(0, 10).map((r, i) => {
        const mp4 = asset(r, "long.mp4"), mp3 = asset(r, "song.mp3"), thumb = asset(r, "thumbnail.jpg");
        return `<div class="card" data-song="${i}"><b>${esc(r.name || r.tag_name)}</b>
          ${mp4 ? `<video controls preload="none" playsinline style="width:100%;margin-top:6px" ${thumb ? `poster="${esc(thumb.browser_download_url)}"` : ""}
                   src="${esc(mp4.browser_download_url)}"></video>
                   <button class="btn primary" data-open="${i}">📱 Phone ke MP4 player mein kholo</button>` : "<p class='small'>MP4 nahi mila</p>"}
          ${mp3 ? `<button class="btn" data-mp3="${i}">🎧 MP3</button>` : ""}</div>`;
      }).join("");
    box.querySelectorAll("[data-open]").forEach(b => b.onclick = async () => {
      const r = list[+b.dataset.open], mp4 = asset(r, "long.mp4");
      if (!IS_APP) { openLink(mp4.browser_download_url); return; }
      b.disabled = true; const was = b.textContent; b.textContent = "⏳ Phone mein save ho raha hai…";
      try {
        const blob = await (await fetch(mp4.browser_download_url)).blob();
        if (!blob.size) throw new Error("khaali");
        const uri = await save(blob, "Gaana-" + r.id + ".mp4");
        if (uri) Native.openMedia(uri, "video/mp4");
      } catch (e) { openLink(mp4.browser_download_url); }     // the phone's browser downloads it instead
      finally { b.disabled = false; b.textContent = was; }
    });
    box.querySelectorAll("[data-mp3]").forEach(b => b.onclick = () => openLink(asset(list[+b.dataset.mp3], "song.mp3").browser_download_url));
  }

  // The 🎵 Music Studio screen (Tools → 🎵): own lyrics → full song; brother's keys card; the finished songs.
  function page() {
    $("#view").innerHTML = `<div class="wrap"><h2 style="margin:6px 0">🎵 Music Studio</h2>
      <div class="card" id="mform"></div><div id="mkeys"></div><div class="card" id="msongs"></div></div>`;
    const root = $("#mform");
    root.innerHTML = `<h3>✍️ Apne bol likhein → pura gaana</h3>
      <p class="small">Bol aap likhein ya Gemini se likhwaayein; Gemini tuk-lay sudhaarega, phir ACE-Step 1.5 Kaggle ke free GPU par pura gaana gaayega.
        MP3 + MP4 neeche <b>Mere gaane</b> mein aayenge (YouTube par nahi). 30–60 minute lagte hain.</p>
      <label class="field">Kya banana hai<select data-mkind><option value="bhajan">भजन</option><option value="aarti">आरती</option><option value="song">गाना</option></select></label>
      <label class="field">Gaane ka naam / vishay (zaroori nahi)<input data-mtitle maxlength="80" placeholder="jaise: माँ का प्यार, भोले तेरे दर पर"></label>
      <label class="field" data-mdeityf>Devta<input data-mdeity maxlength="60" placeholder="जैसे: शिव, हनुमान, दुर्गा"></label>
      <label class="field">Apne bol (har antara ke beech khaali line; mukhda dobara likhne ki zarurat nahi)
        <textarea data-mlyrics rows="12" maxlength="4000" placeholder="मुखड़ा…&#10;&#10;पहला अंतरा…&#10;&#10;दूसरा अंतरा…"></textarea></label>
      <p class="muted small" data-mcount>0 / 4000</p>
      <label class="field">Sangeet ki shaili (zaroori nahi)<input data-mstyle maxlength="200" placeholder="jaise: soft flute, female voice"></label>
      <label class="small"><input type="checkbox" data-mmine> Ye bol maine (ya hamare parivaar ne) khud likhe hain — kisi film ya doosre gaane se copy nahi</label>
      <p class="muted small">Bol khaali chhodenge to Gemini pura gaana khud likhega (gaane ke liye upar vishay likh dein). Video mein asli camera jaisi chaal aur focus hoga.</p>
      <button class="btn primary" data-mgo>🎵 Pura gaana banao</button>
      <p class="small" role="status" data-mstatus></p>`;
    const find = key => root.querySelector("[data-" + key + "]");
    const kind = find("mkind"), lyrics = find("mlyrics"), said = find("mstatus"), go = find("mgo");
    const draft = S.get("musicDraft", ""); if (draft) lyrics.value = draft;
    const sync = () => { find("mdeityf").hidden = kind.value === "song"; find("mcount").textContent = lyrics.value.length + " / 4000"; };
    kind.onchange = sync; lyrics.oninput = () => { S.set("musicDraft", lyrics.value); sync(); }; sync();
    go.onclick = async () => {
      const inputs = {kind: kind.value, title: find("mtitle").value.trim(), deity: kind.value === "song" ? "" : find("mdeity").value.trim(),
                      style: find("mstyle").value.trim(), lyrics: lyrics.value.trim()};
      if (inputs.kind !== "song" && !inputs.deity) { said.textContent = "Devta ka naam likhein."; return; }
      if (inputs.lyrics && !find("mmine").checked) { said.textContent = "Tick karein ki bol aapke apne likhe hain."; return; }
      go.disabled = true; said.textContent = "⏳ Bhej rahe hain…";
      try { await studio(inputs); S.del("musicDraft");
            said.textContent = "✅ Shuru ho gaya. 30–60 minute mein neeche 'Mere gaane' mein aayega (🔄 ke liye screen dobara kholein)."; }
      catch (e) { said.textContent = "❌ " + e.message; }
      finally { go.disabled = false; }
    };
    $("#mkeys").replaceWith(ChannelKeys.card("_SANATAN", "👩 पत्नी का चैनल: कथा + भजन/आरती"));
    songs($("#msongs"));
  }

  function mount(root) {
    root.innerHTML = `<h3>🎵 Music Studio — apne bol se pura gaana</h3>
      <p class="small">Bhajan, aarti ya gaana: bol likhiye, baaki sab automatic (Kaggle free GPU).</p>
      <button class="btn primary" data-mopen>🎵 Music Studio kholo</button><hr>
      <h3>🪔 Muft aarti video</h3>
      <p class="small">ACE Music mein ACE-Step v1.5 XL chunein. Idea mein devta ka naam, Hindi aarti, harmonium aur manjira likhein. MP3 download karke yahan chunein.</p>
      <button class="btn" data-ace>ACE Music kholo</button>
      <label class="field">Aarti recording<input type="file" accept="audio/*,.mp3" data-song></label>
      <label class="field">Mandir ya devta ki 1–6 tasveerein<input type="file" accept="image/*" multiple data-photos></label>
      <button class="btn primary" data-make>Phone par MP4 banao</button>
      <p class="small" role="status" data-status></p><button class="btn" data-play hidden>Video dekho</button>`;
    const find = key => root.querySelector("[data-" + key + "]");
    const status = find("status"), play = find("play"), button = find("make");
    find("mopen").onclick = () => App.go("music");
    find("ace").onclick = () => openLink("https://acemusic.ai/ace-step/");
    button.onclick = async () => {
      const file = find("song").files[0], photos = Array.from(find("photos").files);
      if (!file || !photos.length || photos.length > 6) { status.textContent = "Ek audio aur 1–6 tasveerein chunein."; return; }
      button.disabled = true; play.hidden = true;
      status.textContent = "Taiyari chal rahi hai. Video save hone tak yahi screen khuli rakhein.";
      try {
        if (IS_APP) Native.keepScreenOn(true);
        const video = await record(file, photos, status);
        status.textContent = "Video save ho rahi hai…";
        const uri = await save(video);
        status.textContent = "Aarti MP4 taiyar hai.";
        if (uri) { play.hidden = false; play.onclick = () => Native.openMedia(uri, "video/mp4"); }
      } catch (e) { status.textContent = "Video nahi bani: " + e.message; }
      finally { if (IS_APP) Native.keepScreenOn(false); button.disabled = false; }
    };
  }
  return {mount, page};
})();
