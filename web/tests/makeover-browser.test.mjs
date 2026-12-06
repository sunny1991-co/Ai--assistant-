import {chromium} from "playwright";
import assert from "node:assert/strict";
const browser=await chromium.launch({headless:true});
try{
  const page=await browser.newPage({acceptDownloads:true,viewport:{width:390,height:844}});
  page.on("pageerror",e=>console.error("PAGE",e));
  await page.goto("http://127.0.0.1:8765/makeover-join.html");
  const dir="/tmp/makeover-test/";
  const files=[1,2,3,4,5].map(i=>dir+"clip-"+i+".mp4");
  await page.locator("#files").setInputFiles([...files.slice(0,4),dir+"mismatch.mp4"]);
  await page.locator("#check").click();
  await page.waitForFunction(()=>document.querySelector("#overrideLabel").hidden===false,{},{timeout:90000});
  assert.equal(await page.locator("#make").isDisabled(),true);
  await page.locator("#list li").last().getByText("हटाएँ",{exact:true}).click();
  await page.locator("#files").setInputFiles(files[4]);
  await page.locator("#check").click();
  await page.waitForFunction(()=>!document.querySelector("#make").disabled,{},{timeout:90000});
  assert.equal(await page.locator("#pairs .pair").count(),4);
  await page.locator("#music").setInputFiles(dir+"music.m4a");
  await page.locator("#make").click();
  await page.waitForFunction(()=>!document.querySelector("#download").hidden||document.querySelector("#status").textContent.startsWith("वीडियो नहीं बनी"),{},{timeout:12*60*1000});
  console.log(await page.locator("#status").textContent());
  assert.equal(await page.locator("#download").isVisible(),true);
  const downloaded=page.waitForEvent("download");
  await page.locator("#download").click();
  await (await downloaded).saveAs(dir+"final.mp4");
}finally{await browser.close();}
