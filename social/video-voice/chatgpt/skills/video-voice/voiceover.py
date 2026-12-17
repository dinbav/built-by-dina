"""Create timed narration or audition the Kokoro voice bank."""
import argparse
import html
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro

LANG = {
    "a": ("en-us", "The window is open. A light breeze moves through the room."),
    "b": ("en-gb", "The window is open. A light breeze moves through the room."),
    "e": ("es", "La ventana está abierta. Entra una brisa suave."),
    "f": ("fr-fr", "La fenêtre est ouverte. Une brise légère traverse la pièce."),
    "h": ("hi", "खिड़की खुली है। कमरे में हल्की हवा आ रही है।"),
    "i": ("it", "La finestra è aperta. Una brezza leggera entra nella stanza."),
    "j": ("ja", "窓が開いています。部屋にそよ風が入ってきます。"),
    "p": ("pt-br", "A janela está aberta. Uma brisa leve entra no quarto."),
    "z": ("cmn", "窗户开着。微风吹进房间。"),
}

def ff(*args, **kwargs):
    return subprocess.run(["ffmpeg", "-v", "error", *map(str, args)], check=True, **kwargs)

def probe(path, *args):
    return subprocess.check_output(["ffprobe", "-v", "error", *args, str(path)], text=True).strip()

def wav(path, audio, rate):
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        f.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())

def pitch(audio, rate):
    # Autocorrelation on short voiced windows. Ignore weak and aperiodic frames.
    estimates = []
    step = int(rate * .025)
    width = int(rate * .045)
    low, high = rate // 400, rate // 70
    for start in range(0, len(audio) - width, step):
        frame = audio[start:start + width].astype(float)
        frame -= frame.mean()
        if np.std(frame) < .012:
            continue
        ac = np.correlate(frame, frame, "full")[width-1:]
        peaks = [i for i in range(low, high) if ac[i-1] < ac[i] >= ac[i+1]]
        if not peaks:
            continue
        best = max(ac[i] for i in peaks)
        if best / ac[0] > .55:
            estimates.append(rate / next(i for i in peaks if ac[i] >= best * .90))
    return round(float(np.median(estimates))) if len(estimates) >= 5 else None

def synthesize(engine, voice, line, speed, overrides=None):
    lang = LANG[voice[0]][0]
    if overrides:
        placeholders = ("sandcastle", "sandstone", "bookcase", "woodpecker", "roadblock", "lighthouse")
        if len(overrides) > len(placeholders):
            raise ValueError("Use up to six pronunciation overrides per cue.")
        replacements = {}
        for (term, spoken), placeholder in zip(overrides.items(), placeholders):
            line, count = re.subn(r"(?<!\w)" + re.escape(term) + r"(?!\w)", placeholder, line)
            if count:
                replacements[engine.tokenizer.phonemize(placeholder, lang=lang)] = (spoken, count)
        line = engine.tokenizer.phonemize(line, lang=lang)
        for token, (spoken, count) in replacements.items():
            if not token or line.count(token) != count:
                raise ValueError("Pronunciation marker did not match the phoneme stream.")
            line = line.replace(token, spoken)
    clip, rate = engine.create(line, voice=voice, speed=speed, lang=lang, is_phonemes=bool(overrides))
    active = np.flatnonzero(np.abs(clip) > .003)
    if not active.size:
        raise ValueError("The voice produced no audible samples.")
    return clip[max(0,active[0]-int(.02*rate)):active[-1]+int(.04*rate)+1], rate

def samples(args, engine, voices):
    args.output.mkdir(parents=True, exist_ok=True)
    if args.voices in {"all", "all-english"}:
        selected = voices if args.voices == "all" else [v for v in voices if v[0] in "ab"]
    else:
        selected = args.voices.split(",")
    if any(voice not in voices for voice in selected):
        raise ValueError("Unknown voice ID. Run list to see the installed voices.")
    records, failures = [], {}
    for voice in selected:
        try:
            line = args.text or LANG[voice[0]][1]
            clip, rate = synthesize(engine, voice, line, args.speed)
            wav(args.output / f"{voice}.wav", clip, rate)
            hz = pitch(clip, rate)
            records.append({"voice":voice, "language":LANG[voice[0]][0], "pitch_hz":hz, "text":line,
                            "profile":"Whisper-style reference in Kokoro catalog" if voice=="af_nicole" else ""})
        except Exception as exc:
            failures[voice] = str(exc)
    (args.output / "catalog.json").write_text(json.dumps({"samples":records,"failures":failures},ensure_ascii=False,indent=2))
    page = ['<!doctype html><meta charset="utf-8"><title>Voice samples</title>',
            '<style>body{max-width:38em;margin:2em auto;padding:0 1em;font:1em system-ui}audio{width:100%}</style>',
            '<h1>Voice samples</h1><p>Pitch is the median estimate for this sample.</p>']
    for r in records:
        voice = html.escape(r["voice"])
        hz = f'{r["pitch_hz"]} Hz' if r["pitch_hz"] else "Pitch unavailable"
        profile = html.escape(r["profile"])
        page.append(f'<section><h2>{voice}</h2><p>{r["language"]} · {hz} {profile}</p><audio controls preload="none" src="{voice}.wav"></audio></section>')
    if failures:
        page.append(f'<p>Unavailable in this runtime: {html.escape(", ".join(failures))}</p>')
    (args.output / "index.html").write_text("\n".join(page), encoding="utf-8")
    if not records:
        raise ValueError(f"No voice samples rendered: {failures}")
    print(f"Rendered {len(records)} voices. Unavailable: {list(failures)}")

def timestamp(s):
    h, m, rest = s.replace(",", ".").split(":")
    return int(h)*3600 + int(m)*60 + float(rest)

def read_cues(path):
    contents = path.read_text(encoding="utf-8-sig").strip()
    if path.suffix == ".json":
        return json.loads(contents)
    cues = []
    for block in re.split(r"\n\s*\n", contents):
        _, timing, *words = block.splitlines()
        start, end = map(timestamp, timing.split(" --> "))
        cues.append(dict(start=start,end=end,text=" ".join(words)))
    return cues

def dub(args, engine):
    duration = float(probe(args.video, "-show_entries", "format=duration", "-of", "csv=p=0"))
    render_duration = min(duration, 10) if args.preview else duration
    rate = 24000
    timeline = np.zeros(round(render_duration * rate), dtype=np.float32)
    previous = 0
    cues = read_cues(args.cues)
    if not cues:
        raise ValueError("At least one narration cue is needed.")
    if args.wav_dir:
        args.wav_dir.mkdir(parents=True, exist_ok=True)
    for index, cue in enumerate(cues, 1):
        start,end = cue["start"],cue["end"]
        if not previous <= start < end <= duration + .001:
            raise ValueError(f"Cue {index} has overlapping or out-of-range timing.")
        previous = end
        if start >= render_duration:
            continue
        clip,sr = synthesize(engine,cue.get("voice",args.voice),cue["text"],cue.get("speed",args.speed),cue.get("pronunciations"))
        budget = end-start-.025
        factor = max(1, len(clip)/sr/budget) if budget>0 else float("inf")
        if factor > args.max_tempo:
            raise ValueError(f"Cue {index} needs {factor:.2f}× tempo. Shorten the line or widen its window.")
        if factor > 1 or sr != rate:
            raw = ff("-f","f32le","-ar",sr,"-ac",1,"-i","pipe:0","-af",f"atempo={factor:.7f}","-ar",rate,"-f","f32le","pipe:1",input=np.asarray(clip,dtype="<f4").tobytes(),stdout=subprocess.PIPE).stdout
            clip = np.frombuffer(raw,dtype="<f4")
        at, stop = round(start*rate), round(end*rate)
        if len(clip) > stop-at:
            raise ValueError(f"Cue {index} still overruns its slot after fitting.")
        clip = clip[:len(timeline)-at]
        timeline[at:at+len(clip)] = clip
        if args.wav_dir:
            wav(args.wav_dir / f"{index:02d}.wav",clip,rate)
    if args.audio_only:
        return
    if args.output.resolve() == args.video.resolve():
        raise ValueError("Output must be a separate MP4.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        track, pending = Path(tmp)/"voice.wav", Path(tmp)/"video.mp4"
        wav(track, timeline, rate)
        cmd = ["-i",args.video,"-i",track]
        if args.keep_background and probe(args.video,"-select_streams","a:0","-show_entries","stream=index","-of","csv=p=0"):
            cmd += ["-filter_complex","[0:a:0]volume=0.18[bg];[1:a][bg]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[a]","-map","[a]"]
        else:
            cmd += ["-map","1:a:0","-af","loudnorm=I=-16:TP=-1.5:LRA=9"]
        video_options = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-t", str(render_duration)] if args.preview else ["-c:v", "copy"]
        ff(*cmd,"-map","0:v:0",*video_options,"-ar",48000,"-c:a","aac","-b:a","128k","-movflags","+faststart",pending)
        ff("-xerror","-i",pending,"-f","null","-")
        if not args.preview:
            hashes = [ff("-i",path,"-map","0:v:0","-c","copy","-f","hash","-",stdout=subprocess.PIPE).stdout for path in (args.video,pending)]
            if hashes[0] != hashes[1]:
                raise RuntimeError("The video stream changed during muxing.")
        pending.replace(args.output)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--bank", type=Path, required=True)
    children = parser.add_subparsers(dest="command", required=True)
    listing = children.add_parser("list")
    listing.add_argument("--english", action="store_true")
    audition = children.add_parser("samples")
    audition.add_argument("output", type=Path)
    audition.add_argument("--voices", default="all-english")
    audition.add_argument("--text")
    audition.add_argument("--speed", type=float, default=.95)
    narration = children.add_parser("dub")
    narration.add_argument("video", type=Path)
    narration.add_argument("cues", type=Path)
    narration.add_argument("output", type=Path)
    narration.add_argument("--voice", default="af_bella")
    narration.add_argument("--speed", type=float, default=.95)
    narration.add_argument("--max-tempo", type=float, default=1.30)
    narration.add_argument("--wav-dir", type=Path)
    narration.add_argument("--audio-only", action="store_true")
    narration.add_argument("--preview", action="store_true", help="Render the first ten seconds")
    narration.add_argument("--keep-background", action="store_true")
    args = parser.parse_args()
    with np.load(args.bank, allow_pickle=False) as bank:
        voices = sorted(v for v in bank.files if v[0] in LANG)
    if args.command == "list":
        print("\n".join(v for v in voices if not args.english or v[0] in "ab"))
        return
    engine = Kokoro(str(args.model), str(args.bank))
    if args.command == "samples":
        samples(args, engine, voices)
    else:
        if args.audio_only and args.wav_dir is None:
            parser.error("--audio-only requires --wav-dir")
        dub(args, engine)

if __name__ == "__main__":
    main()
