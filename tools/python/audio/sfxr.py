"""sfxr 합성기(jsfxr 를 파이썬으로 옮긴 것) — 효과음을 파일 없이 숫자로 만든다.

출처: https://github.com/chr15m/jsfxr (The Unlicense, 퍼블릭 도메인). 원래 sfxr 은 DrPetter(Tomas Pettersson).
SoundEffect.init / initForRepeat / getRawBuffer 를 줄 단위로 옮겼다. 다른 점:
 - 잡음은 random.Random(씨앗) 으로 만든다(같은 씨앗이면 같은 소리 — 다시 만들어도 파일이 바뀌지 않는다).
 - 표본을 16비트로 자르지 않고 부동소수로 돌려준다(겹치기·크기 맞추기는 build_sfx.py 가 한다).
변수의 뜻과 범위는 jsfxr 의 Params 와 같다(0~1, SIGNED 는 -1~1).
"""
import math
import random

SQUARE, SAWTOOTH, SINE, NOISE = 0, 1, 2, 3
OVERSAMPLING = 8

DEFAULTS = dict(
    wave_type=SQUARE,
    p_env_attack=0.0, p_env_sustain=0.3, p_env_punch=0.0, p_env_decay=0.4,
    p_base_freq=0.3, p_freq_limit=0.0, p_freq_ramp=0.0, p_freq_dramp=0.0,
    p_vib_strength=0.0, p_vib_speed=0.0,
    p_arp_mod=0.0, p_arp_speed=0.0,
    p_duty=0.0, p_duty_ramp=0.0,
    p_repeat_speed=0.0,
    p_pha_offset=0.0, p_pha_ramp=0.0,
    p_lpf_freq=1.0, p_lpf_ramp=0.0, p_lpf_resonance=0.0,
    p_hpf_freq=0.0, p_hpf_ramp=0.0,
    sound_vol=0.5, sample_rate=44100,
)


def params(**kw):
    p = dict(DEFAULTS)
    for k, v in kw.items():
        key = k if k in p else "p_" + k
        assert key in p, "모르는 변수: " + k
        p[key] = v
    return p


def mutate(p, rng, amount=0.05):
    """jsfxr 의 mutate: 몇몇 값을 ±amount 만큼 흔든다(같은 소리의 변형 2~3개를 만들 때)."""
    q = dict(p)
    for k in ("p_base_freq", "p_freq_ramp", "p_env_sustain", "p_env_decay", "p_env_punch", "p_lpf_freq", "p_hpf_freq", "p_duty"):
        if rng.random() < 0.5:
            q[k] = q[k] + (rng.random() * 2 - 1) * amount
    for k in ("p_base_freq", "p_env_sustain", "p_env_decay", "p_lpf_freq", "p_hpf_freq", "p_duty", "p_env_punch"):
        q[k] = min(1.0, max(0.0, q[k]))
    q["p_freq_ramp"] = min(1.0, max(-1.0, q["p_freq_ramp"]))
    return q


def render(ps, seed=1):
    """sfxr 한 소리를 부동소수 표본 목록으로(44100Hz). jsfxr getRawBuffer 와 같은 순서로 계산한다."""
    rng = random.Random(seed)
    # --- init ---
    wave = int(ps["wave_type"])
    fltw = math.pow(ps["p_lpf_freq"], 3) * 0.1
    enable_lpf = ps["p_lpf_freq"] != 1
    fltw_d = 1 + ps["p_lpf_ramp"] * 0.0001
    fltdmp = 5 / (1 + math.pow(ps["p_lpf_resonance"], 2) * 20) * (0.01 + fltw)
    if fltdmp > 0.8:
        fltdmp = 0.8
    flthp = math.pow(ps["p_hpf_freq"], 2) * 0.1
    flthp_d = 1 + ps["p_hpf_ramp"] * 0.0003
    vib_speed = math.pow(ps["p_vib_speed"], 2) * 0.01
    vib_amp = ps["p_vib_strength"] * 0.5
    env_len = [math.floor(ps["p_env_attack"] ** 2 * 100000), math.floor(ps["p_env_sustain"] ** 2 * 100000),
               math.floor(ps["p_env_decay"] ** 2 * 100000)]
    punch = ps["p_env_punch"]
    fl_off = math.pow(ps["p_pha_offset"], 2) * 1020 * (-1 if ps["p_pha_offset"] < 0 else 1)
    fl_slide = math.pow(ps["p_pha_ramp"], 2) * (-1 if ps["p_pha_ramp"] < 0 else 1)
    repeat_time = 0 if ps["p_repeat_speed"] == 0 else math.floor(math.pow(1 - ps["p_repeat_speed"], 2) * 20000 + 32)
    gain = math.exp(ps["sound_vol"]) - 1
    summands = max(1, 44100 // int(ps["sample_rate"]))

    def for_repeat():
        st = {}
        st["period"] = 100 / (ps["p_base_freq"] ** 2 + 0.001)
        st["period_max"] = 100 / (ps["p_freq_limit"] ** 2 + 0.001)
        st["cutoff"] = ps["p_freq_limit"] > 0
        st["period_mult"] = 1 - math.pow(ps["p_freq_ramp"], 3) * 0.01
        st["period_mult_slide"] = -math.pow(ps["p_freq_dramp"], 3) * 0.000001
        st["duty"] = 0.5 - ps["p_duty"] * 0.5
        st["duty_slide"] = -ps["p_duty_ramp"] * 0.00005
        st["arp_mult"] = 1 - ps["p_arp_mod"] ** 2 * 0.9 if ps["p_arp_mod"] >= 0 else 1 + ps["p_arp_mod"] ** 2 * 10
        st["arp_time"] = 0 if ps["p_arp_speed"] == 1 else math.floor(math.pow(1 - ps["p_arp_speed"], 2) * 20000 + 32)
        st["since"] = 0
        return st

    s = for_repeat()
    fltp = fltdp = fltphp = 0.0
    noise = [rng.random() * 2 - 1 for _ in range(32)]
    stage, elapsed = 0, 0
    vib_phase = 0.0
    phase, ipp = 0, 0
    flbuf = [0.0] * 1024
    out = []
    ssum, nsum = 0.0, 0
    t = 0
    while True:
        if repeat_time != 0:
            s["since"] += 1
            if s["since"] >= repeat_time:
                s = for_repeat()
        if s["arp_time"] != 0 and t >= s["arp_time"]:
            s["arp_time"] = 0
            s["period"] *= s["arp_mult"]
        s["period_mult"] += s["period_mult_slide"]
        s["period"] *= s["period_mult"]
        if s["period"] > s["period_max"]:
            s["period"] = s["period_max"]
            if s["cutoff"]:
                break
        rf = s["period"]
        if vib_amp > 0:
            vib_phase += vib_speed
            rf = s["period"] * (1 + math.sin(vib_phase) * vib_amp)
        iperiod = max(OVERSAMPLING, math.floor(rf))
        s["duty"] = min(0.5, max(0.0, s["duty"] + s["duty_slide"]))
        elapsed += 1
        if elapsed > env_len[stage]:
            elapsed = 0
            stage += 1
            if stage > 2:
                break
        envf = elapsed / env_len[stage] if env_len[stage] else 0.0
        if stage == 0:
            env = envf
        elif stage == 1:
            env = 1 + (1 - envf) * 2 * punch
        else:
            env = 1 - envf
        fl_off += fl_slide
        iphase = min(1023, abs(math.floor(fl_off)))
        if flthp_d != 0:
            flthp = min(0.1, max(0.00001, flthp * flthp_d))
        sample = 0.0
        for _ in range(OVERSAMPLING):
            phase += 1
            if phase >= iperiod:
                phase %= iperiod
                if wave == NOISE:
                    noise = [rng.random() * 2 - 1 for _ in range(32)]
            fp = phase / iperiod
            if wave == SQUARE:
                sub = 0.5 if fp < s["duty"] else -0.5
            elif wave == SAWTOOTH:
                d = s["duty"]
                sub = (-1 + 2 * fp / d) if fp < d else (1 - 2 * (fp - d) / (1 - d))
            elif wave == SINE:
                sub = math.sin(fp * 2 * math.pi)
            else:
                sub = noise[math.floor(phase * 32 / iperiod)]
            pp = fltp
            fltw = min(0.1, max(0.0, fltw * fltw_d))
            if enable_lpf:
                fltdp += (sub - fltp) * fltw
                fltdp -= fltdp * fltdmp
            else:
                fltp = sub
                fltdp = 0.0
            fltp += fltdp
            fltphp += fltp - pp
            fltphp -= fltphp * flthp
            sub = fltphp
            flbuf[ipp & 1023] = sub
            sub += flbuf[(ipp - iphase + 1024) & 1023]
            ipp = (ipp + 1) & 1023
            sample += sub * env
        t += 1
        ssum += sample
        nsum += 1
        if nsum < summands:
            continue
        sample = ssum / summands
        ssum, nsum = 0.0, 0
        out.append(sample / OVERSAMPLING * gain)
    return out
