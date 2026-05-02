"""
RideSafe demo video editor
Cuts and concatenates 6 raw clips into a <3min final video.
"""
import subprocess
import os
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_DIR = os.path.join(BASE_DIR, "temp_clips")
os.makedirs(TEMP_DIR, exist_ok=True)

# Define the edit timeline: (source_file, start_sec, end_sec, description)
CLIPS = [
    # Part 1: Team intro (Video 1)
    ("7a62897e5fbbab9dd5634e83aae2b8f4.mp4", 0.4, 22.72, "团队介绍"),

    # Part 2: Problem statement (Video 2)
    ("7b28e45218ba618dde133f62e279eb37.mp4", 0.0, 20.56, "问题陈述-骑行安全痛点"),

    # Part 3: System overview - hardware (Video 2, skip 1.5s pause)
    ("7b28e45218ba618dde133f62e279eb37.mp4", 22.04, 53.0, "系统概述-硬件组成和危险等级"),

    # Part 4: Rokid glasses principle (Video 2, skip stumble, cut verbose part)
    ("7b28e45218ba618dde133f62e279eb37.mp4", 59.08, 91.68, "Rokid眼镜工作原理"),

    # Part 5: Transition to demo (Video 2)
    ("7b28e45218ba618dde133f62e279eb37.mp4", 99.54, 108.16, "利用AR眼镜保安全+过渡"),

    # Part 6: Demo intro (Video 3)
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 0.82, 4.04, "演示开场"),

    # Part 7: Demo - alert types (Video 3)
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 23.7, 36.12, "演示-语音视觉提醒+方向"),

    # Part 8: Demo - five directions (Video 3, skip stumble, start from directions)
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 45.84, 53.86, "演示-五个方向+实际效果"),

    # Part 9: Demo - audio+visual alerts together (Video 3)
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 61.76, 73.7, "演示-不同语速提醒+收尾"),

    # Part 10: Phone APP (Video 4)
    ("c0ee7df35b9996ddc625114634ba8771.mp4", 0.0, 25.64, "手机APP演示"),
]

def run_cmd(cmd):
    """Run a command with proper encoding handling"""
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout.decode("utf-8", errors="ignore"), result.stderr.decode("utf-8", errors="ignore"), result.returncode

def get_video_info(filepath):
    """Get video resolution and fps"""
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate",
        "-of", "json", filepath
    ]
    stdout, _, _ = run_cmd(cmd)
    info = json.loads(stdout)
    stream = info["streams"][0]
    fps_parts = stream["r_frame_rate"].split("/")
    fps = int(fps_parts[0]) / int(fps_parts[1])
    return stream["width"], stream["height"], fps

def trim_clip(source, start, end, output_path):
    """Trim a clip from source video using FFmpeg"""
    duration = end - start
    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{start:.3f}",
        "-i", source,
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-b:a", "128k",
        "-af", f"afade=t=in:st=0:d=0.05,afade=t=out:st={duration - 0.05:.3f}:d=0.05",
        "-avoid_negative_ts", "make_zero",
        output_path
    ]
    _, stderr, rc = run_cmd(cmd)
    if rc != 0:
        print(f"    ERROR: {stderr[:200]}")
        raise RuntimeError(f"ffmpeg failed for {output_path}")

def concat_clips(clip_paths, output_path):
    """Concatenate clips using FFmpeg concat demuxer"""
    list_file = os.path.join(TEMP_DIR, "filelist.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for path in clip_paths:
            f.write(f"file '{path}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", list_file,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        output_path
    ]
    _, stderr, rc = run_cmd(cmd)
    if rc != 0:
        print(f"    ERROR: {stderr[:200]}")
        raise RuntimeError("concat failed")

def main():
    # Calculate expected duration
    total_duration = sum(end - start for _, start, end, _ in CLIPS)
    print(f"Expected total duration: {total_duration:.1f}s ({total_duration/60:.1f} min)")

    if total_duration > 180:
        print("WARNING: Expected duration exceeds 3 minutes!")

    # Get source video info for reference
    first_src = os.path.join(BASE_DIR, CLIPS[0][0])
    w, h, fps = get_video_info(first_src)
    print(f"Source video: {w}x{h} @ {fps:.1f}fps")

    # Step 1: Trim all clips
    clip_paths = []
    for i, (source_file, start, end, desc) in enumerate(CLIPS):
        source_path = os.path.join(BASE_DIR, source_file)
        output_path = os.path.join(TEMP_DIR, f"clip_{i:02d}.mp4")
        clip_paths.append(output_path)

        duration = end - start
        print(f"  [{i+1}/{len(CLIPS)}] Trimming: {desc} ({duration:.1f}s)")
        trim_clip(source_path, start, end, output_path)

    # Step 2: Concatenate all clips
    output_path = os.path.join(BASE_DIR, "ridesafe_demo_final.mp4")
    print(f"\nConcatenating {len(clip_paths)} clips...")
    concat_clips(clip_paths, output_path)

    # Verify final duration
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", output_path]
    stdout, _, _ = run_cmd(cmd)
    final_duration = float(stdout.strip())
    print(f"\nFinal video: {output_path}")
    print(f"Duration: {final_duration:.1f}s ({final_duration/60:.1f} min)")

    if final_duration <= 180:
        print("SUCCESS: Video is under 3 minutes!")
    else:
        print("WARNING: Video exceeds 3 minutes!")

if __name__ == "__main__":
    main()
