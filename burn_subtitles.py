"""
Burn SRT subtitles into the final video using FFmpeg.
"""
import subprocess
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_VIDEO = os.path.join(BASE_DIR, "ridesafe_demo_final.mp4")
SRT_FILE = os.path.join(BASE_DIR, "ridesafe_demo_final.srt")
OUTPUT_VIDEO = os.path.join(BASE_DIR, "ridesafe_demo_subtitled.mp4")

# FFmpeg subtitle filter needs forward slashes and escaped colons on Windows
srt_escaped = SRT_FILE.replace("\\", "/").replace(":", "\\:")

cmd = [
    "ffmpeg", "-y",
    "-i", INPUT_VIDEO,
    "-vf", f"subtitles='{srt_escaped}':force_style='FontSize=20,FontName=Microsoft YaHei,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Shadow=1,MarginV=30'",
    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
    "-c:a", "copy",
    "-movflags", "+faststart",
    OUTPUT_VIDEO
]

print("Burning subtitles into video...")
print(f"Input: {INPUT_VIDEO}")
print(f"SRT: {SRT_FILE}")
print(f"Output: {OUTPUT_VIDEO}")

result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
stderr = result.stderr.decode("utf-8", errors="ignore")

if result.returncode != 0:
    print(f"ERROR: {stderr[-500:]}")
else:
    # Verify
    probe_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", OUTPUT_VIDEO]
    probe_result = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    duration = float(probe_result.stdout.decode().strip())
    size_mb = os.path.getsize(OUTPUT_VIDEO) / (1024 * 1024)
    print(f"\nSUCCESS!")
    print(f"Duration: {duration:.1f}s ({duration/60:.1f} min)")
    print(f"File size: {size_mb:.1f} MB")
    print(f"Output: {OUTPUT_VIDEO}")
