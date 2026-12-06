import { _android } from "playwright";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const devices=await _android.devices();
assert.ok(devices.length,"No Android emulator");
const device=devices[0];
console.log("Android device:",device.model());
let context;
try{
  context=await device.launchBrowser({acceptDownloads:true});
  const page=await context.newPage();
  page.on("pageerror",e=>console.error("ANDROID PAGE",e));
  page.on("console",m=>console.log("ANDROID",m.type(),m.text()));
  await page.goto("http://127.0.0.1:8765/makeover-join.html");
  // Feed real MP4 files over a loopback-only fixture server; no external uploads.
  // Native Android file-picker interaction is not covered by this automated input.
  await page.evaluate(async()=>{
    const transfer=new DataTransfer();
    for(let i=1;i<=5;i++){
      const name="clip-"+i+".mp4";
      const r=await fetch("./android-fixtures/"+name);
      if(!r.ok)throw Error("Missing fixture "+name);
      transfer.items.add(new File([await r.arrayBuffer()],name,{type:"video/mp4"}));
    }
    const input=document.querySelector("#files");
    input.files=transfer.files;
    input.dispatchEvent(new Event("change",{bubbles:true}));
  });
  assert.equal(await page.locator("#list li").count(),5);
  const pngEvent=page.waitForEvent("download",{timeout:60000});
  await page.locator("#list li").first().getByRole("button",{name:"अगली क्लिप का Start Frame"}).click();
  await (await pngEvent).saveAs("/tmp/makeover-android/start-frame.png");
  const png=await readFile("/tmp/makeover-android/start-frame.png");
  assert.equal(png.readUInt32BE(16),180);
  assert.equal(png.readUInt32BE(20),320);
  await page.locator("#check").click();
  await page.waitForFunction(()=>!document.querySelector("#check").disabled,{},{timeout:120000});
  console.log("Android seam review:",await page.locator("#status").textContent());
  assert.equal(await page.locator("#make").isEnabled(),true);
  await page.locator("#make").click();
  await page.waitForFunction(()=>!document.querySelector("#download").hidden||document.querySelector("#status").textContent.startsWith("वीडियो नहीं बनी"),{},{timeout:15*60*1000});
  console.log("Android result:",await page.locator("#status").textContent());
  assert.equal(await page.locator("#download").isVisible(),true);
  const mp4Event=page.waitForEvent("download",{timeout:60000});
  await page.locator("#download").click();
  await (await mp4Event).saveAs("/tmp/makeover-android/final.mp4");
}finally{
  if(context)await context.close();
  await device.close();
}
