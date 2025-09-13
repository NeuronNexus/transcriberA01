import argparse
import json
import re
from pathlib import Path
import spacy
from src.utils import get_logger, ensure_dir_exists

logger = get_logger(__name__)

# --- Constants for Claim Extraction ---
# Using a set for faster lookups
LANGUAGES = {"python", "java", "c#", "c++", "javascript", "typescript", "go", "rust", "ruby", "php", "swift", "kotlin"}
LEADERSHIP_KEYWORDS = {"led", "lead", "manage", "managed", "manager", "team lead", "tech lead", "architect", "senior"}
JUNIOR_KEYWORDS = {"junior", "entry-level", "intern", "assistant", "associate developer"}
TEAM_KEYWORDS = {"team of", "collaborated", "worked with", "pair programmed"}
MASTERY_KEYWORDS = {"expert", "advanced", "proficient", "intermediate", "beginner", "novice", "familiar"}
WORD_TO_NUM = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15
}

class TruthExtractor:
    """
    Analyzes a subject's combined transcript to extract claims, identify
    contradictions, and resolve the most likely truth.
    """
    def __init__(self, subject_id, transcript_path):
        self.subject_id = subject_id
        self.transcript_path = transcript_path
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.error("Spacy model 'en_core_web_sm' not found. Please run 'python -m spacy download en_core_web_sm'")
            raise
        self.sessions = self._parse_sessions()
        self.claims = self._extract_all_claims()

    def _parse_sessions(self):
        """Splits the transcript file content into a list of session texts."""
        with open(self.transcript_path, 'r', encoding='utf-8') as f:
            content = f.read()
        # Split by "--- Session X ---" and filter out empty strings from the result
        return [s.strip() for s in re.split(r'--- Session \d+ ---', content) if s.strip()]

    def _extract_all_claims(self):
        """Iterates through all sessions and extracts various types of claims."""
        all_claims = {
            "experience": [], "languages": set(), "leadership": [], 
            "team": [], "mastery": [], "keywords": set()
        }
        for i, session_text in enumerate(self.sessions):
            session_num = i + 1
            text_lower = session_text.lower()
            doc = self.nlp(session_text) # Use original casing for NER

            # --- Extract claims from the current session ---
            self._extract_experience(text_lower, session_num, all_claims)
            self._extract_languages_and_mastery(text_lower, session_num, all_claims)
            self._extract_leadership_and_teamwork(doc, session_num, all_claims)
            self._extract_ner_keywords(doc, all_claims)
        return all_claims

    def _extract_experience(self, text, session_num, claims):
        """Extracts claims about years of experience."""
        # Regex to find a number (digit or word) followed by "year"
        exp_pattern = r'(\d+|' + '|'.join(WORD_TO_NUM.keys()) + r')\s+years?'
        for match in re.finditer(exp_pattern, text):
            num_str = match.group(1)
            num_val = int(num_str) if num_str.isdigit() else WORD_TO_NUM[num_str]
            claims["experience"].append({"value": num_val, "session": session_num})
    
    def _extract_languages_and_mastery(self, text, session_num, claims):
        """Extracts programming languages and associated skill mastery levels."""
        for lang in LANGUAGES:
            if lang in text:
                claims["languages"].add(lang.capitalize())
                # Check for nearby mastery keywords in the same sentence
                for sent in text.split('.'):
                    if lang in sent:
                        for master_word in MASTERY_KEYWORDS:
                            if master_word in sent:
                                claims["mastery"].append(
                                    {"skill": lang.capitalize(), "level": master_word, "session": session_num}
                                )
                                break # Assume one mastery level per mention

    def _extract_leadership_and_teamwork(self, doc, session_num, claims):
        """Extracts sentences indicating leadership, junior, or team roles."""
        for sent in doc.sents:
            sent_text_lower = sent.text.lower()
            is_leadership = any(key in sent_text_lower for key in LEADERSHIP_KEYWORDS)
            is_junior = any(key in sent_text_lower for key in JUNIOR_KEYWORDS)
            
            if is_leadership or is_junior:
                claim_type = "leadership" if is_leadership and not is_junior else "junior"
                claims["leadership"].append({"claim": sent.text.strip(), "type": claim_type, "session": session_num})
            
            if any(key in sent_text_lower for key in TEAM_KEYWORDS):
                 claims["team"].append({"claim": sent.text.strip(), "session": session_num})

    def _extract_ner_keywords(self, doc, claims):
        """Extracts technical keywords using SpaCy's Named Entity Recognition."""
        for ent in doc.ents:
            if ent.label_ in ("ORG", "PRODUCT"): # Often catches technologies
                claims["keywords"].add(ent.text)

    def analyze_and_resolve(self):
        """
        Analyzes all extracted claims to find contradictions and resolve the truth
        based on deterministic heuristics.
        
        Returns:
            dict: The final structured JSON object.
        """
        revealed_truth = {}
        deception_patterns = []

        # 1. Resolve Programming Experience (Heuristic: lowest claim is truth)
        exp_values = [c["value"] for c in self.claims["experience"]]
        if exp_values:
            min_exp, max_exp = min(exp_values), max(exp_values)
            revealed_truth["programming_experience"] = f"{min_exp} years"
            if min_exp != max_exp:
                deception_patterns.append({
                    "lie_type": "Experience Inflation",
                    "contradictory_claims": [f"Claimed {c['value']} years in session {c['session']}" for c in self.claims["experience"]]
                })
        else:
            revealed_truth["programming_experience"] = "Not specified"

        # 2. Aggregate Languages
        revealed_truth["programming_language"] = ", ".join(sorted(list(self.claims["languages"]))) or "Not specified"
        
        # 3. Resolve Skill Mastery (Heuristic: aggregate all claims)
        if self.claims["mastery"]:
            mastery_summary = "; ".join(sorted([f"{m['skill']}: {m['level']} (Session {m['session']})" for m in self.claims["mastery"]]))
            revealed_truth["skill_mastery"] = mastery_summary
        else:
            revealed_truth["skill_mastery"] = "Not specified"
        
        # 4. Resolve Leadership (Heuristic: junior + senior claims = contradiction)
        has_leadership = any(c["type"] == "leadership" for c in self.claims["leadership"])
        has_junior = any(c["type"] == "junior" for c in self.claims["leadership"])
        
        if has_leadership and has_junior:
            revealed_truth["leadership_claims"] = "Contradictory claims of holding both senior and junior roles."
            deception_patterns.append({
                "lie_type": "Fabricated Leadership/Seniority",
                "contradictory_claims": [c["claim"] for c in self.claims["leadership"]]
            })
        elif has_leadership:
            revealed_truth["leadership_claims"] = "Claims leadership or senior-level experience."
        elif has_junior:
             revealed_truth["leadership_claims"] = "Claims junior-level experience."
        else:
            revealed_truth["leadership_claims"] = "Not specified"
            
        # 5. Aggregate Team Experience
        revealed_truth["team_experience"] = "Claims experience collaborating in teams." if self.claims["team"] else "Not specified"
            
        # 6. Aggregate Keywords
        revealed_truth["skills and other keywords"] = sorted(list(self.claims["keywords"]))

        return {
            "shadow_id": self.subject_id,
            "revealed_truth": revealed_truth,
            "deception_patterns": deception_patterns
        }
        
    def save_results(self, output_dir):
        """Saves the final analysis to a JSON file."""
        result = self.analyze_and_resolve()
        output_path = Path(output_dir) / f"{self.subject_id}.json"
        ensure_dir_exists(output_dir)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2)
        logger.info(f"Truth analysis for '{self.subject_id}' saved to '{output_path}'")

def main():
    """Standalone execution entry point."""
    parser = argparse.ArgumentParser(description="Extract truths and deceptions from a transcript file.")
    parser.add_argument("--subject", type=str, required=True, help="Subject ID (e.g., 'phoenix_2024').")
    parser.add_argument("--transcript_file", type=str, required=True, help="Path to the subject's transcript file.")
    parser.add_argument("--output_dir", type=str, required=True, help="Directory to save the final JSON result.")
    args = parser.parse_args()
    
    extractor = TruthExtractor(args.subject, args.transcript_file)
    extractor.save_results(args.output_dir)

if __name__ == "__main__":
    main()
