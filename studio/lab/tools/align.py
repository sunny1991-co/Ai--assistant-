"""align.py: when is each word spoken? The free Whisper model hears the voice with word times; our own words are laid on them letter by letter.
words(x,sr,lines) with lines=[(start,end,text)] -> [(start,end,word)]; a line it cannot follow stays whole."""
import difflib,hashlib,json,os,re,numpy as np
_M=None
norm=lambda t:re.sub(r"[^\u0900-\u0963\u0970-\u097f]","",t.replace("़","").replace("ँ","ं"))
def words(x,sr,lines):
    global _M
    key="al_"+hashlib.md5(x.astype(np.float32).tobytes()+repr(lines).encode()).hexdigest()[:12]+".json"      # the same voice is heard only once
    if os.path.exists(key): return [tuple(q) for q in json.load(open(key))]
    try:
        import cv2; from faster_whisper import WhisperModel
        if _M is None: _M=WhisperModel("small",compute_type="int8",cpu_threads=4)
        n=int(len(x)*16000/sr); a=np.interp(np.arange(n)*sr/16000,np.arange(len(x)),np.convolve(x,np.ones(3)/3,"same")).astype(np.float32); a=a*(.12/(np.sqrt(np.mean(a[np.abs(a)>.02]**2))+1e-6))
    except Exception as e: print("align: off",repr(e)[:120]); return lines
    out=[]; ok=0
    for t0,t1,txt in lines:
        W=txt.split(); c=a[max(0,int((t0-.12)*16000)):int((t1+.12)*16000)]; base=max(0,t0-.12)
        if len(W)<2 or len(c)<4000: out.append((t0,t1,txt)); continue
        r,_=_M.transcribe(np.concatenate([c,np.zeros(8000,np.float32)]),language="hi",word_timestamps=True,initial_prompt=txt,beam_size=2,condition_on_previous_text=False)
        ch="";ct=[]
        for s in r:
            for w in s.words:
                k=norm(w.word)
                for j in range(len(k)): ct.append((base+w.start+(w.end-w.start)*j/len(k),base+w.start+(w.end-w.start)*(j+1)/len(k)))
                ch+=k
        own="".join(norm(w) for w in W); m=difflib.SequenceMatcher(None,own,ch,autojunk=False); B=[b for b in m.get_matching_blocks() if b.size]
        if not own or sum(b.size for b in B)/len(own)<.55: out.append((t0,t1,txt)); continue
        P=[0];Q=[t0]
        for b in B: P+=[b.a+.01,b.a+b.size]; Q+=[ct[b.b][0],ct[b.b+b.size-1][1]]
        P.append(len(own)+.01); Q.append(t1); Q=np.clip(np.maximum.accumulate(Q),t0,t1); pos=0; e=[t0]
        for w in W: pos+=len(norm(w)); e.append(float(np.interp(pos,P,Q)))
        e[-1]=t1
        if min(np.diff(e))<.04: out.append((t0,t1,txt)); continue
        ok+=1; out+=[(e[k],e[k+1],w) for k,w in enumerate(W)]
    print("align: words found in",ok,"of",len(lines),"lines"); json.dump(out,open(key,"w"),ensure_ascii=False); return out
