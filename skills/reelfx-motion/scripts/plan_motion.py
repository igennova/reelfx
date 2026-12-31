#!/usr/bin/env python3
"""Resolve motion cues against clip-local words_src.json for reelfx custom or over.json."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL.parents[1]))
from reelfx import maker, over, prep, shaders
from reelfx.looks import compose, textfx


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"expected a finite number, got {value!r}")
    return value


def token(s):
    # Retain combining marks, units, signs and decimals, including in mixed-language transcripts.
    return unicodedata.normalize("NFC", s.casefold()).strip(" \t\n.,;:!?…।،؟“”‘’\"'()[]{}")


def span(cue, words):
    if ("at" in cue) == ("phrase" in cue):
        raise ValueError("supply either at or phrase")
    if "at" in cue:
        if "occurrence" in cue or "duration" not in cue:
            raise ValueError("at needs duration and cannot use occurrence")
        start = number(cue["at"])
        length = number(cue["duration"])
    else:
        phrase = [token(x) for x in cue["phrase"].split() if token(x)]
        if not phrase:
            raise ValueError("empty phrase")
        tokens = [x[0] for x in words]
        n = len(phrase)
        hits = [i for i in range(len(tokens) - n + 1) if tokens[i:i + n] == phrase]
        if not hits:
            raise ValueError(f"no match for {cue['phrase']!r} in the supplied words")
        if len(hits) > 1 and "occurrence" not in cue:
            raise ValueError(f"{cue['phrase']!r} has {len(hits)} matches, specify occurrence starting at 1")
        which = cue.get("occurrence", 1)
        if type(which) is not int or not 1 <= which <= len(hits):
            raise ValueError(f"occurrence must be between 1 and {len(hits)}")
        i = hits[which - 1]
        start = words[i][1]
        length = number(cue.get("duration", words[i + n - 1][2] - start))
    start += number(cue.get("shift", 0))
    return round(start, 3), round(start + length, 3)


def comparison(cue):
    labels, values = cue["labels"], cue["values"]
    if not isinstance(labels, list) or len(labels) != 2 or not all(isinstance(s, str) and s.strip() for s in labels):
        raise ValueError("compare needs two short labels")
    if not isinstance(values, list) or len(values) != 2 or min(map(number, values)) < 0 or max(values) == 0:
        raise ValueError("compare needs two non-negative values with at least one above zero")
    unit = cue.get("unit", "")
    if not isinstance(unit, str) or any(len(f"{label} {value} {unit}") > 25 for label, value in zip(labels, values)):
        raise ValueError("use a short unit and keep each comparison row within 25 characters")
    spec = dict(labels=labels, values=values, unit=unit, accent=cue.get("accent", "#54E7B3"),
                placement=cue.get("placement", "upper"), side=cue.get("side", "left"))
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", spec["accent"]):
        raise ValueError("use a six-digit hex accent")
    if spec["placement"] not in ("upper", "lower") or spec["side"] not in ("left", "right"):
        raise ValueError("use upper/lower for placement and left/right for side")
    js = (SKILL / "assets/comparison.js").read_text(encoding="utf-8")
    effect = dict(name="Motion comparison", hidden=True, front="", back="", css="", js=js, data=spec)
    error = maker.problem(effect)
    if error:
        raise ValueError(error)
    key = json.dumps(effect, sort_keys=True, allow_nan=False).encode()
    return "motion-" + hashlib.sha256(key).hexdigest()[:20], effect


def compile_plan(brief, transcript, duration, overlay=False):
    if not isinstance(transcript, list) or not isinstance(brief.get("cues"), list) or number(duration) <= 0:
        raise ValueError("expected a word list, a cues list and a positive source duration")
    words = []
    for w in prep.spread(transcript):
        a, b = number(w["t0"]), number(w["t1"])
        if a < 0 or b <= a or (words and a < words[-1][1]):
            raise ValueError("check transcript order and word lengths")
        if token(w["w"]):
            words.append((token(w["w"]), a, b))
    styles = set(textfx.STYLES) | {"none"}
    captions = brief.get("captions", "studio")
    if overlay and "captions" in brief:
        raise ValueError("the template controls captions in overlay mode, omit captions")
    if captions not in styles:
        raise ValueError(f"unknown caption style {captions!r}")
    allowed = set(over.TOP) | {"compare"}
    if not overlay:
        allowed |= compose.BODY | compose.THREED | set(shaders.NAMES) | {"text"}
    effects, segments = {}, []
    ranges = {"text": [], "title": [], "compare": []}
    for index, cue in enumerate(brief["cues"], 1):
        try:
            kind = cue["type"]
            if kind not in allowed:
                raise ValueError(f"unsupported effect {kind!r} for this mode")
            if "t0" in cue or "t1" in cue:
                raise ValueError("use phrase or at with duration in the brief")
            a, b = span(cue, words)
            milliseconds = round(b * 1000) - round(a * 1000)
            if a < 0 or b > round(duration, 3) or milliseconds <= 50:
                raise ValueError(f"check range {a}–{b} against source duration {duration}")
            if kind == "hook" and (a != 0 or any(s["type"] == "hook" for s in segments)):
                raise ValueError("use a single opening hook at 0")
            if kind == "title" and not cue.get("text", "").strip():
                raise ValueError("title requires text")
            if kind == "text" and cue.get("style") not in styles:
                raise ValueError("unknown text style")
            if kind == "made" and not maker.path(cue.get("id")):
                raise ValueError("missing made effect")
            if kind == "pic" and not Path(cue["src"]).is_file():
                raise ValueError("missing picture")
            if kind in compose.THREED and any(s["type"] in compose.THREED - {kind} for s in segments):
                raise ValueError("choose coil or helix for this edit")
            if kind in ranges:
                if any(start < b and end > a for start, end in ranges[kind]):
                    raise ValueError(f"overlapping {kind} cues")
                ranges[kind].append((a, b))
            if kind == "compare":
                if milliseconds < 1000:
                    raise ValueError("allow at least a second for the bar reveal")
                key, effect = comparison(cue)
                effects[key] = effect
                segment = dict(type="made", id=key)
            else:
                segment = {k: v for k, v in cue.items() if k not in {"phrase", "at", "occurrence", "duration", "shift"}}
                if kind == "pic":
                    segment["src"] = str(Path(cue["src"]).resolve())
            segments.append(dict(segment, t0=a, t1=b))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise ValueError(f"cue {index} — {exc}") from exc
    segments.sort(key=lambda s: s["t0"])
    plan = {"effects": segments} if overlay else {"captions": captions, "segments": segments}
    return plan, effects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--words", type=Path, help="words_src.json for the same trim, required for phrase cues")
    parser.add_argument("--duration", type=float, required=True, help="selected seconds before silence cuts")
    parser.add_argument("--overlay", action="store_true", help="write over.json for a named template")
    parser.add_argument("-o", "--output", type=Path, required=True, help="new file, existing plans are preserved")
    args = parser.parse_args()
    try:
        brief = json.loads(args.brief.read_text(encoding="utf-8"))
        words = json.loads(args.words.read_text(encoding="utf-8")) if args.words else []
        plan, effects = compile_plan(brief, words, args.duration, args.overlay)
        data = json.dumps(plan, ensure_ascii=False, allow_nan=False, indent=2)
        if args.output.exists():
            raise ValueError(f"{args.output} exists, choose a fresh path")
        for key, effect in effects.items():
            dest = Path(maker.HOME) / (key + ".json")
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                with dest.open("x", encoding="utf-8") as f:
                    json.dump(effect, f, ensure_ascii=False, indent=2)
            except FileExistsError:
                if json.loads(dest.read_text(encoding="utf-8")) != effect:
                    raise ValueError(f"unexpected existing effect at {dest}")
            print(f"Graphic dependency  {dest}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as f:
            f.write(data + "\n")
        for s in plan.get("segments", plan.get("effects")):
            print(f"{s['t0']:7.3f} – {s['t1']:7.3f}  {s['type']} {s.get('style', s.get('id', ''))}")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
