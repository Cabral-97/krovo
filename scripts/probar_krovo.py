"""Prueba de la palabra de activación "Krovo" con tu micrófono.

Escucha durante unos segundos y te avisa cada vez que reconoce "Krovo".
Prueba varias formas de "escribir los sonidos" a la vez (KROVO, KROBO, CROVO...),
para descubrir cuál reconoce mejor tu voz.

Uso (desde la carpeta del proyecto, con Krovo CERRADO para no pelear por el micrófono):
    python scripts/probar_krovo.py

Para salir antes de tiempo: Ctrl+C.
"""

from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import numpy as np  # noqa: E402
import sherpa_onnx  # noqa: E402
import sounddevice as sd  # noqa: E402

from src.audio_processing.keyword_converters import convert_wake_word  # noqa: E402
from src.utils.config_manager import ConfigManager  # noqa: E402

# ========== Ajustes de la prueba (puedes cambiarlos) ==========
SEGUNDOS = 30  # cuánto tiempo escucha
VARIANTES = [  # PRUEBA: "Troko" para comparar con "Krovo"
    "TROKO",
    "TROCO",
    "HEY TROKO",
    # Dejamos dos de Krovo para comparar en la misma prueba
    "CROBO",
    "CROVO",
]
# ==============================================================

MODELO = RAIZ / "models" / "en"


def preparar_palabras() -> Path:
    """Crea un archivo temporal con todas las variantes, una por línea."""
    lineas = []
    for variante in VARIANTES:
        linea, _lang, _modelo = convert_wake_word(variante)
        lineas.append(linea)
        print(f"   {variante:<8} → sonidos: {linea.split('@')[0].strip()}")
    archivo = Path(tempfile.gettempdir()) / "krovo_prueba_keywords.txt"
    archivo.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return archivo


def elegir_microfono(config: ConfigManager) -> tuple[int | None, str, int]:
    """Usa el mismo micrófono que tiene configurado Krovo (o el predeterminado)."""
    nombre_config = config.get_config("AUDIO_DEVICES.input_device_name", "") or ""
    for indice, disp in enumerate(sd.query_devices()):
        if disp["max_input_channels"] > 0 and nombre_config and disp["name"].startswith(nombre_config):
            return indice, disp["name"], int(disp["default_samplerate"])
    disp = sd.query_devices(kind="input")
    return None, disp["name"], int(disp["default_samplerate"])


def barra_volumen(muestras: np.ndarray) -> str:
    nivel = float(np.sqrt(np.mean(muestras**2))) if len(muestras) else 0.0
    llenos = min(30, int(nivel * 300))
    return "█" * llenos + "·" * (30 - llenos)


def main() -> int:
    config = ConfigManager()  # la configuración real de Krovo
    puntaje = float(config.get_config("WAKE_WORD_OPTIONS.KEYWORDS_SCORE", 1.8))
    umbral = float(config.get_config("WAKE_WORD_OPTIONS.KEYWORDS_THRESHOLD", 0.2))

    print("\n🎙️  Prueba de la palabra de activación de Krovo\n")
    print("Variantes que se van a probar:")
    archivo_palabras = preparar_palabras()

    dispositivo, nombre_mic, frecuencia = elegir_microfono(config)
    print(f"\nMicrófono: {nombre_mic} ({frecuencia} Hz)")
    print(f"Puntaje: {puntaje}  |  Umbral: {umbral}  (los de tu configuración)\n")

    detector = sherpa_onnx.KeywordSpotter(
        tokens=str(MODELO / "tokens.txt"),
        encoder=str(MODELO / "encoder.onnx"),
        decoder=str(MODELO / "decoder.onnx"),
        joiner=str(MODELO / "joiner.onnx"),
        keywords_file=str(archivo_palabras),
        num_threads=2,
        sample_rate=16000,
        provider="cpu",
        max_active_paths=4,
        keywords_score=puntaje,
        keywords_threshold=umbral,
        num_trailing_blanks=1,
    )
    flujo = detector.create_stream()

    conteo: dict[str, int] = {}
    print(f"👉 Di \"Krovo\" varias veces, con pausas. Escuchando {SEGUNDOS} segundos...\n")
    fin = time.time() + SEGUNDOS
    bloque = int(frecuencia * 0.1)  # pedazos de 0.1 segundos

    try:
        with sd.InputStream(
            device=dispositivo, channels=1, samplerate=frecuencia, dtype="float32"
        ) as microfono:
            while time.time() < fin:
                muestras, _ = microfono.read(bloque)
                muestras = muestras[:, 0]
                restante = int(fin - time.time())
                print(f"\r  Volumen [{barra_volumen(muestras)}]  quedan {restante:>2}s ", end="", flush=True)

                flujo.accept_waveform(sample_rate=frecuencia, waveform=muestras)
                while detector.is_ready(flujo):
                    detector.decode_stream(flujo)
                    resultado = detector.get_result(flujo)
                    if resultado:
                        conteo[resultado] = conteo.get(resultado, 0) + 1
                        print(f"\r  ✅ ¡Detectado! (como: {resultado})" + " " * 30)
                        detector.reset_stream(flujo)
    except KeyboardInterrupt:
        pass

    print("\n\n========== Resultado ==========")
    if not conteo:
        print("❌ No se detectó ninguna vez.")
        print("   - ¿La barra de volumen se movía al hablar? Si no, el micrófono no te oye.")
        print("   - Prueba hablar más cerca, más fuerte o más despacio: \"Kro-vo\".")
    else:
        for variante, veces in sorted(conteo.items(), key=lambda x: -x[1]):
            print(f"   {variante:<10} {veces} vez/veces")
    print("===============================\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
