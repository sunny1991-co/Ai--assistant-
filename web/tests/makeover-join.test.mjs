import assert from "node:assert/strict";
import {compareFrames,normalizationArgs,concatArgs,validOutputDuration,makeoverTopics,makeoverPrompts} from "../js/makeover-join-core.mjs";
const sample=x=>Uint8ClampedArray.from([x,x,x,255,x,x,x,255,x,x,x,255,x,x,x,255]);
assert.equal(compareFrames(sample(50),sample(50),2,2).warning,false);
assert.equal(compareFrames(sample(50),sample(55),2,2).warning,false);
assert.equal(compareFrames(sample(0),sample(255),2,2).warning,true);
assert.throws(()=>compareFrames(sample(0),sample(0),5,5));
const rgb=(r,g,b)=>Uint8ClampedArray.from(Array.from({length:4},()=>[r,g,b,255]).flat());
const hueJump=compareFrames(rgb(255,0,0),rgb(0,130,0),2,2);
assert.ok(hueJump.difference<.01,"Fixture must have almost equal brightness");
assert.ok(hueJump.colorDifference>.18);
assert.equal(hueJump.warning,true);
assert.equal(compareFrames(rgb(130,100,80),rgb(135,105,85),2,2).warning,false);
assert.equal(compareFrames(rgb(130,100,80),rgb(135,98,83),2,2).warning,false);
assert.equal(compareFrames(rgb(255,0,0),rgb(255,0,0),2,2).warning,false);
assert.throws(()=>compareFrames(new Uint8ClampedArray(),new Uint8ClampedArray(),0,0));
assert.match(normalizationArgs("in","out",720,1280).join(" "),/pad=720:1280/);
assert.ok(concatArgs(false).includes("-an"));
assert.ok(concatArgs(true).includes("-shortest"));
assert.equal(validOutputDuration(40,40),true);
assert.equal(validOutputDuration(40.125,40),true);
assert.equal(validOutputDuration(39.5,40),false);
assert.equal(validOutputDuration(32,40),false);
assert.equal(validOutputDuration(48,40),false);
assert.equal(validOutputDuration(NaN,40),false);
assert.equal(validOutputDuration(0,0),false);
for(const topic of makeoverTopics){
  for(const ratio of ["portrait","landscape"]){
    const prompts=makeoverPrompts(topic.id,ratio);
    assert.equal(prompts.length,5);
    assert.equal(new Set(prompts).size,5);
    for(const [i,prompt] of prompts.entries()){
      assert.ok(prompt.includes(topic.room));
      assert.ok(prompt.includes("exactly 8 seconds"));
      assert.ok(prompt.includes(ratio==="portrait"?"vertical 9:16":"horizontal 16:9"));
      assert.equal(prompt.includes("previous clip final frame"),i>0);
    }
  }
}
assert.throws(()=>makeoverPrompts("invalid"));
assert.throws(()=>makeoverPrompts("bedroom","invalid"));
{
  const {readFileSync}=await import("node:fs");
  const shared=JSON.parse(readFileSync(new URL("../js/makeover-topics.json",import.meta.url),"utf8"));
  assert.deepEqual(shared,makeoverTopics.map(({id,label,title,room,steps})=>({id,label,title,room,steps})));
  for(const topic of makeoverTopics)assert.match(topic.title,/[\u0900-\u097F]/);
}
console.log("Makeover core checks passed");
