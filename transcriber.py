import requests
import time

from secret import my_secret_key
headers = {
    "authorization": my_secret_key
}
filename='./titan_2023_5.mp3'
base_url = "https://api.assemblyai.com"
#upload

with open("./titan_2023_5.mp3", "rb") as f:
    response = requests.post(base_url + "/v2/upload", headers=headers, data=f)
    if response.status_code != 200:
        print(f"Error: {response.status_code}, Response: {response.text}")
        response.raise_for_status()
    upload_json = response.json()
    upload_url = upload_json["upload_url"]


#transcribe

data = {
     "audio_url": upload_url
}
response = requests.post(base_url + "/v2/transcript", headers=headers, json=data)

if response.status_code != 200:
    print(f"Error: {response.status_code}, Response: {response.text}")
    response.raise_for_status()

transcript_json = response.json()
transcript_id = transcript_json["id"]

#polling

polling_endpoint = f"{base_url}/v2/transcript/{transcript_id}"

while True:
    transcript = requests.get(polling_endpoint, headers=headers).json()
    if transcript["status"] == "completed":
        break
    elif transcript["status"] == "error":
        raise RuntimeError(f"Transcription failed: {transcript['error']}")
    else:
        time.sleep(3)

#save to file
if data:
    transcribed = filename + ".txt"
    with open(transcribed, "w") as f:
        f.write(transcript['text'])
    print("Transcription completed and saved to", transcribed)