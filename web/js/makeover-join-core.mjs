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
