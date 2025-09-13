Truth Weaver
Truth Weaver is a Python-based system designed for "The Whispering Shadows Mystery" challenge in Innov8 3.0. It processes a series of audio interview sessions from a single subject to uncover the consistent truth by transcribing the audio, identifying factual claims, detecting contradictions, and summarizing the findings in a structured format.

The system follows a modular pipeline:

Audio Preprocessing: Cleans and standardizes raw audio files to improve transcription accuracy.

Automatic Speech Recognition (ASR): Transcribes the cleaned audio into text using OpenAI's Whisper model.

Truth Extraction: Analyzes the combined transcript to extract key claims, identify contradictions using deterministic heuristics, and resolve a final "revealed truth".

Project Structure
truth_weaver/
├─ audio/                # Input audio files (e.g., phoenix_2024_session1.mp3)
├─ preprocessed/         # Stores cleaned audio files
├─ transcripts/          # Stores generated transcript .txt files
├─ results/              # Stores final .json outputs
├─ src/
│   ├─ preprocess.py     # Audio cleaning and normalization
│   ├─ asr.py            # Speech-to-text transcription
│   ├─ truth_extractor.py# Contradiction detection and JSON generation
│   ├─ evaluate.py       # (Optional) Evaluation against ground truth
│   ├─ utils.py          # Helper functions and utilities
│   └─ main.py           # Main pipeline orchestrator
├─ requirements.txt      # Project dependencies
└─ README.md             # This file

Setup and Installation
Prerequisites
Python 3.9+

ffmpeg: This is a critical dependency for openai-whisper and torchaudio.

macOS (via Homebrew): brew install ffmpeg

Ubuntu/Debian: sudo apt update && sudo apt install ffmpeg

Windows (via Chocolatey): choco install ffmpeg

Installation Steps
Clone the repository (or create the project folder):

git clone <your-repo-url>
cd truth_weaver

Create a virtual environment (recommended):

python -m venv venv
source venv/bin/activate  # On Windows, use `venv\Scripts\activate`

Install the required Python packages:

pip install -r requirements.txt

Download NLP models:
The truth extractor uses a spaCy model for NLP tasks. This will be downloaded automatically on the first run, but you can pre-download it to speed up the initial execution:

python -m spacy download en_core_web_sm

The sentence-transformers model will also be downloaded on its first use.

Usage
Place the subject's 5 .mp3 audio files inside the audio/ directory. The files must follow the naming convention: {subject_id}_session{n}.mp3.

To run the full pipeline for a single subject, use src/main.py.

Example Command
To process the subject phoenix_2024 whose audio files are in the audio/ directory:

python src/main.py --subject phoenix_2024 --audio_dir audio/

This command will:

Create preprocessed/, transcripts/, and results/ directories if they don't exist.

Clean the 5 audio files and save them to preprocessed/.

Transcribe the cleaned audio and create transcripts/phoenix_2024.txt.

Analyze the transcript, extract truths, and create results/phoenix_2024.json.

Running Modules Individually
Each module can also be run as a standalone script for debugging or partial processing.

Preprocessing:

python src/preprocess.py --input_file audio/phoenix_2024_session1.mp3 --output_file preprocessed/phoenix_2024_session1.wav

ASR (on preprocessed files):

python src/asr.py --subject phoenix_2024 --preprocessed_dir preprocessed/ --output_dir transcripts/

Truth Extraction (on a transcript):

python src/truth_extractor.py --subject phoenix_2024 --transcript_file transcripts/phoenix_2024.txt --output_dir results/

Outputs
Transcript (transcripts/phoenix_2024.txt): A single text file containing the concatenated transcriptions for all 5 sessions, separated by headers.

JSON Report (results/phoenix_2024.json): A structured JSON file containing the final analysis, including the resolved truth and detected deception patterns.