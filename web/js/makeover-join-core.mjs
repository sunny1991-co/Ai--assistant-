// A conservative, inexpensive boundary heuristic. It is not motion or semantic recognition.
export function compareFrames(a,b,width,height){
  if(!Number.isInteger(width)||!Number.isInteger(height)||width<=0||height<=0||a.length!==b.length||a.length!==width*height*4)throw Error("Invalid frames");
  let sum=0,edge=0,n=0,chroma=0;
  const gray=(v,i)=>(v[i]*0.299+v[i+1]*0.587+v[i+2]*0.114)/255;
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    const i=(y*width+x)*4,ya=gray(a,i),yb=gray(b,i);
    sum+=Math.abs(ya-yb);
    // Luminance-only comparison misses different colours at similar brightness.
    // Subtract luminance so a uniform exposure change does not count twice.
    for(let k=0;k<3;k++)chroma+=Math.abs((a[i+k]-b[i+k])/255-(ya-yb));
    if(x>0){edge+=Math.abs((gray(a,i)-gray(a,i-4))-(gray(b,i)-gray(b,i-4)));n++;}
    if(y>0){edge+=Math.abs((gray(a,i)-gray(a,i-4*width))-(gray(b,i)-gray(b,i-4*width)));n++;}
  }
  const difference=sum/(width*height)*.7+(n?edge/n:0)*.3;
  const colorDifference=chroma/(width*height*3);
  return {difference,colorDifference,warning:difference>.12||colorDifference>.18};
}
export function normalizationArgs(input,output,w,h){
  return ["-i",input,"-map","0:v:0","-an","-vf",`scale=${w}:${h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=${w}:${h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=24,format=yuv420p`,"-c:v","libx264","-preset","ultrafast","-crf","20","-threads","1","-video_track_timescale","24000","-movflags","+faststart",output];
}
export function concatArgs(withMusic){
  return ["-f","concat","-safe","1","-i","parts.txt",...(withMusic?["-stream_loop","-1","-i","music","-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","128k","-af","volume=0.35","-shortest"]:["-map","0:v:0","-c:v","copy","-an"]),"-movflags","+faststart","final.mp4"];
}

// Allow encoder frame rounding, but reject missing footage or truncated exports.
export function validOutputDuration(actual,expected){
  return Number.isFinite(actual)&&Number.isFinite(expected)&&expected>0&&Math.abs(actual-expected)<=0.35;
}


// Offline, curated prompt templates; no model calls, quota usage or video generation.
// Kept identical to makeover-topics.json (the app's 🎞️ card and the cloud narration read that file; a test checks).
export const makeoverTopics=[
  {id:"bedroom",label:"पुराना बेडरूम",title:"पुराने बेडरूम का नया रूप",room:"a compact Indian bedroom with one window on the left and the entrance on the right",steps:["Show the worn room, faded walls, cluttered bed and old curtains; begin clearing loose clutter.","Finish clearing clutter and repaint walls in warm ivory; retain the existing floor and window.","Replace the old bed and storage with practical light-oak furniture; retain the painted walls.","Install neutral curtains, warm ceiling lights and compact bedside decor; retain all finished work.","Reveal the fully renovated bedroom in a slow, wide camera sweep; do not add or move furniture."]},
  {id:"living",label:"पुराना लिविंग रूम",title:"पुराने लिविंग रूम का नया रूप",room:"an Indian living room with a rectangular layout, window at the back and fixed entrance on the right",steps:["Show faded walls, worn sofa and clutter; begin clearing loose items.","Finish decluttering, repair the existing walls and repaint them soft cream.","Replace worn seating with a compact contemporary sofa and add a low wooden table.","Install simple curtains, warm lighting and a neutral rug; retain the sofa and table.","Reveal the finished living room in a slow wide sweep with no further changes."]},
  {id:"kitchen",label:"छोटा किचन",title:"छोटे किचन का नया रूप",room:"a compact L-shaped Indian kitchen with a fixed sink, window and entrance",steps:["Show stained cabinets, worn backsplash and cluttered counters; begin clearing the worktop.","Finish cleaning the counters, restore the walls and replace the backsplash with pale tiles.","Refinish the cabinet fronts and install a durable countertop, retaining sink and plumbing positions.","Add under-cabinet lighting and organized utensils; keep all previous finishes.","Reveal the practical finished kitchen in a slow wide sweep with no further changes."]},
  {id:"balcony",label:"बालकनी",title:"बालकनी का नया रूप",room:"a small Indian apartment balcony with a fixed railing, door and city view",steps:["Show the dusty balcony, empty pots and clutter; begin removing loose clutter.","Finish cleaning and restore the walls and floor; preserve the railing and exterior view.","Install compact weather-resistant seating and a small table without blocking the door.","Add plants and warm outdoor lighting; preserve all previous changes.","Reveal the finished balcony in a slow wide sweep without changing the layout."]}
];
export function makeoverPrompts(topicId,ratio="portrait"){
  const topic=makeoverTopics.find(t=>t.id===topicId);
  if(!topic)throw Error("Unknown makeover topic");
  if(!["portrait","landscape"].includes(ratio))throw Error("Invalid aspect ratio");
  const aspect=ratio==="portrait"?"vertical 9:16":"horizontal 16:9";
  const shared="Photorealistic renovation video of "+topic.room+". "+aspect+", exactly 8 seconds, natural materials, realistic human-scale objects, no text overlays, no narration. Keep the full space visible with a wide-angle camera. Preserve room geometry, windows, doors, structural elements and lighting direction throughout.";
  return topic.steps.map((step,i)=>shared+" "+(i===0?"Begin with the original worn space.":"Use the supplied previous clip final frame as the exact first frame. Preserve all completed renovation details and match the camera pose at the cut.")+" "+step+" "+(i===4?"End on a stable wide final view.":"End on a stable wide frame, with no abrupt camera jump, for the next clip."));
}
