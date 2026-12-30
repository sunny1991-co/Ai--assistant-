// node kumbh_cover.js PICTURE.jpg OUT.jpg "कुंभ" "2 जनवरी" "ये 78 मिनट|रुक जाइए" "9:49 से 11:07"   the daily cover: big date, one question, one strip
const {chromium}=require('playwright'),fs=require('fs');const [,,pic,out,a,b,c,d]=process.argv;const u=(f,t)=>`data:image/${t};base64,`+fs.readFileSync(f).toString('base64');
const L=u(__dirname+'/../channels/kumbh-logo.png','png');
const h=`<html><body style="margin:0;width:1280px;height:720px;overflow:hidden;position:relative;font-family:'Noto Sans Devanagari';font-weight:700;background:url(${u(pic,'jpeg')}) center/cover">
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(4,6,28,.88) 0%,rgba(4,6,28,.6) 42%,rgba(4,6,28,0) 68%)"></div>
<div style="position:absolute;left:50px;top:14px;font-size:150px;line-height:1.35;color:#ffd23c;white-space:nowrap;text-shadow:0 6px 10px #000,0 0 6px #000">${a} <span style="color:#fff">${b}</span></div>
<div style="position:absolute;left:50px;top:246px;font-size:112px;line-height:1.36;color:#fff;text-shadow:0 5px 9px #000,0 0 5px #000">${c.replace('|','<br>')}</div>
<div style="position:absolute;left:50px;top:578px;padding:0 36px;font-size:72px;line-height:112px;height:108px;border-radius:18px;background:#cc1f1f;color:#fff;box-shadow:0 6px 12px #000">${d}</div>
<img src="${L}" style="position:absolute;right:28px;bottom:28px;width:116px;border-radius:50%"></body></html>`;
(async()=>{const B=await chromium.launch();const p=await B.newPage({viewport:{width:1280,height:720}});await p.setContent(h);await p.waitForTimeout(400);await p.screenshot({path:out,type:'jpeg',quality:93});await B.close()})();
