"""Sonido "ding" de Krovo: avisa que ya está listo para escucharte.

Para cambiar el sonido, reemplaza el archivo assets/sounds/wake.wav por otro
archivo .wav (mismo nombre). No hace falta tocar el código.

Se reproduce en un hilo aparte para no frenar a Krovo, igual que el anuncio
del código de activación (src/utils/activation_announcer.py).
"""

from __future__ import annotations

import threading
import wave

import numpy as np

from src.logging import get_logger
from src.utils.resource_finder import get_assets_dir

logger = get_logger()

_ARCHIVO = "wake.wav"
_lock = threading.Lock()
_hilo: threading.Thread | None = None


def _leer_wav():
    """Lee el archivo del ding y lo devuelve como audio (-1.0 a 1.0) y su frecuencia."""
    ruta = get_assets_dir() / "sounds" / _ARCHIVO
    if not ruta.exists():
        logger.debug("No existe el sonido de activación: %s", ruta)
        return None
    with wave.open(str(ruta), "rb") as w:
        canales = w.getnchannels()
        frecuencia = w.getframerate()
        datos = w.readframes(w.getnframes())
        ancho = w.getsampwidth()
    if ancho != 2:
        logger.warning("El sonido de activación debe ser WAV de 16 bits: %s", ruta)
        return None
    audio = np.frombuffer(datos, dtype=np.int16).astype(np.float32) / 32768.0
    if canales > 1:
        audio = audio.reshape(-1, canales).mean(axis=1)  # a un solo canal
    return audio, frecuencia


def _reproducir() -> None:
    try:
        import sounddevice as sd

        leido = _leer_wav()
        if leido is None:
            return
        audio, frecuencia = leido
        with sd.OutputStream(samplerate=frecuencia, channels=1, dtype="float32") as salida:
            salida.write(audio.reshape(-1, 1))
    except Exception as e:
        logger.warning("No se pudo reproducir el sonido de activación: %s", e)


def play_wake_sound() -> None:
    """Reproduce el "ding" de Krovo sin bloquear (si ya está sonando, no lo repite)."""
    global _hilo
    with _lock:
        if _hilo is not None and _hilo.is_alive():
            return
        _hilo = threading.Thread(target=_reproducir, name="krovo-ding", daemon=True)
        _hilo.start()
