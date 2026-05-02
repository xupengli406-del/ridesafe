"""
Generate SRT subtitles for the final edited video.
Maps transcript segments to the final timeline and corrects ASR errors.
"""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load transcripts
with open(os.path.join(BASE_DIR, "transcripts.json"), "r", encoding="utf-8") as f:
    transcripts = json.load(f)

# The clips used in the final video (same as edit_video.py)
CLIPS = [
    ("7a62897e5fbbab9dd5634e83aae2b8f4.mp4", 0.4, 22.72),
    ("7b28e45218ba618dde133f62e279eb37.mp4", 0.0, 20.56),
    ("7b28e45218ba618dde133f62e279eb37.mp4", 22.04, 53.0),
    ("7b28e45218ba618dde133f62e279eb37.mp4", 59.08, 91.68),
    ("7b28e45218ba618dde133f62e279eb37.mp4", 99.54, 108.16),
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 0.82, 4.04),
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 23.7, 36.12),
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 45.84, 53.86),
    ("9379940eba8b913b15d465bd2ec6127a.mp4", 61.76, 73.7),
    ("c0ee7df35b9996ddc625114634ba8771.mp4", 0.0, 25.64),
]

# ASR correction map (whisper errors -> correct text)
CORRECTIONS = {
    "Redlight": "RideSafe",
    "Rideback": "RideSafe",
    "南哥松": "南客松",
    "李续宏": "李旭鹏",
    "李续鸿": "李旭鹏",
    "张二元": "张浩元",
    "Rookie": "Rokid",
    "Loki": "Rokid",
    "微险": "危险",
    "公务资源车手": "公路自行车手",
    "影视360s到的一个差势的一个版本": "影石360搭载的一个车载版本",
    "影视360": "影石360",
    "影视相机": "影石相机",
    "全体模块": "全景模块",
    "五个领域": "五个区域",
    "地瓜版": "地瓜板",
    "新交互": "轻交互",
    "全单交互": "前端交互",
    "船头": "传统",
    "usb团队": "RideSafe团队",
    "左面灯右边": "左方和右方",
    "相头": "镜头",
}

def apply_corrections(text):
    for wrong, correct in CORRECTIONS.items():
        text = text.replace(wrong, correct)
    return text

def format_time(seconds):
    """Convert seconds to SRT time format (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def main():
    subtitles = []
    timeline_offset = 0.0

    for clip_file, clip_start, clip_end in CLIPS:
        clip_duration = clip_end - clip_start
        segments = transcripts[clip_file]["segments"]

        for seg in segments:
            seg_start = seg["start"]
            seg_end = seg["end"]

            # Check if this segment falls within our clip window
            if seg_end <= clip_start or seg_start >= clip_end:
                continue

            # Clamp segment to clip bounds
            actual_start = max(seg_start, clip_start)
            actual_end = min(seg_end, clip_end)

            # Map to final timeline
            final_start = timeline_offset + (actual_start - clip_start)
            final_end = timeline_offset + (actual_end - clip_start)

            # Skip very short segments
            if final_end - final_start < 0.3:
                continue

            text = apply_corrections(seg["text"].strip())
            if text:
                subtitles.append((final_start, final_end, text))

        timeline_offset += clip_duration

    # Merge adjacent subtitles that are too short or too close
    merged = []
    for start, end, text in subtitles:
        if merged and start - merged[-1][1] < 0.3 and len(merged[-1][2]) + len(text) < 30:
            merged[-1] = (merged[-1][0], end, merged[-1][2] + text)
        else:
            merged.append([start, end, text])

    # Write SRT file
    srt_path = os.path.join(BASE_DIR, "ridesafe_demo_final.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, (start, end, text) in enumerate(merged, 1):
            f.write(f"{i}\n")
            f.write(f"{format_time(start)} --> {format_time(end)}\n")
            f.write(f"{text}\n\n")

    print(f"Generated {len(merged)} subtitle entries")
    print(f"Saved to: {srt_path}")

    # Print preview
    print("\n--- Preview (first 15 entries) ---")
    for i, (start, end, text) in enumerate(merged[:15], 1):
        print(f"  {i}. [{format_time(start)} -> {format_time(end)}] {text}")

if __name__ == "__main__":
    main()
