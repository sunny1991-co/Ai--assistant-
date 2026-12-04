// Offline contract tests; no API calls or video rendering.
const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
(async()=>{
  const calls=[];
  const ctx={IS_APP:true, nativeCall:async(bridge,method,url)=>{
    calls.push(url);
    const u=new URL(url);
    const q=u.searchParams.get("q");
    return {status:200,text:JSON.stringify([q,[q+" test","common topic",""]])};
  },URL,console};
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync("web/js/trends.js","utf8")+"\nthis.trends=Trends;",ctx);
  const result=await ctx.trends.discovery(["gold India","gold India","science","farming","extra"]);
  assert.equal(calls.length,6);
  assert.equal(result[0].q,"common topic");
  assert.match(result[0].where,/YouTube/);
  assert.match(result[0].where,/Google/);
  assert.ok(result.length<=10);
  assert.ok(calls.every(x=>!x.includes("&key=")));
  const empty=await ctx.trends.discovery([""," "]);
  assert.equal(empty.length,0);
  const khoj=fs.readFileSync("web/js/khoj.js","utf8");
  assert.ok(khoj.includes('inputs: { topic: t, auto_video:auto?"true":"false" }'));
  assert.ok(khoj.includes('$("#ktopic").value=item.q'));
  console.log("Khoji offline discovery contract OK");
})().catch(e=>{console.error(e);process.exitCode=1;});
