# voice_assistant/tts_processing.py
from pydub import AudioSegment, effects
import numpy as np
import tempfile

def change_pitch_keep_length(sound: AudioSegment, pitch_factor: float, speed_factor: float=1.0):
    if pitch_factor != 1.0:
        new_frame = int(sound.frame_rate * pitch_factor)
        pitched = sound._spawn(sound.raw_data, overrides={"frame_rate": new_frame})
        pitched = pitched.set_frame_rate(sound.frame_rate)
    else:
        pitched = sound
    if speed_factor != 1.0:
        new_frame2 = int(pitched.frame_rate * speed_factor)
        stretched = pitched._spawn(pitched.raw_data, overrides={"frame_rate": new_frame2})
        stretched = stretched.set_frame_rate(pitched.frame_rate)
        return stretched
    return pitched

def add_noise(sound: AudioSegment, intensity=0.03):
    samples = np.array(sound.get_array_of_samples()).astype(np.float32)
    if sound.channels == 2:
        samples = samples.reshape((-1,2))
    noise = np.random.normal(0, 32767 * intensity, size=samples.shape)
    noisy = samples + noise
    noisy = np.clip(noisy, -32768, 32767).astype(np.int16)
    return sound._spawn(noisy.tobytes())

def chest_underlay(sound: AudioSegment, factor=0.82, gain_db=-10):
    low = change_pitch_keep_length(sound, factor, speed_factor=1.0)
    low = low.low_pass_filter(450)
    low = low - abs(gain_db)
    return low

def bass_enrich(sound: AudioSegment, boost_db=6, cutoff=200):
    low = sound.low_pass_filter(cutoff) - 6
    louder = low + boost_db
    return sound.overlay(louder, gain_during_overlay=-6)

def apply_processing(src_mp3_path: str, pitch: float, bass: int, noise: float, speed: float, lowpass: int, highpass: int) -> str:
    orig = AudioSegment.from_file(src_mp3_path, format="mp3")
    orig = effects.normalize(orig)
    main = change_pitch_keep_length(orig, pitch, speed_factor=speed)
    main_eq = main.low_pass_filter(lowpass).high_pass_filter(highpass)
    chest = chest_underlay(main, factor=max(0.7, pitch - 0.1), gain_db=-10)
    mixed = main_eq.overlay(chest)
    mixed = bass_enrich(mixed, boost_db=bass, cutoff=220)
    if noise > 0:
        try:
            mixed = add_noise(mixed, noise)
        except Exception:
            pass
    final = effects.normalize(mixed)
    out_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    out_path = out_tmp.name
    out_tmp.close()
    final.export(out_path, format="mp3", bitrate="192k")
    return out_path
