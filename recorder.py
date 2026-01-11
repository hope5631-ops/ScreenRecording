import cv2
import numpy as np
import mss
import time
import threading
import os
import sys
import pyaudiowpatch as pyaudio
import wave
import subprocess
import shutil
import tempfile
import logging
from moviepy import VideoFileClip, AudioFileClip

# Setup logging
log_file = os.path.join(os.path.expanduser("~"), "ScreenRecorderPro_Debug.log")
logging.basicConfig(
    filename=log_file,
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class AudioRecorder:
    """Clean system audio recording using WASAPI loopback"""
    def __init__(self, filename="temp_audio.wav"):
        self.filename = filename
        self.recording = False
        self._thread = None
        self.p = pyaudio.PyAudio()
        self.stream = None

    def find_loopback_device(self):
        """Find WASAPI loopback device for system audio"""
        try:
            wasapi_info = self.p.get_host_api_info_by_type(pyaudio.paWASAPI)
        except OSError:
            logging.error("WASAPI not available")
            return None
        
        default_speakers = self.p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
        
        if not default_speakers["isLoopbackDevice"]:
            # Find the loopback device for the default speakers
            for loopback in self.p.get_loopback_device_info_generator():
                if default_speakers["name"] in loopback["name"]:
                    logging.info(f"Found loopback device: {loopback['name']}")
                    return loopback
        
        logging.info(f"Using default speakers as loopback: {default_speakers['name']}")
        return default_speakers

    def start(self):
        device = self.find_loopback_device()
        if not device:
            logging.error("No loopback device found")
            return False
        
        self.recording = True
        self.sample_rate = int(device["defaultSampleRate"])
        self.channels = 2
        
        try:
            self.stream = self.p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=device["index"],
                frames_per_buffer=1024
            )
            logging.info(f"Audio stream opened - {self.sample_rate}Hz, {self.channels} channels")
        except Exception as e:
            logging.error(f"Failed to open audio stream: {e}")
            return False
        
        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()
        return True

    def _record_loop(self):
        frames = []
        while self.recording:
            try:
                data = self.stream.read(1024, exception_on_overflow=False)
                frames.append(data)
            except:
                break
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        # Save to WAV file
        try:
            wf = wave.open(self.filename, 'wb')
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.p.get_sample_size(pyaudio.paInt16))
            wf.setframerate(self.sample_rate)
            wf.writeframes(b''.join(frames))
            wf.close()
            logging.info(f"Audio saved to {self.filename}")
        except Exception as e:
            logging.error(f"Failed to save audio file: {e}")

    def stop(self):
        self.recording = False
        if self._thread:
            self._thread.join()

class ScreenRecorder:
    """
    Handles screen capture and optional audio capture using WASAPI loopback.
    """
    def __init__(self, area=None, fps=20.0, output_file="recording.mp4", record_audio=True, audio_device_index=None):
        self.area = area
        self.fps = fps
        self.output_file = output_file
        self.record_audio = record_audio
        
        self.recording = False
        self.video_thread = None
        
        # Audio settings
        # Use system temp directory for temporary files (safe for installed apps)
        temp_dir = tempfile.gettempdir()
        self.audio_filename = os.path.join(temp_dir, "temp_audio_srpro.wav")
        self.video_filename = os.path.join(temp_dir, "temp_video_srpro.mp4")
        self.audio_recorder = AudioRecorder(self.audio_filename)
        
        # Video settings
        self.fourcc = cv2.VideoWriter_fourcc(*'mp4v')

    def get_ffmpeg_path(self):
        """Get the path to the bundled ffmpeg executable."""
        if getattr(sys, 'frozen', False):
            # Running as PyInstaller executable
            base_path = sys._MEIPASS
        else:
            # Running as script
            base_path = os.path.dirname(os.path.abspath(__file__))
            
        ffmpeg_path = os.path.join(base_path, 'ffmpeg.exe')
        
        # Fallback to system path if bundled file not found
        if not os.path.exists(ffmpeg_path):
            logging.warning("Bundled FFmpeg not found, falling back to system 'ffmpeg'")
            return 'ffmpeg'
            
        return ffmpeg_path

    def start(self):
        """Starts the recording threads."""
        if not self.recording:
            # Clean up any leftover temp files
            for f in [self.video_filename, self.audio_filename]:
                if os.path.exists(f):
                    try: os.remove(f)
                    except: pass
            
            self.recording = True
            
            # Start Audio first
            if self.record_audio:
                if not self.audio_recorder.start():
                    logging.error("Audio recording failed to start")
            
            # Start Video
            self.video_thread = threading.Thread(target=self._record_video, daemon=True)
            self.video_thread.start()

    def stop(self):
        """Stops the recording threads."""
        if not self.recording:
            return
            
        self.recording = False
        if self.video_thread:
            self.video_thread.join()
        if self.record_audio:
            self.audio_recorder.stop()
        
        logging.info("All recording threads stopped and handles released.")

    def finalize(self, final_output_path):
        """Merges temp files into the final output path using FFmpeg."""
        self.output_file = final_output_path
        
        if self.record_audio and os.path.exists(self.audio_filename):
            self._merge_with_ffmpeg()
        else:
            # No audio, just rename video
            if os.path.exists(self.video_filename):
                if os.path.exists(self.output_file):
                    os.remove(self.output_file)
                import shutil
                shutil.move(self.video_filename, self.output_file)
                logging.info(f"Saved video (no audio) to {self.output_file}")

    def cancel(self):
        """Stops recording and deletes all temp files."""
        self.recording = False
        if self.video_thread: self.video_thread.join()
        if self.record_audio: self.audio_recorder.stop()
        
        for f in [self.video_filename, self.audio_filename, self.output_file]:
            if os.path.exists(f):
                try: os.remove(f)
                except: pass

    def _record_video(self):
        with mss.mss() as sct:
            if self.area is None:
                monitor = sct.monitors[1]
            else:
                monitor = self.area

            width = int(monitor["width"])
            height = int(monitor["height"])
            if width % 2 != 0: width -= 1
            if height % 2 != 0: height -= 1
            monitor["width"] = width
            monitor["height"] = height

            out = cv2.VideoWriter(self.video_filename, self.fourcc, self.fps, (width, height))
            
            frame_interval = 1.0 / self.fps
            while self.recording:
                start_time = time.time()
                img = sct.grab(monitor)
                frame = cv2.cvtColor(np.array(img), cv2.COLOR_BGRA2BGR)
                out.write(frame)
                
                elapsed = time.time() - start_time
                wait_time = frame_interval - elapsed
                if wait_time > 0:
                    time.sleep(wait_time)
                
            out.release()
            logging.info("Video recording finished")

    def _merge_with_ffmpeg(self):
        """Merge video and audio using FFmpeg (clean, no processing)"""
        logging.info("Starting _merge_with_ffmpeg")
        # If audio recording is disabled, just rename video file
        if not self.record_audio:
            logging.info("Audio recording disabled. Saving video only.")
            if os.path.exists(self.video_filename):
                if os.path.exists(self.output_file):
                    try: os.remove(self.output_file)
                    except: pass
                
                try:
                    # Rename/Move temp video to output
                    import shutil
                    shutil.move(self.video_filename, self.output_file)
                    logging.info(f"Saved video to {self.output_file}")
                except OSError as e:
                    logging.error(f"Error saving video file: {e}")
            else:
                logging.error("Temp video file does not exist!")
            return

        try:
            logging.info("Starting FFmpeg merge...")
            
            # Determine FFmpeg path
            ffmpeg_exe = self.get_ffmpeg_path()
            logging.info(f"Using FFmpeg at: {ffmpeg_exe}")
            
            if not os.path.exists(ffmpeg_exe) and ffmpeg_exe != 'ffmpeg':
                 logging.error(f"FFmpeg executable not found at: {ffmpeg_exe}")

            if not os.path.exists(self.video_filename):
                logging.error(f"Video temp file missing: {self.video_filename}")
            if not os.path.exists(self.audio_filename):
                logging.error(f"Audio temp file missing: {self.audio_filename}")

            # Use FFmpeg to merge
            cmd = [
                ffmpeg_exe, '-y',
                '-i', self.video_filename,
                '-i', self.audio_filename,
                '-map', '0:v:0',
                '-map', '1:a:0',
                '-c:v', 'copy',  # Copy video without re-encoding
                '-c:a', 'aac',   # Encode audio to AAC
                '-shortest',     # Match shortest stream
                self.output_file
            ]
            
            logging.info(f"Running command: {cmd}")
            
            # Run FFmpeg
            import subprocess
            # Use encoding='utf-8' and errors='replace' to prevent cp949 decode errors
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                encoding='utf-8',
                errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode != 0:
                logging.error(f"FFmpeg failed with code {result.returncode}")
                logging.error(f"FFmpeg stderr: {result.stderr}")
            else:
                logging.info(f"FFmpeg merge successful. Saved to {self.output_file}")
                
        except Exception as e:
            logging.exception(f"Exception during FFmpeg merge: {e}")

if __name__ == "__main__":
    print("Recording for 5 seconds with audio...")
    recorder = ScreenRecorder(fps=20.0, output_file="test_audio_record.mp4", record_audio=True)
    recorder.start()
    time.sleep(5)
    recorder.stop()
    recorder.finalize("test_audio_record.mp4")
    print("Done. Saved to test_audio_record.mp4")
