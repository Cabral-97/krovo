# 系统常量定义


class SystemConstants:
    """
    系统常量.
    """

    # 应用信息
    APP_NAME = "py-xiaozhi"  # 程序标识名（ASCII，用于目录、配置、bundle_id）
    APP_DISPLAY_NAME = "krovo"  # 显示名称（用于窗口标题、Launchpad、安装器 UI）
    APP_VERSION = "2.2.2"
    BOARD_TYPE = "bread-compact-wifi"

    # Palabra de activación FIJA de Krovo (no se puede cambiar desde la configuración).
    # Se detecta con Vosk, un reconocedor de voz en español que funciona sin internet.
    WAKE_WORD = "Krovo"
    # Cuando dices "Krovo", Vosk lo escribe como "grow" o "crow" (probado con grabaciones
    # reales: casi nunca aparecen en una conversación normal en español).
    WAKE_WORD_TRIGGERS = ["crow", "grow"]
    WAKE_WORD_LANG = "es"
    WAKE_WORD_MODEL_PATH = "models/es"
