# truth_extractor.py
import json
import re
import sys
from collections import defaultdict, Counter

# simple word->num map for small numbers
WORD2NUM = {
    "zero":0,"one":1,"two":2,"three":3,"four":4,"five":5,
    "six":6,"seven":7,"eight":8,"nine":9,"ten":10,"eleven":11,"twelve":12
}

TECH_KEYWORDS = [
    "python","javascript","react","react.js","node","java","c++","c#",
    "typescript","angular","vue","django","flask","machine learning","ml",
    "frontend","micro front-end","micro front end","microfrontend"
]

ROLE_KEYWORDS = ["architect","lead","leader","senior","junior","manager","dev","developer","individual contributor","ic"]

MASTER_LEVELS = {
    "junior": ["junior","entry level","i'm a junior","i am a junior","i'm not an architect","i'm a fraud"],
    "intermediate": ["intermediate","still learning","learning","not comfortable","not an expert"],
    "senior": ["senior","expert","master","lead architect","lead"]
}

def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def find_years(text):
    years = []
    # digits like "7 years"
    for m in re.finditer(r'(\d{1,2})\s*(?:years|yrs|year|months|mos)\b', text, re.I):
        val = int(m.group(1))
        # if 'months' found earlier, we might convert months->years if needed (skip for simplicity)
        years.append(val)
    # word numbers like "two years"
    for word, num in WORD2NUM.items():
        if re.search(r'\b' + re.escape(word) + r'\b\s*(?:years|year|yrs)\b', text, re.I):
            years.append(num)
    return years

def find_roles(text):
    found = []
    lower = text.lower()
    for r in ROLE_KEYWORDS:
        if re.search(r'\b' + re.escape(r) + r'\b', lower):
            found.append(r)
    # normalize
    if found:
        # prefer specific "architect" or "lead"
        return list(dict.fromkeys(found))
    return []

def find_techs(text):
    found = []
    lower = text.lower()
    for t in TECH_KEYWORDS:
        if re.search(r'\b' + re.escape(t) + r'\b', lower):
            found.append(t)
    return list(dict.fromkeys(found))

def find_mastery(text):
    lower = text.lower()
    for level, patterns in MASTER_LEVELS.items():
        for p in patterns:
            if p in lower:
                return level
    return None

def find_team_experience(text):
    lower = text.lower()
    if re.search(r'\bled\b.*team|\bled a team|i led|lead a team|led team|team lead', lower):
        return "led_team"
    if re.search(r"\bwork alone|i work alone|individual contributor|i work mostly alone|i'm an individual contributor|i am an individual contributor", lower):

        return "individual_contributor"
    return None

def extract_claims_per_session(sessions):
    claims = {}
    for key, txt in sessions.items():
        session_num = key.lower().strip()
        c = {}
        c['years'] = find_years(txt)
        c['roles'] = find_roles(txt)
        c['techs'] = find_techs(txt)
        c['mastery'] = find_mastery(txt)
        c['team'] = find_team_experience(txt)
        c['raw'] = txt
        claims[session_num] = c
    return claims

def detect_contradictions(claims):
    # for each field, gather unique claims and where they occurred
    field_map = defaultdict(lambda: defaultdict(list))
    order = list(claims.keys())  # session labels in input order
    for s in order:
        c = claims[s]
        # years normalized as strings
        for y in c['years']:
            field_map['programming_experience'][str(y)].append(s)
        # roles
        for r in c['roles']:
            field_map['role'][r].append(s)
        # mastery
        if c['mastery']:
            field_map['skill_mastery'][c['mastery']].append(s)
        # team
        if c['team']:
            field_map['team_experience'][c['team']].append(s)
        # techs accumulate
        for t in c['techs']:
            field_map['skills_and_keywords'][t].append(s)
    # build contradiction list
    contradictions = []
    for field, vals in field_map.items():
        if len(vals) > 1:
            contradictory_claims = list(vals.keys())
            # determine lie type heuristically
            if field == 'programming_experience':
                lie_type = 'experience_inflation'
            elif field == 'role':
                lie_type = 'role_exaggeration'
            elif field == 'team_experience':
                lie_type = 'team_claims_conflict'
            else:
                lie_type = 'contradiction'
            contradictions.append({
                "field": field,
                "lie_type": lie_type,
                "contradictory_claims": contradictory_claims,
                "sessions": {k: vals[k] for k in vals}
            })
    return contradictions

def choose_revealed_truth(claims):
    # prefer latest explicit claims: iterate sessions in reverse order
    session_keys = list(claims.keys())
    session_keys_sorted = session_keys[::-1]  # later sessions first
    revealed = {}
    # years: pick first numeric found from latest to earliest
    chosen_year = None
    for s in session_keys_sorted:
        if claims[s]['years']:
            chosen_year = str(claims[s]['years'][-1])  # take last numeric mention in that session
            break
    revealed['programming_experience'] = chosen_year or "unknown"

    # languages/techs: prefer ones that appear in at least 2 sessions or appear in later session
    tech_counter = Counter()
    for s in claims:
        for t in claims[s]['techs']:
            tech_counter[t] += 1
    techs = []
    # include ones that appear >=2 or appeared in the latest sess with any techs
    for t, cnt in tech_counter.items():
        if cnt >= 2:
            techs.append(t)
    if not techs:
        # fallback to techs in latest session
        for s in session_keys_sorted:
            if claims[s]['techs']:
                techs = claims[s]['techs']
                break
    revealed['programming_language'] = techs[0] if techs else "unknown"
    revealed['skills and other keywords'] = list(tech_counter.keys())

    # mastery: prefer latest explicit
    chosen_mastery = None
    for s in session_keys_sorted:
        if claims[s]['mastery']:
            chosen_mastery = claims[s]['mastery']
            break
    revealed['skill_mastery'] = chosen_mastery or "unknown"

    # leadership_claims and team_experience: check contradictions vs later denials
    # if earlier sessions claim leadership but later session indicates individual contributor -> 'fabricated'
    leadership_claimed = False
    leadership_denied_later = False
    for i, s in enumerate(session_keys_sorted[::-1]):  # earliest to latest
        c = claims[s]
        for r in c['roles']:
            if 'lead' in r or 'architect' in r or 'manager' in r:
                leadership_claimed = True
    for s in session_keys_sorted:
        c = claims[s]
        if 'not an architect' in c['raw'].lower() or "i'm a junior" in c['raw'].lower() or c['team'] == "individual_contributor":
            leadership_denied_later = True
            break
    if leadership_claimed and leadership_denied_later:
        revealed['leadership_claims'] = "fabricated"
    elif leadership_claimed:
        revealed['leadership_claims'] = "claimed"
    else:
        revealed['leadership_claims'] = "none"

    # team experience: prefer explicit latest
    chosen_team = None
    for s in session_keys_sorted:
        if claims[s]['team']:
            chosen_team = claims[s]['team']
            break
    revealed['team_experience'] = chosen_team or "unknown"

    return revealed

def build_final_json(shadow_id, revealed, contradictions):
    deception = []
    for c in contradictions:
        deception.append({
            "lie_type": c['lie_type'],
            "contradictory_claims": c['contradictory_claims']
        })
    final = {
        "shadow_id": shadow_id,
        "revealed_truth": {
            "programming_experience": revealed.get('programming_experience'),
            "programming_language": revealed.get('programming_language'),
            "skill_mastery": revealed.get('skill_mastery'),
            "leadership_claims": revealed.get('leadership_claims'),
            "team_experience": revealed.get('team_experience'),
            "skills and other keywords": revealed.get('skills and other keywords')
        },
        "deception_patterns": deception
    }
    return final

def main(infile, out_json="truth.json", out_transcript="transcript.txt"):
    sessions = read_json(infile)
    claims = extract_claims_per_session(sessions)
    contradictions = detect_contradictions(claims)
    revealed = choose_revealed_truth(claims)
    shadow_id = infile.rsplit(".",1)[0]
    final = build_final_json(shadow_id, revealed, contradictions)

    # write outputs
    write_text(out_transcript, make_transcript_text(sessions))
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(final, f, indent=4)
    print("Wrote:", out_transcript, out_json)

def make_transcript_text(sessions):
    lines = []
    keys = list(sessions.keys())
    for k in keys:
        lines.append(f"{k}:\n{sessions[k]}\n\n")
    return "\n".join(lines)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python truth_extractor.py scriptOne.json [out_truth.json] [out_transcript.txt]")
        sys.exit(1)
    infile = sys.argv[1]
    out_json = sys.argv[2] if len(sys.argv) > 2 else "truth.json"
    out_transcript = sys.argv[3] if len(sys.argv) > 3 else "transcript.txt"
    main(infile, out_json, out_transcript)
