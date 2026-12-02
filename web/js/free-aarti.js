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

  async function save(video) {
    const name = "Aarti-" + Date.now() + ".mp4";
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

  function mount(root) {
    root.innerHTML = `<h3>🪔 Muft aarti video</h3>
      <p class="small">ACE Music mein ACE-Step v1.5 XL chunein. Idea mein devta ka naam, Hindi aarti, harmonium aur manjira likhein. MP3 download karke yahan chunein.</p>
      <button class="btn" data-ace>ACE Music kholo</button>
      <label class="field">Aarti recording<input type="file" accept="audio/*,.mp3" data-song></label>
      <label class="field">Mandir ya devta ki 1–6 tasveerein<input type="file" accept="image/*" multiple data-photos></label>
      <button class="btn primary" data-make>Phone par MP4 banao</button>
      <p class="small" role="status" data-status></p><button class="btn" data-play hidden>Video dekho</button>`;
    const find = key => root.querySelector("[data-" + key + "]");
    const status = find("status"), play = find("play"), button = find("make");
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
  return {mount};
})();
