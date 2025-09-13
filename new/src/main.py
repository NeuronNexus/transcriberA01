import argparse
from pathlib import Path
from src.utils import get_logger, ensure_dir_exists, get_subject_files
from src.preprocess import preprocess_audio
from src.asr import transcribe_sessions
from src.truth_extractor import TruthExtractor

# Define base paths relative to the project root for robustness
# __file__ -> main.py -> src/ -> truth_weaver/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PREPROCESSED_DIR = PROJECT_ROOT / "preprocessed"
TRANSCRIPTS_DIR = PROJECT_ROOT / "transcripts"
RESULTS_DIR = PROJECT_ROOT / "results"

logger = get_logger(__name__)

def run_full_pipeline(subject_id, audio_dir):
    """
    Executes the complete Truth Weaver pipeline for a single subject, from
    audio preprocessing to final JSON generation.
    
    Args:
        subject_id (str): The ID of the subject to process.
        audio_dir (str): The directory where the subject's audio files are located.
    """
    logger.info(f"===== Starting Truth Weaver Pipeline for Subject: {subject_id} =====")

    # 0. Setup: Ensure all output directories exist
    ensure_dir_exists(PREPROCESSED_DIR)
    ensure_dir_exists(TRANSCRIPTS_DIR)
    ensure_dir_exists(RESULTS_DIR)
    
    try:
        # 1. Preprocessing Stage
        logger.info("--- Stage 1: Preprocessing Audio Files ---")
        input_audio_files = get_subject_files(subject_id, audio_dir)
        for i, file_path in enumerate(input_audio_files):
            session_num = i + 1
            output_path = PREPROCESSED_DIR / f"{subject_id}_session{session_num}.wav"
            preprocess_audio(file_path, output_path)

        # 2. ASR (Transcription) Stage
        logger.info("\n--- Stage 2: Transcribing Audio to Text ---")
        transcript_file_path = TRANSCRIPTS_DIR / f"{subject_id}.txt"
        transcribe_sessions(subject_id, PREPROCESSED_DIR, TRANSCRIPTS_DIR)
        
        if not transcript_file_path.exists():
            raise RuntimeError("Transcription failed to produce an output file. Aborting.")

        # 3. Truth Extraction Stage
        logger.info("\n--- Stage 3: Extracting Truth and Deception Patterns ---")
        extractor = TruthExtractor(subject_id, transcript_file_path)
        extractor.save_results(RESULTS_DIR)

        logger.info(f"\n===== Pipeline for Subject '{subject_id}' Completed Successfully =====")
        logger.info(f"  - Transcript saved to: {TRANSCRIPTS_DIR / f'{subject_id}.txt'}")
        logger.info(f"  - JSON results saved to: {RESULTS_DIR / f'{subject_id}.json'}")

    except Exception as e:
        logger.error(f"Pipeline execution failed for subject '{subject_id}'. Error: {e}")
        return

def main():
    """Main entry point for running the pipeline from the command line."""
    parser = argparse.ArgumentParser(description="Run the full Truth Weaver pipeline for a subject.")
    parser.add_argument("--subject", type=str, required=True, 
                        help="Subject ID (e.g., 'phoenix_2024') which is the prefix of the audio files.")
    parser.add_argument("--audio_dir", type=str, default="audio",
                        help="Path to the directory containing the 5 audio session files. Defaults to 'audio/'.")
    
    args = parser.parse_args()
    
    run_full_pipeline(args.subject, args.audio_dir)

if __name__ == '__main__':
    main()
