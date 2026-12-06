"""Original devotional background for Katha: a slow bansuri-like melody (raga Bhupali notes) over a
veena-like plucked drone. Synthesized here; no recording or third-party music is used."""
import numpy as np

RATE = 48000
SA = 261.63
RATIO = {"S": 1, "R": 9 / 8, "G": 5 / 4, "P": 3 / 2, "D": 5 / 3, "S'": 2, "D,": 5 / 6, "P,": 3 / 4}
PHRASES = [
    [("S", 2), ("R", 1.5), ("G", 3), ("P", 1.5), ("G", 1.5), ("R", 1.5), ("S", 3)],
    [("D,", 1.5), ("S", 2), ("G", 2), ("P", 2), ("D", 3), ("P", 1.5), ("G", 1.5), ("R", 2), ("S", 4)],
    [("G", 2), ("P", 2), ("D", 2), ("S'", 3), ("D", 1.5), ("P", 1.5), ("G", 3)],
    [("P", 2), ("G", 1.5), ("R", 1.5), ("S", 2), ("D,", 2), ("P,", 1.5), ("S", 4)],
]

def _flute(rng, f, dur, amp=.16):
    t = np.arange(int(RATE * dur)) / RATE
    vib = 1 + .006 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / .6, 0, 1)      # vibrato grows in
    ph = 2 * np.pi * np.cumsum(f * vib) / RATE
    tone = np.sin(ph) + .25 * np.sin(2 * ph) + .08 * np.sin(3 * ph)
    breath = np.convolve(rng.normal(0, 1, len(t)), np.ones(40) / 40, "same") * .05
    env = np.minimum(1, t / .35) * np.clip((dur - t) / .6, 0, 1)
    return amp * env * (tone + breath * (.6 + .4 * np.sin(ph)))

def _pluck(rng, f, dur, amp=.22):
    """Karplus-Strong, vectorised one period at a time."""
    p = int(RATE / f)
    buf = rng.uniform(-1, 1, p)
    out = []
    for _ in range(int(RATE * dur) // p + 1):
        out.append(buf.copy())
        buf = .996 * .5 * (buf + np.roll(buf, -1))
    return amp * np.concatenate(out)[:int(RATE * dur)]

def make(path, seconds, seed=7):
    """Write a stereo-ready mono WAV of the given length (fades in and out)."""
    import soundfile
    rng = np.random.default_rng(seed)
    total = int(RATE * seconds)
    mix = np.zeros(total + RATE * 6)
    plucks = {f: _pluck(rng, f, 3.5) for f in (SA / 2, SA * 3 / 4, SA)}
    t0, k = 1.0, 0
    while t0 < seconds:
        for note, d in PHRASES[k % len(PHRASES)]:
            x = _flute(rng, SA * RATIO[note], d * 1.4)
            i = int(t0 * RATE)
            if i >= len(mix):
                break
            mix[i:i + len(x)] += x[:len(mix) - i]
            t0 += d * 1.4
        t0 += 3
        k += 1
    t = 0.0
    while t < seconds:                                # veena drone: Sa, Pa, high Sa
        for f, off in ((SA / 2, 0), (SA * 3 / 4, 1.6), (SA, 3.2)):
            i = int((t + off) * RATE)
            if i < len(mix):
                x = plucks[f]
                mix[i:i + len(x)] += x[:len(mix) - i]
        t += 6.4
    mix = mix[:total]
    n = np.arange(total)
    fade = np.minimum(1, np.minimum(n / (2 * RATE), (total - n) / (3 * RATE)))
    mix = mix * fade / (np.abs(mix).max() or 1) * .5
    soundfile.write(str(path), mix.astype(np.float32), RATE)
    return path
