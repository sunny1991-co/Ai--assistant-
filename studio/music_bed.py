"""Original background music, synthesized here (no recording or third-party music).
Katha (make): devotional bed, a slow bansuri-like melody (raga Bhupali notes) over a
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

def make_upbeat(path, seconds, seed=11, bpm=104):
    """Makeover: a light, happy groove: soft kick, shaker, claps and a plucked major-pentatonic riff."""
    import soundfile
    rng = np.random.default_rng(seed)
    total = int(RATE * seconds)
    mix = np.zeros(total + RATE * 4)
    beat = 60 / bpm
    t = np.arange(int(RATE * .35)) / RATE
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 9) * .55
    noise = rng.normal(0, 1, int(RATE * .06))
    shaker = np.convolve(noise, [1, -1], "same") * np.exp(-np.arange(len(noise)) / RATE * 60) * .07
    clap = rng.normal(0, 1, int(RATE * .12)) * np.exp(-np.arange(int(RATE * .12)) / RATE * 35) * .12
    riff = [("S'", 1), ("D", .5), ("P", .5), ("G", 1), ("P", 1), ("R", .5), ("G", .5), ("S", 1), ("P,", 1)]
    plucks = {}
    def put(x, at):
        i = int(at * RATE)
        if i < len(mix):
            mix[i:i + len(x)] += x[:len(mix) - i]
    n = 0
    while n * beat < seconds:
        at = n * beat
        if n % 2 == 0:
            put(kick, at)
        else:
            put(clap, at)
        put(shaker, at + beat / 2)
        n += 1
    at, k = 0.0, 0
    while at < seconds:
        note, d = riff[k % len(riff)]
        f = SA * RATIO[note]
        if f not in plucks:
            plucks[f] = _pluck(rng, f, 1.2, amp=.18)
        put(plucks[f], at)
        at += d * beat
        k += 1
    mix = mix[:total]
    idx = np.arange(total)
    fade = np.minimum(1, np.minimum(idx / RATE, (total - idx) / (2 * RATE)))
    mix = mix * fade / (np.abs(mix).max() or 1) * .5
    soundfile.write(str(path), mix.astype(np.float32), RATE)
    return path

# ---------- Rashifal: a chanted ॐ and a temple bell, both synthesized here (no recording) ----------
def _formants(freqs, peaks):
    """Spectral envelope from (centre, bandwidth, gain) resonances."""
    env = np.zeros_like(freqs, dtype=float)
    for c, bw, g in peaks:
        env += g / (1 + ((freqs - c) / (bw / 2)) ** 2)
    return env

def om(seconds=2.6, f0=118.0, seed=3):
    """A deep, chanted 'ओ…म्': a voiced source shaped first by the vowel ओ, then by the closed-lip म hum.
    A deep octave below gives the temple-chant body; a hall-like tail follows."""
    rng = np.random.default_rng(seed)
    n = int(RATE * seconds)
    t = np.arange(n) / RATE
    o_vowel = ((450, 90, 1.0), (800, 110, .55), (2830, 200, .06))
    m_hum = ((250, 70, 1.0), (1150, 300, .04), (2200, 400, .015))
    blend = np.clip((t / seconds - .3) / .2, 0, 1)                 # ओ for the first third, then म्
    env = np.minimum(1, t / .18) * np.clip((seconds - t) / .7, 0, 1)
    out = np.zeros(n)
    for detune, amp in ((1.0, 1.0), (.5, .45)):   # with a deep octave below (exact, so no beating)
        f = f0 * detune * (1 + .004 * np.sin(2 * np.pi * 4.6 * t + rng.uniform(0, 6)))
        ph = 2 * np.pi * np.cumsum(f) / RATE
        for h in range(1, 81):
            fh = f0 * detune * h
            if fh > 5000 or h > 80:
                break
            a = ((1 - blend) * _formants(np.array([fh]), o_vowel)[0] + blend * _formants(np.array([fh]), m_hum)[0]) / h ** .6
            out += amp * a * np.sin(h * ph)
    out *= env
    tail = np.exp(-np.arange(int(RATE * 1.6)) / (RATE * .45)) * rng.normal(0, 1, int(RATE * 1.6))
    size = n + len(tail)
    wet = np.fft.irfft(np.fft.rfft(out, size) * np.fft.rfft(tail, size), size)[:n + RATE]
    wet /= np.abs(wet).max() or 1
    mix = np.concatenate([out / (np.abs(out).max() or 1), np.zeros(RATE)]) + .3 * wet
    return mix / (np.abs(mix).max() or 1)

def bell(seconds=3.0, f=760.0):
    """Temple ghanti: inharmonic partials with long, different decays."""
    t = np.arange(int(RATE * seconds)) / RATE
    x = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f * r * t) for r, a, d in
            ((.5, .5, 1.6), (1, 1, 1.2), (2.0, .5, .7), (2.76, .35, .45), (5.4, .2, .25), (8.9, .1, .12)))
    x *= np.minimum(1, t / .003)
    return x / np.abs(x).max()

def rashifal_bed(path, seconds, om_at=(), chimes_at=()):
    """Bansuri-veena bed (as in Katha) + soft tanpura drone; ॐ chant and a bell at each time in om_at;
    a light, festive pair of small bells at each time in chimes_at (the birthday special)."""
    import soundfile, tempfile, os
    with tempfile.TemporaryDirectory() as tmp:
        make(os.path.join(tmp, "b.wav"), seconds, seed=21)
        bed, _ = soundfile.read(os.path.join(tmp, "b.wav"))
    n = len(bed)
    t = np.arange(n) / RATE
    drone = sum(a * np.sin(2 * np.pi * f * t) * (.6 + .4 * np.sin(2 * np.pi * lfo * t))
                for f, a, lfo in ((SA / 2, .5, .09), (SA * 3 / 4, .3, .13), (SA, .25, .07)))
    bed = bed + .08 * drone / np.abs(drone).max()
    chant = np.zeros(n)
    for at in om_at:
        i = int(at * RATE)
        for sig, gain, lag in ((om(1.9), .9, .15), (bell(), .35, 0)):
            j = i + int(lag * RATE)
            if j < n:
                chant[j:j + len(sig)] += gain * sig[:n - j]
    for at in chimes_at:
        for f, lag in ((1320.0, 0), (1760.0, .22), (1320.0, .5)):
            sig = bell(1.6, f)
            j = int((at + lag) * RATE)
            if j < n:
                chant[j:j + len(sig)] += .22 * sig[:n - j]
    soundfile.write(str(path), np.stack([bed, chant], 1).astype(np.float32), RATE)   # ch0 bed, ch1 ॐ + bell
    return path


def make_epic(path, seconds, seed=21, bpm=92):
    """Battle bed for the देव-असुर kathas (original, synthesized): deep war drums (a falling sine thump with a
    skin noise), a low drone on Sa and Pa that swells, and a bell-like strike every four bars."""
    import soundfile
    rng = np.random.default_rng(seed)
    total = int(RATE * (seconds + 2))
    mix = np.zeros(total)
    t = np.arange(total) / RATE
    swell = np.clip(t / max(seconds, 1), 0, 1)
    for f, a in ((SA / 4, .07), (SA * 3 / 8, .05), (SA / 2, .03)):         # Sa, Pa, Sa: the drone
        ph = 2 * np.pi * f * t
        mix += a * (.6 + .4 * swell) * (np.sin(ph) + .3 * np.sin(2 * ph) + .12 * np.sin(3 * ph))
    beat = 60 / bpm
    hit_t = np.arange(int(RATE * 1.2)) / RATE
    def drum(f0, amp, decay):
        f = f0 * (1 + 1.6 * np.exp(-hit_t * 28))
        body = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-hit_t * decay)
        skin = np.convolve(rng.normal(0, 1, len(hit_t)), np.ones(12) / 12, "same") * np.exp(-hit_t * 40)
        return amp * (body + .35 * skin)
    big, mid = drum(52, .55, 5.5), drum(88, .32, 9)
    pattern = [(0, big), (1.5, mid), (2, big), (3, mid), (3.5, mid)]         # a dhol-nagada like gait
    bar = 4 * beat
    k = 0
    while k * bar < seconds:
        for at, snd in pattern:
            i = int(RATE * (k * bar + at * beat))
            if i < total:
                n = min(len(snd), total - i)
                mix[i:i + n] += snd[:n] * (.7 + .3 * swell[i])
        if k % 4 == 3:
            b = bell(2.5, 523.25) * .12
            i = int(RATE * (k * bar + 3.5 * beat))
            n = max(0, min(len(b), total - i))
            mix[i:i + n] += b[:n]
        k += 1
    mix = mix[:int(RATE * seconds)]
    fade = int(RATE * 1.5)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix /= max(1e-6, np.abs(mix).max()) / .8
    soundfile.write(str(path), mix.astype(np.float32), RATE)
    return path
