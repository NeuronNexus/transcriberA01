import argparse
import whisper
from pathlib import Path
from src.utils import get_logger, ensure_dir_exists

logger = get_logger(__name__)

def transcribe_sessions(subject_id, preprocessed_dir, output_dir, model_name="base.en"):
    """
    Transcribes all 5 preprocessed audio sessions for a subject using Whisper
    and saves them into a single formatted .txt file.
    
    Args:
        subject_id (str): The subject ID (e.g., 'phoenix_2024').
        preprocessed_dir (str or Path): Directory with preprocessed audio files.
        output_dir (str or Path): Directory to save the final transcript.
        model_name (str): Name of the Whisper model to use (e.g., 'tiny.en', 'base.en').
    """
    logger.info(f"Loading Whisper model '{model_name}'...")
    try:
        model = whisper.load_model(model_name)
    except Exception as e:
        logger.error(f"Failed to load Whisper model. Ensure it's installed or accessible. Error: {e}")
        return

    full_transcript_parts = []
    
    for i in range(1, 6):
        session_file = Path(preprocessed_dir) / f"{subject_id}_session{i}.wav"
        if not session_file.exists():
            logger.warning(f"Session file not found, skipping: {session_file}")
            continue
            
        logger.info(f"Transcribing '{session_file.name}'...")
        try:
            # Transcribe audio. Using fp16=False is safer for CPU-based execution.
            result = model.transcribe(str(session_file), fp16=False) 
            transcript_text = result["text"].strip()
            
            full_transcript_parts.append(f"--- Session {i} ---")
            full_transcript_parts.append(transcript_text)
            
        except Exception as e:
            logger.error(f"Error during transcription of {session_file.name}: {e}")
            full_transcript_parts.append(f"--- Session {i} ---")
            full_transcript_parts.append("[Transcription failed for this session.]")

    # Save the combined transcript to the output directory
    output_path = Path(output_dir) / f"{subject_id}.txt"
    ensure_dir_exists(output_dir)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(full_transcript_parts))
        
    logger.info(f"Full transcript for subject '{subject_id}' saved to '{output_path}'")

def main():
    """Standalone execution entry point."""
    parser = argparse.ArgumentParser(description="Transcribe preprocessed audio files for a subject.")
    parser.add_argument("--subject", type=str, required=True, help="Subject ID (e.g., 'phoenix_2024').")
    parser.add_argument("--preprocessed_dir", type=str, required=True, help="Directory with preprocessed audio files.")
    parser.add_argument("--output_dir", type=str, required=True, help="Directory to save the final transcript file.")
    parser.add_argument("--model", type=str, default="base.en", help="Whisper model to use (e.g., 'tiny.en', 'base.en').")
    args = parser.parse_args()
    
    transcribe_sessions(args.subject, args.preprocessed_dir, args.output_dir, args.model)

if __name__ == "__main__":
    main()
