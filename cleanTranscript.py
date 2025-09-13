import whisper
import json
import subprocess
import os

L = ['a1.mp3', 'a2.mp3', 'a3.mp3', 'a4.mp3', 'a5.mp3']
model = whisper.load_model("base")
transcript = {}

idx = 1
for audio_file in L:
    if not os.path.exists(audio_file):
        print(f"Warning: File {audio_file} not found. Skipping.")
        continue

    print(f"Processing {audio_file}...")

    base_name = os.path.splitext(audio_file)[0]
    cleaned_file = f"{base_name}_cleaned.mp3"

    ffmpeg_command = [
        'ffmpeg',
        '-i', audio_file,
        '-af', 'anlmdn',
        '-y',
        cleaned_file
    ]
    
    try:
        subprocess.run(ffmpeg_command, check=True, capture_output=True, text=True)
        print(f"Successfully cleaned noise from {audio_file} -> {cleaned_file}")

        result = model.transcribe(cleaned_file)
        transcribed_text = result["text"]
        print(f"Transcript: {transcribed_text}\n")

        transcript[f"session {idx}"] = transcribed_text
        idx += 1

    except subprocess.CalledProcessError as e:
        print(f"Error processing {audio_file} with ffmpeg.")
        print(f"FFmpeg Error: {e.stderr}")
    finally:
        if os.path.exists(cleaned_file):
            os.remove(cleaned_file)

with open('scriptA.json', 'w', encoding='utf-8') as f:
    json.dump(transcript, f, indent=4, ensure_ascii=False)

print("Transcription complete. Results saved to scriptA.json")