import numpy as np
import matplotlib.pyplot as plt
import scipy.signal
from pydub import AudioSegment

# Load MP3 file
def load_mp3(file_path):
    audio = AudioSegment.from_mp3(file_path)
    samples = np.array(audio.get_array_of_samples(), dtype=np.float32)

    # Normalize samples to range -1.0 to 1.0
    samples /= np.max(np.abs(samples))

    if audio.channels == 2:
        samples = samples.reshape(-1, 2)  # Convert stereo to 2D array (left, right)

    return audio, samples

# Detect peaks
def detect_peaks(samples, threshold=0.5, distance=1000):
    peaks, _ = scipy.signal.find_peaks(np.abs(samples), height=threshold, distance=distance)
    return peaks

# Suppress peaks instead of muting them
def suppress_peaks(audio, samples, peaks, window_ms=10, target_value=0.25):
    sample_rate = audio.frame_rate  # Get sample rate
    window_samples = int((window_ms / 1000) * sample_rate)  # Convert ms to samples

    audio_samples = np.array(audio.get_array_of_samples(), dtype=np.float32)

    for peak in peaks:
        start = max(0, peak - window_samples // 2)
        end = min(len(audio_samples), peak + window_samples // 2)

        peak_value = np.max(np.abs(samples[start:end]))

        if peak_value > target_value:
            scale_factor = target_value / peak_value  # Calculate scale factor
            audio_samples[start:end] *= scale_factor  # Apply suppression

    # Convert back to an AudioSegment
    processed_audio = audio._spawn(audio_samples.astype(np.int16).tobytes())
    return processed_audio

# Plot waveform with peaks
def plot_peaks(samples, peaks, output_image="peaks.png"):
    plt.figure(figsize=(12, 6))
    plt.plot(samples, label="Audio Signal", color="blue")
    plt.scatter(peaks, samples[peaks], color="red", label="Peaks", marker="o")
    plt.xlabel("Sample Index")
    plt.ylabel("Amplitude")
    plt.title("Peak Detection in Audio Signal")
    plt.legend()
    plt.savefig(output_image)
    plt.show()

# Main function
def process_audio(input_mp3, output_mp3, threshold=0.5, window_ms=20, target_value=0.25):
    audio, samples = load_mp3(input_mp3)

    if samples.ndim == 2:
        samples = samples[:, 0]  # Use only one channel if stereo

    peaks = detect_peaks(samples, threshold)
    print(f"Detected {len(peaks)} peaks above threshold {threshold}")

    # Step 1: Suppress the peaks gradually
    suppressed_audio = suppress_peaks(audio, samples, peaks, window_ms, target_value)

    suppressed_audio.export(output_mp3, format="mp3")
    print(f"Processed audio saved as: {output_mp3}")

# Example usage
input_file = "recording_output.mp3"  # Change to your MP3 file
output_file = "output.mp3"

process_audio(input_file, output_file, threshold=0.5, window_ms=20, target_value=0.25)
