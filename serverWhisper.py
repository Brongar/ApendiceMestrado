import asyncio
import time
import re
from datetime import datetime
from collections import deque

import numpy as np
import websockets
from faster_whisper import WhisperModel

from hoitranslator import TradutorPTParaLibras


# =====================================================
# PARÂMETROS GERAIS DO SISTEMA
# =====================================================
SAMPLE_RATE = 16000

VAD_WINDOW_MS = 100
VAD_WINDOW_SAMPLES = int(SAMPLE_RATE * VAD_WINDOW_MS / 1000)

ENERGY_THRESHOLD = 0.02
SILENCE_DURATION_MS = 1000
SILENCE_SAMPLES = int(SAMPLE_RATE * SILENCE_DURATION_MS / 1000)

MIN_SPEECH_DURATION_MS = 500
MAX_CHUNK_DURATION_MS = 4000
OVERLAP_DURATION_MS = 500

MIN_SPEECH_SAMPLES = int(SAMPLE_RATE * MIN_SPEECH_DURATION_MS / 1000)
MAX_CHUNK_SAMPLES = int(SAMPLE_RATE * MAX_CHUNK_DURATION_MS / 1000)
OVERLAP_SAMPLES = int(SAMPLE_RATE * OVERLAP_DURATION_MS / 1000)

MIN_SPEECH_RATIO = 0.25
SMOOTHING_WINDOW = 5
CONTEXT_WORDS = 3


# =====================================================
# INICIALIZAÇÃO DOS MODELOS
# =====================================================
whisper_model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8",
    num_workers=2,
    cpu_threads=4
)

translator = TradutorPTParaLibras("my_awesome_pt_libras_model")


# =====================================================
# DETECÇÃO DE ATIVIDADE DE VOZ (VAD)
# =====================================================
class VoiceActivityDetector:
    def __init__(self, threshold: float, smoothing_window: int):
        self.threshold = threshold
        self.energy_history = deque(maxlen=smoothing_window)
        self.is_speaking = False
        self.silence_counter = 0

    @staticmethod
    def compute_energy(signal: np.ndarray) -> float:
        return float(np.sqrt(np.mean(signal ** 2)))

    def update(self, window: np.ndarray, buffer_size: int) -> dict:
        energy = self.compute_energy(window)
        self.energy_history.append(energy)

        avg_energy = float(np.mean(self.energy_history))
        speech_detected = avg_energy > self.threshold

        end_of_speech = False
        force_chunk = False

        if speech_detected:
            self.is_speaking = True
            self.silence_counter = 0

            if buffer_size >= MAX_CHUNK_SAMPLES:
                force_chunk = True
        else:
            if self.is_speaking:
                self.silence_counter += 1
                if self.silence_counter >= (SILENCE_SAMPLES // VAD_WINDOW_SAMPLES):
                    end_of_speech = True
                    self.is_speaking = False
                    self.silence_counter = 0

        return {
            "speech": speech_detected,
            "end_of_speech": end_of_speech,
            "force_chunk": force_chunk,
            "is_speaking": self.is_speaking
        }


# =====================================================
# FUNÇÕES AUXILIARES DE PROCESSAMENTO
# =====================================================
def calculate_speech_ratio(audio: np.ndarray) -> float:
    window_size = VAD_WINDOW_SAMPLES
    num_windows = len(audio) // window_size

    if num_windows == 0:
        return 0.0

    speech_windows = 0
    for i in range(num_windows):
        segment = audio[i * window_size:(i + 1) * window_size]
        if np.sqrt(np.mean(segment ** 2)) > ENERGY_THRESHOLD:
            speech_windows += 1

    return speech_windows / num_windows


def validate_audio(audio: np.ndarray) -> bool:
    duration = len(audio) / SAMPLE_RATE

    if duration < MIN_SPEECH_DURATION_MS / 1000:
        return False

    if calculate_speech_ratio(audio) < MIN_SPEECH_RATIO:
        return False

    if np.abs(audio).max() < 0.01:
        return False

    return True


def normalize_text(text: str) -> str:
    if not text:
        return ""

    text = text.lower().strip()

    spoken_punctuation = [
        "ponto", "vírgula", "interrogação", "exclamação",
        "dois pontos", "ponto final", "reticências"
    ]

    for term in spoken_punctuation:
        text = text.replace(term, "")

    text = re.sub(r"[^\w\sáàâãéèêíóôõúç]", "", text)
    return " ".join(text.split())


def extract_context(text: str, max_words: int) -> str:
    words = text.split()
    return " ".join(words[-max_words:]) if len(words) > max_words else text


def clean_gloss(gloss: str) -> str:
    return " ".join(
        gloss.replace("<pad>", "")
             .replace("</s>", "")
             .replace("<unk>", "")
             .split()
    )


# =====================================================
# TRANSCRIÇÃO COM WHISPER
# =====================================================
async def transcribe_audio(audio: np.ndarray) -> tuple[str, float]:
    audio = audio.astype(np.float32)
    audio -= np.mean(audio)

    max_val = np.abs(audio).max()
    if max_val > 0:
        audio /= (max_val * 1.1)

    segments, info = whisper_model.transcribe(
        audio,
        language="pt",
        beam_size=5,
        best_of=5,
        temperature=[0.0, 0.2, 0.4],
        vad_filter=True,
        condition_on_previous_text=False,
        initial_prompt="Transcreva em português brasileiro."
    )

    text = " ".join(seg.text.strip() for seg in segments if seg.text)
    return text.strip(), float(info.language_probability)


# =====================================================
# PROCESSAMENTO COMPLETO DO CHUNK
# =====================================================
async def process_chunk(audio: np.ndarray, context: str):
    if not validate_audio(audio):
        return None, None, context

    text, confidence = await transcribe_audio(audio)

    if not text or confidence < 0.5:
        return None, None, context

    new_context = extract_context(text, CONTEXT_WORDS)

    normalized = normalize_text(text)
    if not normalized:
        return None, None, new_context

    gloss = translator.traduzir(normalized)
    gloss = clean_gloss(gloss)

    return text, gloss, new_context


# =====================================================
# HANDLER WEBSOCKET
# =====================================================
async def websocket_handler(websocket):
    vad = VoiceActivityDetector(ENERGY_THRESHOLD, SMOOTHING_WINDOW)

    audio_buffer = np.array([], dtype=np.float32)
    speech_buffer = np.array([], dtype=np.float32)
    overlap_buffer = np.array([], dtype=np.float32)
    context = ""

    async for message in websocket:
        pcm = np.frombuffer(message, dtype=np.float32)
        audio_buffer = np.concatenate([audio_buffer, pcm])

        while len(audio_buffer) >= VAD_WINDOW_SAMPLES:
            window = audio_buffer[:VAD_WINDOW_SAMPLES]
            audio_buffer = audio_buffer[VAD_WINDOW_SAMPLES:]

            state = vad.update(window, len(speech_buffer))

            if state["is_speaking"]:
                speech_buffer = np.concatenate([speech_buffer, window])

            should_process = False

            if state["end_of_speech"] and len(speech_buffer) >= MIN_SPEECH_SAMPLES:
                should_process = True
                overlap_buffer = np.array([], dtype=np.float32)

            elif state["force_chunk"] and len(speech_buffer) >= MIN_SPEECH_SAMPLES:
                should_process = True
                overlap_buffer = speech_buffer[-OVERLAP_SAMPLES:].copy()

            if should_process:
                audio_chunk = speech_buffer.copy()
                speech_buffer = overlap_buffer.copy()

                text, gloss, context = await process_chunk(audio_chunk, context)

                if gloss:
                    await websocket.send(gloss)


# =====================================================
# INICIALIZAÇÃO DO SERVIDOR
# =====================================================
async def main():
    async with websockets.serve(
        websocket_handler,
        "0.0.0.0",
        8765,
        ping_interval=20,
        ping_timeout=10,
        max_size=10 ** 7
    ):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
