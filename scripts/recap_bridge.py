"""Local subset of video-recap-skills-plus. No network or cloud API.
Bounds validation adapted from ops120/video-recap-skills-plus/skills/video-script/scripts/validate.py.
Copyright (c) 2026 PiteChen, MIT. See credits/video-recap-skills-plus.LICENSE.
"""
import math,json
def _validate_output_timeline_bounds(narration, output_duration, tolerance=0.05):
    """Hard-gate cut_output narration against the rendered output timeline.

    cut_output narration is authored in edited_source.mp4 time. If any segment falls outside
    that media duration, fail before TTS/render instead of spending time on unusable audio.
    """
    try:
        duration = float(output_duration)
    except (TypeError, ValueError):
        raise ValueError(f"output_duration must be numeric, got {output_duration!r}")
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"output_duration must be finite and positive, got output_duration={duration:.3f}")
    if not isinstance(narration, list):
        return

    problems = []
    for idx, seg in enumerate(narration):
        if not isinstance(seg, dict):
            continue
        try:
            start = float(seg.get("start"))
            end = float(seg.get("end"))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(start) or not math.isfinite(end):
            problems.append(f"segment {idx} has non-finite time [{start!r},{end!r}]")
            continue
        if end <= -tolerance or start >= duration + tolerance:
            problems.append(
                f"segment {idx} [{start:.3f},{end:.3f}] fully outside output_duration={duration:.3f}"
            )
            continue
        if start < -tolerance:
            problems.append(
                f"segment {idx} start={start:.3f} before output timeline (output_duration={duration:.3f})"
            )
        if end > duration + tolerance:
            problems.append(
                f"segment {idx} end={end:.3f} exceeds output_duration={duration:.3f}"
            )
    if problems:
        raise ValueError("cut_output narration exceeds rendered output timeline: " + "; ".join(problems))


def write_recap(d,manifest,total):
    clips=[];speech=[];subtitles=[];cards=[]
    for item in manifest:
        a,z=item["begin"],item["end"]
        row=dict(start=a,end=z)
        if item['kind']=='narration':
            speech.append(dict(**row,narration=item['text'],pause_after_ms=240,overlaps_speech=True))
        else:
            (cards if item['kind']=='comment' else subtitles).append(dict(**row,text=item['text']))
        for path,pos,duration in item['source']:
            clips.append(dict(start=round(pos,5),end=round(pos+duration,5),reason=item['kind'],source_id=path.name))
    for seq in (speech,subtitles,cards):
        _validate_output_timeline_bounds(seq,total)
        if any(v['end']<=v['start'] for v in seq):raise ValueError('无效时间区间')
    files={'clip_plan':dict(clips=clips),'narration':speech,'original_subtitles':subtitles,'commentary':cards}
    for name,data in files.items():
        (d/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
