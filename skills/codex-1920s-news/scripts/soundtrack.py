"""Mix an aligned voice stem with a licensed theme, or check the encoded result."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np

RATE = 48000


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def decode(path, length=None, rate=RATE):
    cut = ["-t", str(length)] if length is not None else []
    data = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),*cut,"-map","0:a:0",
                                    "-ac","2","-ar",str(rate),"-f","f32le","-"])
    return np.frombuffer(data, dtype="<f4").reshape(-1, 2)


def loud(path, seconds=None):
    cut = ["-t", str(seconds)] if seconds is not None else []
    run = subprocess.run(["ffmpeg","-nostats","-i",str(path),*cut,"-map","0:a:0","-af",
                          "ebur128=framelog=verbose","-f","null","-"],capture_output=True,check=True)
    return integrated(run)


def integrated(run):
    return float(re.findall(rb"I:\s+([-\d.]+) LUFS", run.stderr)[-1])


def similarity(a, b):
    x, y = a.ravel(), b.ravel()
    return round(float(np.dot(x,y) / max(float(np.linalg.norm(x)*np.linalg.norm(y)), 1e-12)), 5)


def save(path, pcm):
    subprocess.run(["ffmpeg","-v","error","-n","-ar",str(RATE),"-ac","2","-f","f32le",
                    "-i","-","-c:a","pcm_s24le",str(path)],input=pcm.astype("<f4").tobytes(),check=True)


def mix(root, tl, source, gap):
    audio = root/"audio"
    voice = audio/"voice-stem.wav"
    music, result, report = audio/"music-stem.wav", audio/"mix.wav", root/"work/audio-mix.json"
    for file in [music, result, report]:
        if file.exists():
            raise FileExistsError(f"Use a fresh revision. Refusing to replace {file}")
    v = decode(voice)
    duration = len(v)/RATE
    if abs(duration-tl["dur"]) > 1/48 or duration < tl["voice_start"]+1.05:
        raise ValueError("Use a full-length aligned voice stem, including silent intro and tail")
    raw = decode(source, duration)[:len(v)]
    if len(raw) != len(v):
        raise ValueError("Source too short. Plan a phase-matched musical edit separately.")
    t = np.arange(len(v))/RATE
    def ramp(a,b):
        return .5-.5*np.cos(np.pi*np.clip((t-a)/(b-a),0,1))
    start = tl["voice_start"]
    level = loud(voice)
    if level < -50:
        raise ValueError("Voice stem is silent or far below reference")
    if not .5 < start < duration or not 0 <= gap <= 60:
        raise ValueError("Check narration start and music gap")
    gain = 4.1 * (1-ramp(max(.56,start-1.06), max(1.,start+.39)))
    for a, b, delta in tl.get("music_ramps", []):
        if not 0 <= a < b <= duration or not abs(delta) <= 24:
            raise ValueError("Check music_ramps: [start, end, change in dB]")
        gain += delta*ramp(a,b)
    env = 10**(gain/20)*ramp(0,.56)*(1-ramp(t[-1]-1.05,t[-1]))
    bed = raw * env[:,None]
    meter = subprocess.run(["ffmpeg","-nostats","-ar",str(RATE),"-ac","2","-f","f32le",
                            "-i","-","-af","ebur128=framelog=verbose","-f","null","-"],
                           input=bed.astype("<f4").tobytes(),capture_output=True,check=True)
    measured = integrated(meter)
    if measured <= -65:
        raise ValueError("No usable music in this interval")
    bed *= 10**((level-gap-measured)/20)
    final = v + bed
    if not np.isfinite(final).all() or max(np.max(np.abs(final)), np.max(np.abs(bed))) >= .99:
        raise ValueError("Review voice and music gain before clipping")
    report.parent.mkdir(exist_ok=True)
    save(music, bed)
    save(result, final)
    data = dict(bgm_sha256=digest(source), voice_sha256=digest(voice),
                voice_level=level, music_level=loud(music), mix_level=loud(result),
                opening_level=loud(result,min(start,3)), source_interval=[0,duration],
                gap_lu=gap, tempo=1, mix_sha256=digest(result))
    with report.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def audit(root, tl, source, mp4):
    voice, music = (root/"audio"/name for name in ("voice-stem.wav","music-stem.wav"))
    rate = 12000
    v, m, encoded = [decode(f, rate=rate) for f in (voice,music,mp4)]
    if any(abs(len(x)/rate-tl["dur"])>.05 for x in (v,m,encoded)):
        raise ValueError("Clock mismatch between timeline, stems and encoded audio")
    n = min(map(len,(v,m,encoded)))
    residual = encoded[:n]-v[:n]
    corr = similarity(residual,m[:n])
    scale = round(float(np.linalg.norm(residual)/max(np.linalg.norm(m[:n]),1e-12)),3)
    opener = min(tl["voice_start"],3)
    intro = decode(source, opener, rate)
    samples = min(len(intro),int(rate*opener))
    source_match = similarity(m[:samples],intro[:samples])
    report = json.loads((root/"work/audio-mix.json").read_text(encoding="utf8"))
    opening = loud(mp4,opener)
    gap = round(loud(voice)-loud(music),1)
    frames = subprocess.check_output(["ffmpeg","-v","error","-i",str(mp4),"-an","-vf",
        "fps=1,scale=192:108:flags=area,format=gray","-f","rawvideo","-"])
    x = np.frombuffer(frames,dtype=np.uint8).reshape(-1,108,192)[int(tl["voice_start"])+1:,10:85]
    if not len(x):
        raise ValueError("No story frames for sample check")
    bars = np.concatenate([x[:,:,:21],x[:,:,-21:]],axis=2)
    edges = np.concatenate([x[:,:,23:28],x[:,:,-28:-23]],axis=2)
    outer, inner = [round(float(np.percentile(j,95)),2) for j in (bars,edges)]
    review = []
    if outer > 6 or inner < 12:
        review.append("projection_gate")
    if corr < .97 or not .9 <= scale <= 1.1:
        review.append("encoded_music_vs_stems")
    if digest(source) != report["bgm_sha256"] or digest(voice) != report["voice_sha256"]:
        review.append("source_changed")
    if source_match < .9 or opening < -60:
        review.append("theme_start")
    if abs(opening-report["opening_level"])>3 or abs(gap-report["gap_lu"])>2.5:
        review.append("music_balance")
    return dict(mp4_sha256=digest(mp4),bgm_sha256=digest(source),opening_lufs=opening,
                voice_music_gap_lu=gap,encoded_music_corr=corr,encoded_music_ratio=scale,
                theme_intro_corr=source_match,outer_p95=outer,inner_p95=inner,
                frames_sampled=len(x),review=review,full_listening="NOT_CHECKED",visual_review="NOT_CHECKED")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project",type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mix",action="store_true")
    mode.add_argument("--audit",type=Path,metavar="MP4")
    cli.add_argument("--source",type=Path,required=True)
    cli.add_argument("--gap-lu",type=float,default=13.4)
    args = cli.parse_args()
    tl = json.loads((args.project/"timeline.json").read_text(encoding="utf-8-sig"))
    data = (mix(args.project,tl,args.source,args.gap_lu) if args.mix
            else audit(args.project,tl,args.source,args.audit))
    print(json.dumps(data,ensure_ascii=False,indent=2))
    raise SystemExit(2 if data.get("review") else 0)
