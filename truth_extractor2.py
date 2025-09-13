from openai import OpenAI
import json
AIPROXY_TOKEN ="eyJhbGciOiJII1NiJ9.eyJlbWFpbCI6IjIzZjIwMDQxODZAZHMuc3R1ZHkuaWl0bS5hYy5pbiJ9.Zi_PtGsWB_44rQ8P8AuHkmC8l-NaGiESoXIWTiVwuCA"
client = OpenAI(
    base_url="https://aiproxy.sanand.workers.dev/openai/v1",
    api_key=AIPROXY_TOKEN
)

# Load your STT transcript file
with open("scriptOne.json", "r", encoding="utf-8") as f:
    sessions = json.load(f)

# Combine all sessions into one text prompt
sessions_text = "\n".join([f"{k}: {v}" for k, v in sessions.items()])

prompt = f"""
You are Truth Weaver, an AI detective.
Analyze the following multi-session testimony, detect contradictions, and output the most likely truth.
Return the answer strictly in this JSON format:

{{
  "shadow_id": "scriptOne",
  "revealed_truth": {{
    "programming_experience": "string",
    "programming_language": "string",
    "skill_mastery": "string",
    "leadership_claims": "string",
    "team_experience": "string",
    "skills and other keywords": ["list of strings"]
  }},
  "deception_patterns": [
    {{
      "lie_type": "string",
      "contradictory_claims": ["list of strings"]
    }}
  ]
}}

Here are the transcripts:

{sessions_text}
"""

response = client.chat.completions.create(
    model="gpt-4o-mini",  
    messages=[{"role": "user", "content": prompt}],
    temperature=0
)

output_text = response.choices[0].message.content.strip()

# Save JSON result
with open("truth.json", "w", encoding="utf-8") as f:
    f.write(output_text)

# Also save transcript.txt
with open("transcript.txt", "w", encoding="utf-8") as f:
    f.write(sessions_text)
