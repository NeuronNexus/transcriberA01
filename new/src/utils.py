import os
import logging
from pathlib import Path

# Configure a basic logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def get_logger(name):
    """
    Returns a configured logger instance for a given module.
    
    Args:
        name (str): The name of the logger, typically __name__.

    Returns:
        logging.Logger: A configured logger instance.
    """
    return logging.getLogger(name)

def ensure_dir_exists(path):
    """
    Ensures that a directory exists, creating it if necessary.
    
    Args:
        path (str or Path): The path to the directory.
    """
    Path(path).mkdir(parents=True, exist_ok=True)

def get_subject_files(subject_id, audio_dir, num_sessions=5):
    """
    Generates a list of expected audio file paths for a given subject.
    Raises an error if any of the files are not found.
    
    Args:
        subject_id (str): The ID of the subject (e.g., 'phoenix_2024').
        audio_dir (str or Path): The directory containing the audio files.
        num_sessions (int): The number of sessions to look for.
        
    Returns:
        list: A list of full file paths for the subject's sessions.
    
    Raises:
        FileNotFoundError: If any of the session audio files are missing.
    """
    files = []
    base_path = Path(audio_dir)
    for i in range(1, num_sessions + 1):
        file_path = base_path / f"{subject_id}_session{i}.mp3"
        if not file_path.exists():
            raise FileNotFoundError(f"Required audio file not found: {file_path}")
        files.append(str(file_path))
    return files

