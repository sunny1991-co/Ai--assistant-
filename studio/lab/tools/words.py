import sys,subprocess,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel(sys.argv[2] if len(sys.argv)>2 else "small",device="cpu",compute_type="int8",cpu_threads=4)
s,_=m.transcribe(np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",sys.argv[1],"-ar","16000","-ac","1","-f","f32le","-"]),np.float32),language="hi",word_timestamps=True,beam_size=3)
for x in s:
    print(" ".join(f"{w.word.strip()}[{w.start:.2f}-{w.end:.2f} {w.probability:.2f}]" for w in x.words))
