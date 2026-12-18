import asyncio
import json
import threading
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path

import numpy as np

from src.constants.constants import AudioConfig
from src.constants.system import SystemConstants
from src.logging import get_logger
from src.utils.config_manager import ConfigManager
from src.utils.resource_finder import get_resource_root

logger = get_logger()

_STOP_SENTINEL = object()


class WakeWordDetector:
    def __init__(self, config=None, audio_config: AudioConfig | None = None):
        self.config = config if config is not None else ConfigManager.from_dict()
        self.audio_config = (
            audio_config
            if audio_config is not None
            else AudioConfig.from_config(self.config)
        )
        self.audio_codec = None
        self._running = False
        self._paused = False
        self._detection_task = None
        self._audio_queue: deque | None = None
        self._queue_lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._data_event: asyncio.Event | None = None

        self._last_detection_time = 0
        self._detection_cooldown = 1.5

        self.on_detected_callback: Callable | None = None
        self.on_error: Callable | None = None

        self.enabled = False
        self._model_loaded = False
        self._model_dir: Path | None = None
        self._keyword_spotter = None  # modelo de Vosk
        self._stream = None  # reconocedor de Vosk (voz → texto)
        self._triggers_seen = 0  # cuántos "Krovo" ya se contaron en la frase actual

        # Protege el acceso al modelo desde varios hilos
        self._onnx_lock = threading.Lock()
        self._stopping = False  # 标记是否正在停止

        self._sample_rate = self.audio_config.INPUT_SAMPLE_RATE

    async def initialize(self, model_path: str | None = None) -> bool:
        try:
            # 1. 检查配置是否启用
            config = self.config
            if not config.get_config("WAKE_WORD_OPTIONS.USE_WAKE_WORD", False):
                logger.info("唤醒词功能已禁用")
                self.enabled = False
                return False

            # 2. 加载配置参数
            self._load_config(config)

            # 3. Modelo de la palabra fija "Krovo" (se ignora lo que diga la configuración)
            if model_path is None:
                model_path = SystemConstants.WAKE_WORD_MODEL_PATH

            self._model_dir = get_resource_root() / model_path

            if not self._model_dir.exists():
                logger.error(f"模型目录不存在: {self._model_dir}")
                self.enabled = False
                return False

            # 4. 停止旧检测循环并释放旧模型
            if self._running:
                await self.stop()
            self._release_model()

            # 5. 加载新模型
            if not self._load_model():
                self.enabled = False
                return False

            self.enabled = True
            self._model_loaded = True
            logger.info(f"唤醒词检测器初始化成功: {self._model_dir}")
            return True

        except Exception as e:
            logger.error(f"唤醒词检测器初始化失败: {e}", exc_info=True)
            self.enabled = False
            return False

    def _load_config(self, config: ConfigManager):
        # Con Vosk no hay ajustes de sensibilidad: la palabra se reconoce como texto.
        logger.debug("Detector de Krovo: motor Vosk (español)")

    def _load_model(self) -> bool:
        """Carga el modelo de voz en español de Vosk (funciona sin internet)."""
        try:
            from vosk import Model, SetLogLevel

            SetLogLevel(-1)  # sin mensajes internos de Vosk en la consola
            logger.info("Cargando modelo de voz en español (Vosk): %s", self._model_dir)
            with self._onnx_lock:
                self._keyword_spotter = Model(str(self._model_dir))
            logger.info("Modelo de voz en español cargado")
            return True

        except ImportError as e:
            logger.error("No está instalada la librería vosk: %s", e, exc_info=True)
            return False
        except Exception as e:
            logger.error("No se pudo cargar el modelo de voz: %s", e, exc_info=True)
            return False

    def _create_recognizer(self):
        """Crea un reconocedor nuevo de Vosk (convierte la voz en texto)."""
        from vosk import KaldiRecognizer

        return KaldiRecognizer(self._keyword_spotter, self._sample_rate)

    @staticmethod
    def _count_triggers(text: str) -> int:
        """Cuenta cuántas veces aparece "Krovo" (escrito por Vosk como crow/grow)."""
        triggers = SystemConstants.WAKE_WORD_TRIGGERS
        return sum(1 for word in text.split() if word in triggers)

    def _release_model(self):
        if not self._model_loaded:
            return
        with self._onnx_lock:
            try:
                spotter = self._keyword_spotter
                stream = self._stream
                self._keyword_spotter = None
                self._stream = None

                # Primero el reconocedor y después el modelo que usa
                if stream is not None:
                    del stream

                if spotter is not None:
                    del spotter

                self._model_loaded = False
                logger.debug("模型资源已释放")

            except Exception as e:
                logger.debug(f"释放模型资源时出错: {e}")

    def on_detected(self, callback: Callable):
        self.on_detected_callback = callback

    def _signal_data(self) -> None:
        loop = self._loop
        event = self._data_event
        if loop is None or event is None:
            return
        try:
            if not loop.is_closed():
                loop.call_soon_threadsafe(event.set)
        except RuntimeError:
            pass

    def _enqueue_drop_oldest(self, item) -> None:
        with self._queue_lock:
            queue = self._audio_queue
            if queue is None:
                return
            queue.append(item)
        self._signal_data()

    def _pop_audio(self):
        with self._queue_lock:
            queue = self._audio_queue
            if not queue:
                return None
            return queue.popleft()

    def _has_audio(self) -> bool:
        with self._queue_lock:
            return bool(self._audio_queue)

    def _drain_audio_queue(self) -> None:
        with self._queue_lock:
            queue = self._audio_queue
            if queue is not None:
                queue.clear()

    async def _invoke_callback(self, callback, *args, label: str) -> None:
        if callback is None:
            return
        try:
            if asyncio.iscoroutinefunction(callback):
                await callback(*args)
            else:
                callback(*args)
        except Exception as exc:
            logger.error("%s失败: %s", label, exc, exc_info=True)

    def on_audio_data(self, audio_data: np.ndarray):
        if not self.enabled or not self._running or self._paused:
            return
        if self._audio_queue is None:
            return
        try:
            self._enqueue_drop_oldest(audio_data.copy())
        except Exception as e:
            logger.debug(f"音频数据入队失败: {type(e).__name__}: {e}")

    async def start(self, audio_codec) -> bool:
        if self._running:
            return self.audio_codec is audio_codec
        if not self.enabled:
            logger.warning("唤醒词功能未启用")
            return False

        if not self._keyword_spotter:
            logger.error("模型未加载，请先调用 initialize()")
            return False

        try:
            self.audio_codec = audio_codec
            self._running = True
            self._paused = False

            # 跨线程安全缓冲（音频回调线程写，事件循环线程消费）
            self._loop = asyncio.get_running_loop()
            self._data_event = asyncio.Event()
            with self._queue_lock:
                self._audio_queue = deque(maxlen=100)

            # Reconocedor de voz nuevo para esta sesión de escucha
            self._stream = self._create_recognizer()
            self._triggers_seen = 0

            # Register as audio listener
            self.audio_codec.add_audio_listener(self)

            # Start detection task
            self._detection_task = asyncio.create_task(self._detection_loop())

            logger.info("唤醒词检测器已启动")
            return True

        except Exception as e:
            logger.error(f"启动检测器失败: {e}", exc_info=True)
            await self.stop()
            return False

    def _detach_audio(self):
        if self.audio_codec is not None:
            try:
                self.audio_codec.remove_audio_listener(self)
            except Exception as exc:
                logger.error("移除唤醒词音频监听失败: %s", exc, exc_info=True)
            else:
                self.audio_codec = None

    async def stop(self):
        self._stopping = True
        self._running = False
        self._detach_audio()
        task = self._detection_task
        try:
            self._enqueue_drop_oldest(_STOP_SENTINEL)
            self._signal_data()
            # The loop also cleans itself after fatal inference errors. Keep a
            # local task reference because its finally clears the public slot.
            if task is not None and task is not asyncio.current_task():
                try:
                    await asyncio.wait_for(task, timeout=1.0)
                except asyncio.TimeoutError:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
        finally:
            if self._detection_task is task:
                self._detection_task = None
            with self._queue_lock:
                self._audio_queue = None
            self._data_event = None
            self._loop = None
            self._paused = False
            self._stopping = False
        logger.info("唤醒词检测器已停止")

    async def reload(self, model_path: str | None = None) -> bool:
        was_running = self._running
        codec = self.audio_codec

        logger.info(f"热重载唤醒词模型: {model_path}")

        # Re-initialize with new model
        if not await self.initialize(model_path):
            return False

        # Restart if was running
        if was_running and codec:
            return await self.start(codec)

        return True

    async def shutdown(self):
        """Fully shutdown and release all resources."""
        await self.stop()
        self._release_model()
        self.enabled = False
        logger.info("唤醒词检测器已关闭")

    async def _detection_loop(self):
        error_count = 0
        max_errors = 5
        try:
            while self._running and not self._stopping:
                try:
                    if self._paused:
                        await asyncio.sleep(0.1)
                        continue
                    if await self._process_audio():
                        error_count = 0
                        # 让出事件循环避免连续帧占满主线程，但无新数据时不忙轮询
                        if self._has_audio():
                            await asyncio.sleep(0)
                            continue
                    event = self._data_event
                    if event is None or not self._running or self._stopping:
                        break
                    event.clear()
                    # clear 后再检查一次队列，消除丢失唤醒竞态
                    if self._has_audio():
                        continue
                    await event.wait()
                except asyncio.CancelledError:
                    break
                except Exception as exc:
                    error_count += 1
                    logger.error(
                        "检测循环错误 (%s/%s): %s",
                        error_count,
                        max_errors,
                        exc,
                        exc_info=True,
                    )
                    if error_count >= max_errors:
                        self.enabled = False
                        self._running = False
                    await self._invoke_callback(self.on_error, exc, label="错误回调")
                    if error_count >= max_errors:
                        logger.critical("达到最大错误次数，停止检测")
                        break
                    await asyncio.sleep(1)
        finally:
            self._running = False
            self._detach_audio()
            with self._queue_lock:
                self._audio_queue = None
            self._data_event = None
            self._loop = None
            self._paused = False
            if self._detection_task is asyncio.current_task():
                self._detection_task = None

    async def _process_audio(self) -> bool:
        if self._stopping:
            return False
        audio_data = self._pop_audio()
        if audio_data is None or audio_data is _STOP_SENTINEL or len(audio_data) == 0:
            return False

        detected_result = None
        with self._onnx_lock:
            if self._stopping or self._stream is None or self._keyword_spotter is None:
                return False
            # Vosk recibe audio de 16 bits; Krovo lo tiene en decimales (-1.0 a 1.0)
            pcm = (np.clip(audio_data, -1.0, 1.0) * 32767).astype(np.int16).tobytes()

            # Vosk va escribiendo lo que oye. Cada vez que aparece un "Krovo"
            # nuevo (crow/grow) en el texto, Krovo se despierta.
            if self._stream.AcceptWaveform(pcm):
                # Terminó una frase: se revisa el texto final y se empieza de cero
                texto = json.loads(self._stream.Result()).get("text", "")
                if self._count_triggers(texto) > self._triggers_seen:
                    detected_result = SystemConstants.WAKE_WORD.upper()
                self._triggers_seen = 0
            else:
                # Frase en curso: texto parcial
                texto = json.loads(self._stream.PartialResult()).get("partial", "")
                encontrados = self._count_triggers(texto)
                if encontrados > self._triggers_seen:
                    detected_result = SystemConstants.WAKE_WORD.upper()
                    self._triggers_seen = encontrados
        if detected_result is not None:
            await self._handle_detection(detected_result)
        return True

    async def _handle_detection(self, result):
        # Anti-repeat check
        current_time = time.time()
        if current_time - self._last_detection_time < self._detection_cooldown:
            return

        self._last_detection_time = current_time
        logger.info("Palabra de activación detectada: %s", result)

        # 短暂暂停检测，让打断流程完成，避免旧音频触发重复检测
        self._paused = True
        try:
            await self._invoke_callback(
                self.on_detected_callback, result, result, label="唤醒词回调执行"
            )
        finally:
            if not self._stopping:
                # 延迟后恢复检测（等待 abort + clear_audio_queue 完成）
                await asyncio.sleep(0.3)
                self._drain_audio_queue()
            self._paused = False
