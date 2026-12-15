"""Vista previa en vivo de la ventana principal de Krovo.

Abre solo la ventana de Krovo, con datos de ejemplo y sin conectarse al servidor.
Cada vez que guardas un archivo .qml (por ejemplo theme/Theme.qml o
windows/MainWindow.qml), la ventana se recarga sola con tus cambios.

Uso (desde la carpeta del proyecto):
    python scripts/vista_previa.py

Para cerrarla: el botón X de la ventana, o Ctrl+C en la terminal.
"""

from __future__ import annotations

import os
import signal
import sys
from pathlib import Path

# Permite importar "src..." aunque el script esté dentro de la carpeta scripts/
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

# Mismo estilo de controles que usa Krovo de verdad (ver src/cli.py)
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, QUrl, Slot  # noqa: E402
from PySide6.QtGui import QGuiApplication, QIcon  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402

from src.i18n import get_i18n, t  # noqa: E402
from src.ui.gui.i18n_bridge import I18nBridge  # noqa: E402
from src.ui.gui.models.main_model import MainModel  # noqa: E402

CARPETA_QML = RAIZ / "src" / "ui" / "gui" / "qml"
VENTANA_QML = CARPETA_QML / "windows" / "MainWindow.qml"
CARITA = RAIZ / "assets" / "emojis" / "happy.gif"


class BotonesDePrueba(QObject):
    """Reemplaza al "eventBridge" real: los botones solo cambian los datos de ejemplo."""

    def __init__(self, modelo: MainModel, app: QGuiApplication) -> None:
        super().__init__()
        self._modelo = modelo
        self._app = app

    @Slot()
    def onQuitRequest(self) -> None:
        self._app.quit()

    @Slot()
    def onAutoToggle(self) -> None:
        self._modelo.set_auto_mode(not self._modelo.autoMode)

    @Slot(str)
    def onSendText(self, texto: str) -> None:
        self._modelo.set_chat_text(texto)

    @Slot()
    def onOpenSettings(self) -> None:
        print("[vista previa] La configuración no está disponible aquí.")

    @Slot()
    def onManualToggle(self) -> None:
        print("[vista previa] Botón: hablar (manual)")

    @Slot()
    def onAutoStart(self) -> None:
        print("[vista previa] Botón: iniciar conversación")

    @Slot()
    def onAbort(self) -> None:
        print("[vista previa] Botón: interrumpir")

    @Slot()
    def onButtonPress(self) -> None:
        print("[vista previa] Botón presionado")

    @Slot()
    def onButtonRelease(self) -> None:
        print("[vista previa] Botón soltado")


class VistaPrevia:
    """Carga la ventana y la vuelve a cargar cada vez que cambia un .qml."""

    def __init__(self, app: QGuiApplication) -> None:
        self._app = app
        self._motor: QQmlApplicationEngine | None = None
        self._ultima_posicion = None

        # Datos de ejemplo que se muestran en la ventana
        get_i18n().set_language("auto")
        self._i18n = I18nBridge()
        self._modelo = MainModel()
        self._modelo.set_status(t("main.status.listening"), True)
        self._modelo.set_chat_text("¡Hola! Soy Krovo, tu asistente de voz. 👋")
        self._modelo.set_emotion_url(QUrl.fromLocalFile(str(CARITA)).toString())
        self._botones = BotonesDePrueba(self._modelo, app)

        # Vigila los archivos .qml para recargar al guardar
        self._vigilante = QFileSystemWatcher()
        self._vigilante.fileChanged.connect(self._archivo_cambiado)
        self._vigilar_archivos()

        # Espera un momento antes de recargar (los editores guardan en varios pasos)
        self._espera = QTimer()
        self._espera.setSingleShot(True)
        self._espera.setInterval(300)
        self._espera.timeout.connect(self.cargar)

    def _vigilar_archivos(self) -> None:
        archivos = [str(p) for p in CARPETA_QML.rglob("*.qml")]
        ya_vigilados = set(self._vigilante.files())
        nuevos = [a for a in archivos if a not in ya_vigilados]
        if nuevos:
            self._vigilante.addPaths(nuevos)

    def _archivo_cambiado(self, ruta: str) -> None:
        print(f"[vista previa] Cambió: {Path(ruta).relative_to(CARPETA_QML)}")
        self._espera.start()

    def cargar(self) -> None:
        # Recordar dónde estaba la ventana para abrir la nueva en el mismo lugar
        if self._motor and self._motor.rootObjects():
            vieja = self._motor.rootObjects()[0]
            self._ultima_posicion = (vieja.x(), vieja.y(), vieja.width(), vieja.height())

        # Cerrar la ventana anterior. Se usa un motor nuevo en cada recarga
        # para que también se apliquen los cambios de Theme.qml.
        if self._motor:
            # La ventana vieja ya no importa: no mostrar sus avisos mientras se cierra
            self._motor.warnings.disconnect(self._mostrar_errores)
            for ventana in self._motor.rootObjects():
                ventana.close()
            self._motor.deleteLater()

        motor = QQmlApplicationEngine()
        motor.warnings.connect(self._mostrar_errores)
        motor.addImportPath(str(CARPETA_QML))
        contexto = motor.rootContext()
        contexto.setContextProperty("i18n", self._i18n)
        contexto.setContextProperty("mainModel", self._modelo)
        contexto.setContextProperty("eventBridge", self._botones)
        motor.load(QUrl.fromLocalFile(str(VENTANA_QML)))
        self._motor = motor

        # Algunos editores reemplazan el archivo al guardar: volver a vigilarlo
        self._vigilar_archivos()

        if not motor.rootObjects():
            print("[vista previa] ❌ No se pudo cargar. Corrige el error y guarda de nuevo.")
            return

        ventana = motor.rootObjects()[0]
        if self._ultima_posicion:
            x, y, ancho, alto = self._ultima_posicion
            ventana.setX(x)
            ventana.setY(y)
            ventana.setWidth(ancho)
            ventana.setHeight(alto)
        ventana.show()
        print("[vista previa] ✅ Ventana cargada")

    def cerrar(self) -> None:
        """Al salir, no mostrar los avisos de la ventana mientras Qt la borra."""
        if self._motor:
            self._motor.warnings.disconnect(self._mostrar_errores)

    @staticmethod
    def _mostrar_errores(errores) -> None:
        for error in errores:
            archivo = Path(error.url().toLocalFile()).name or "?"
            print(f"[vista previa] ⚠️  {archivo}, línea {error.line()}: {error.description()}")


def main() -> int:
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Krovo - Vista previa")
    app.setWindowIcon(QIcon(str(RAIZ / "assets" / "icon.ico")))

    # Permite cerrar con Ctrl+C desde la terminal
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    latido = QTimer()
    latido.start(200)
    latido.timeout.connect(lambda: None)

    vista = VistaPrevia(app)
    app.aboutToQuit.connect(vista.cerrar)
    vista.cargar()
    print("[vista previa] Edita y guarda cualquier archivo .qml para ver los cambios.")
    print("[vista previa] Para salir: cierra la ventana o presiona Ctrl+C.")
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
