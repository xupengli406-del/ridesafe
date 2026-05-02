import whisper
import json
import os

model = whisper.load_model("small")
base_dir = os.path.dirname(os.path.abspath(__file__))
files = [
    "7a62897e5fbbab9dd5634e83aae2b8f4.mp4",
    "7b28e45218ba618dde133f62e279eb37.mp4",
    "9379940eba8b913b15d465bd2ec6127a.mp4",
    "c0ee7df35b9996ddc625114634ba8771.mp4",
    "379362e68b7d30f6240f7fd15251f248.mp4",
    "7f248f3e936619de9172808a72f47fa9.mp4",
]

results = {}
for f in files:
    print(f"Transcribing: {f}")
    path = os.path.join(base_dir, f)
    result = model.transcribe(path, language="zh", word_timestamps=True)
    results[f] = {
        "text": result["text"],
        "segments": [
            {
                "start": round(seg["start"], 2),
                "end": round(seg["end"], 2),
                "text": seg["text"],
            }
            for seg in result["segments"]
        ]
    }
    print(f"  -> {result['text'][:100]}...")

output_path = os.path.join(base_dir, "transcripts.json")
with open(output_path, "w", encoding="utf-8") as fp:
    json.dump(results, fp, ensure_ascii=False, indent=2)
print(f"\nAll transcripts saved to: {output_path}")
