from pydub import AudioSegment
audio= AudioSegment.from_wav("output.wav")
audio= audio.set_frame_rate(44100) # set frame rate to 44100 Hz
audio= audio+6 # increase volume by 6dB
audio.export("output.mp3", format="mp3")