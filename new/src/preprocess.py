import argparse
from pathlib import Path
import soundfile as sf
import torch
import torchaudio
import numpy as np
import noisereduce as nr
from src.utils import get_logger, ensure_dir_exists

logger = get_logger(__name__)

def preprocess_audio(input_file, output_file, target_sr=16000):
    """
    Loads an audio file, resamples to target_sr, converts to mono,
    applies noise reduction, and saves the cleaned audio.
    
    Args:
        input_file (str): Path to the input audio file.
        output_file (str or Path): Path to save the processed audio file.
        target_sr (int): The target sample rate for the output audio.
    """
    try:
        logger.info(f"Starting preprocessing for '{Path(input_file).name}'...")
        
        # 1. Load audio file using torchaudio
        waveform, sr = torchaudio.load(input_file)
        
        # 2. Resample to target sample rate if necessary
        if sr != target_sr:
            resampler = torchaudio.transforms.Resample(orig_freq=sr, new_freq=target_sr)
            waveform = resampler(waveform)
            logger.info(f"Resampled from {sr} Hz to {target_sr} Hz.")
        
        # 3. Convert to mono by averaging channels if the audio is stereo
        if waveform.shape[0] > 1:
            waveform = torch.mean(waveform, dim=0, keepdim=True)
            logger.info("Converted audio to mono.")
            
        # 4. Denoise the audio using noisereduce
        # Convert to numpy array for compatibility with the library
        audio_data_np = waveform.squeeze().numpy()
        
        # Perform noise reduction
        reduced_noise_waveform = nr.reduce_noise(y=audio_data_np, sr=target_sr, stationary=False)
        logger.info("Applied noise reduction.")

        # 5. Save the processed audio file
        ensure_dir_exists(Path(output_file).parent)
        sf.write(output_file, reduced_noise_waveform, target_sr)
        logger.info(f"Successfully preprocessed and saved audio to '{output_file}'")
        
    except Exception as e:
        logger.error(f"Failed to process {input_file}. Error: {e}")
        raise

def main():
    """Standalone execution entry point."""
    parser = argparse.ArgumentParser(description="Preprocess a single audio file (resample, mono, denoise).")
    parser.add_argument("--input_file", type=str, required=True, help="Path to the input audio file.")
    parser.add_argument("--output_file", type=str, required=True, help="Path to save the preprocessed audio file.")
    parser.add_argument("--sr", type=int, default=16000, help="Target sample rate.")
    args = parser.parse_args()
    
    preprocess_audio(args.input_file, args.output_file, args.sr)

if __name__ == "__main__":
    main()
