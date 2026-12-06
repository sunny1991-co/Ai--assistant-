import { chromium } from "playwright";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {execFileSync} from "node:child_process";
const adb=(...args)=>execFileSync("adb",args,{encoding:"utf8",timeout:20000}).trim();
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function pullDownload(name,dst,timeout=90000){
  const deadline=Date.now()+timeout;
  while(Date.now()<deadline){
    const paths=adb("shell","ls","-1","/sdcard/Download").split("\n");
    if(paths.includes(name)){
      const src="/sdcard/Download/"+name;
      const first=adb("shell","stat","-c","%s",src);
      await wait(1500);
      const second=adb("shell","stat","-c","%s",src);
      if(first===second&&Number(second)>0){
        adb("pull",src,dst);
        console.log("Android Downloads file verified:",name,second);
        return;
      }
    }
    await wait(1500);
  }
  throw Error("Android Downloads did not contain "+name);
}
console.log("Connect to Android Chrome via forwarded CDP");
const browser=await chromium.connectOverCDP("http://127.0.0.1:9222",{timeout:30000});
try{
  const context=browser.contexts()[0];
  assert.ok(context,"No Android Chrome context");
  const page=context.pages().find(p=>p.url().includes("makeover-join.html"))||context.pages()[0];
  assert.ok(page,"No Android Chrome tab");
  page.setDefaultTimeout(30000);
  page.on("pageerror",e=>console.error("ANDROID PAGE",e));
  page.on("console",m=>console.log("ANDROID",m.type(),m.text()));
  console.log("Open editor");
  await page.goto("http://127.0.0.1:8765/makeover-join.html",{timeout:30000,waitUntil:"domcontentloaded"});
  await page.locator("#files").waitFor();
  // Fixture transfer is loopback-only. Native file-picker interaction is not covered.
  console.log("Import five fixtures");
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
  // Use Chrome's normal Android download path, not Playwright's temporary download dir.
  const session=await context.newCDPSession(page);
  try{await session.send("Browser.setDownloadBehavior",{behavior:"default"});}catch(e){console.log("Default download behavior:",e.message);}
  adb("shell","mkdir","-p","/sdcard/Download");
  adb("shell","rm","-f","/sdcard/Download/Magic-Makeover-clip-1-end.png","/sdcard/Download/Magic-Makeover.mp4");
  console.log("Export PNG");
  await page.locator("#list li").first().getByRole("button",{name:"अगली क्लिप का Start Frame"}).click();
  await pullDownload("Magic-Makeover-clip-1-end.png","/tmp/makeover-android/start-frame.png");
  const png=await readFile("/tmp/makeover-android/start-frame.png");
  assert.equal(png.readUInt32BE(16),180);
  assert.equal(png.readUInt32BE(20),320);
  await page.locator("#check").click();
  await page.waitForFunction(()=>!document.querySelector("#check").disabled,{},{timeout:120000});
  console.log("Android seam review:",await page.locator("#status").textContent());
  assert.equal(await page.locator("#make").isEnabled(),true);
  console.log("Render MP4");
  await page.locator("#make").click();
  await page.waitForFunction(()=>!document.querySelector("#download").hidden||document.querySelector("#status").textContent.startsWith("वीडियो नहीं बनी"),{},{timeout:8*60*1000});
  console.log("Android result:",await page.locator("#status").textContent());
  assert.equal(await page.locator("#download").isVisible(),true);
  await page.locator("#download").click();
  await pullDownload("Magic-Makeover.mp4","/tmp/makeover-android/final.mp4");
}finally{
  await browser.close();
}
