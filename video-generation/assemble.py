"""Assemble a reproducible, resumable local CPU reference timeline with FFmpeg."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from rocm.lab import atomic_json, hash_file, use_workspace


def capture(command, work, deadline=30):
    return subprocess.run(command, cwd=work, check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=deadline).stdout


def probe(ffprobe, work, file):
    document = json.loads(capture([ffprobe, "-v", "error", "-select_streams", "v:0", "-count_frames",
                                   "-show_entries", "stream=width,height,avg_frame_rate,nb_read_frames",
                                   "-of", "json", file], work))
    stream, = document["streams"]
    return {"width": stream["width"], "height": stream["height"], "fps": stream["avg_frame_rate"],
            "frames": int(stream["nb_read_frames"])}


def run(work):
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise ValueError("FFmpeg and ffprobe are required")
    report = work / "timeline.json"
    signature = {"width": 96, "height": 64, "fps": "12/1", "frames": 12}
    clips = [{"name": "clip-01.mp4", "source": "testsrc2"}, {"name": "clip-02.mp4", "source": "smptebars"}]
    state = json.loads(report.read_text()) if report.is_file() else {"scope": "CPU_FFMPEG_FIXTURE", "clips": {}}
    if state["scope"] != "CPU_FFMPEG_FIXTURE":
        raise ValueError("timeline belongs to an incompatible job")
    for clip in clips:
        key = clip["name"]
        path = work / key
        saved = state["clips"].get(key)
        if saved and (not path.is_file() or path.is_symlink() or hash_file(path) != saved["sha256"]):
            raise ValueError(f"checkpoint digest mismatch for {key}")
        if not saved:
            if path.exists() or path.is_symlink():
                raise ValueError(f"untracked output present: {key}")
            with tempfile.TemporaryDirectory(dir=work) as temp:
                candidate = Path(temp) / key
                capture([ffmpeg, "-y", "-v", "error", "-f", "lavfi", "-i",
                         f"{clip['source']}=size=96x64:rate=12", "-frames:v", "12", "-c:v", "mpeg4",
                         "-threads", "1", "-pix_fmt", "yuv420p", candidate], work)
                observed = probe(ffprobe, work, candidate)
                if observed != signature:
                    raise ValueError(f"unexpected clip geometry or frame count: {key}")
                os.link(candidate, path)
            state["clips"][key] = {**clip, "sha256": hash_file(path), "video": observed}
            atomic_json(report, state)
    output = work / "timeline.mp4"
    if state.get("output") and output.is_file() and not output.is_symlink() and hash_file(output) == state["output"]["sha256"]:
        return state
    if output.exists() or output.is_symlink():
        raise ValueError("existing timeline output is unverified")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        directory = Path(tmp)
        for clip in clips:
            os.link(work / clip["name"], directory / clip["name"])
        (directory / "clips.txt").write_text("".join(f"file {clip['name']}\n" for clip in clips))
        capture([ffmpeg, "-v", "error", "-f", "concat", "-safe", "1", "-i", "clips.txt",
                 "-map", "0:v:0", "-c", "copy", "timeline.mp4"], directory)
        observed = probe(ffprobe, directory, "timeline.mp4")
        if observed != {**signature, "frames": 24}:
            raise ValueError("timeline frame count, rate or geometry differs")
        os.link(directory / output.name, output)
    state.update(status="PASS", gpu_execution="NOT_RUN", model_execution="NOT_RUN",
                 ffmpeg=capture([ffmpeg, "-version"], work).splitlines()[0],
                 output={"file": output.name, "sha256": hash_file(output), "video": observed})
    atomic_json(report, state)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    try:
        with use_workspace(args.work, create=True) as work:
            print(json.dumps(run(work), indent=2))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"CPU timeline: {exc}\n")


if __name__ == "__main__":
    main()
