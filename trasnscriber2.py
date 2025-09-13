import whisper
import json
L=['a1.mp3','a2.mp3','a3.mp3','a4.mp3','a5.mp3']
model = whisper.load_model("base")
transcript={}

idx = 1
for i in L:
    
    result = model.transcribe(i)
    print(result["text"])
    transcript[f"session {idx}"] = result["text"]
    idx += 1

with open('scriptA2.json', 'w', encoding='utf-8') as f:
    json.dump(transcript, f, indent=4, ensure_ascii=False)