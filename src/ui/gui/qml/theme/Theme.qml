// 主题系统 - 定义颜色、字体、间距等
pragma Singleton
import QtQuick

QtObject {
    id: theme

    // ========== 响应式断点 ==========
    readonly property int breakpointSm: 480
    readonly property int breakpointMd: 768
    readonly property int breakpointLg: 1024

    // 当前窗口宽度（由 AppWindow 设置）
    property int windowWidth: 800

    // 缩放因子
    readonly property real scaleFactor: {
        if (windowWidth < breakpointSm) return 0.8
        if (windowWidth < breakpointMd) return 0.9
        return 1.0
    }

    // ========== COLORES DE KROVO (tema oscuro morado) ==========
    // Color principal de la marca (botones, acentos)
    readonly property color primary: "#8B5CF6"           // morado
    readonly property color primaryHover: "#A78BFA"      // morado claro (mouse encima)
    readonly property color primaryPressed: "#7C3AED"    // morado fuerte (presionado)
    readonly property color primaryLight: "#2A1F4A"      // fondo suave de lo seleccionado
    readonly property color primaryText: "#A78BFA"       // textos destacados

    // Colores de estado
    readonly property color success: "#22C55E"          // verde "OK"
    readonly property color successLight: "#0F2A1A"     // fondo del mensaje OK
    readonly property color successBorder: "#166534"    // borde del mensaje OK

    readonly property color warning: "#F59E0B"          // naranja "aviso"
    readonly property color warningLight: "#2A1F0A"     // fondo del aviso
    readonly property color warningBorder: "#92400E"    // borde del aviso

    readonly property color error: "#EF4444"            // rojo "error"
    readonly property color errorHover: "#F87171"       // rojo con mouse encima
    readonly property color errorLight: "#2A1215"       // fondo del error
    readonly property color errorBorder: "#7F1D1D"      // borde del error

    // Fondos
    readonly property color background: "#0F0F14"          // fondo de la ventana (casi negro)
    readonly property color backgroundSecondary: "#1A1A24" // tarjetas y cajas
    readonly property color backgroundHover: "#252533"     // elemento con mouse encima

    // Textos
    readonly property color textPrimary: "#F4F4F5"      // texto principal (casi blanco)
    readonly property color textSecondary: "#A1A1AA"    // texto secundario (gris)
    readonly property color textPlaceholder: "#71717A"  // texto de ejemplo en cajas vacías

    // Bordes y líneas separadoras
    readonly property color border: "#2E2E3A"
    readonly property color divider: "#1F1F29"

    // ========== 字体大小 ==========
    readonly property int fontSizeXs: Math.round(10 * scaleFactor)
    readonly property int fontSizeSm: Math.round(12 * scaleFactor)
    readonly property int fontSizeMd: Math.round(14 * scaleFactor)
    readonly property int fontSizeLg: Math.round(16 * scaleFactor)
    readonly property int fontSizeXl: Math.round(20 * scaleFactor)
    readonly property int fontSizeXxl: Math.round(24 * scaleFactor)

    // ========== 间距 ==========
    readonly property int spacingXs: Math.round(4 * scaleFactor)
    readonly property int spacingSm: Math.round(8 * scaleFactor)
    readonly property int spacingMd: Math.round(12 * scaleFactor)
    readonly property int spacingLg: Math.round(16 * scaleFactor)
    readonly property int spacingXl: Math.round(20 * scaleFactor)
    readonly property int spacingXxl: Math.round(24 * scaleFactor)

    // ========== 圆角 ==========
    readonly property int radiusSm: 4
    readonly property int radiusMd: 8
    readonly property int radiusLg: 12
    readonly property int radiusXl: 16

    // ========== 阴影 ==========
    // Sombras: los 2 primeros dígitos son la transparencia (00 invisible, FF sólido)
    readonly property color shadowColor: "#40000000"      // sombra principal
    readonly property color shadowLight: "#20000000"      // sombra suave (capa exterior)
    readonly property color shadowMedium: "#18000000"     // sombra media
    readonly property color shadowSubtle: "#10000000"     // sombra muy sutil
    readonly property int shadowRadius: 12

    // ========== 动画 ==========
    readonly property int animationFast: 150
    readonly property int animationNormal: 200
    readonly property int animationSlow: 300

    // ========== 窗口 ==========
    readonly property int windowRadius: 8
    readonly property int titleBarHeight: Math.round(40 * scaleFactor)
    readonly property int resizeMargin: 8

    // ========== 字体家族 ==========
    readonly property string fontFamily: Qt.platform.os === "osx" ? "PingFang SC" : (Qt.platform.os === "windows" ? "Microsoft YaHei UI" : "sans-serif")
    readonly property string fontFamilyMono: Qt.platform.os === "osx" ? "Menlo" : "monospace"

    // ========== 平台检测 ==========
    readonly property string currentPlatform: Qt.platform.os  // "osx", "windows", "linux"
    readonly property bool isMacOS: Qt.platform.os === "osx"
    readonly property bool isWindows: Qt.platform.os === "windows"
    readonly property bool isLinux: Qt.platform.os === "linux"
    readonly property bool titleButtonsOnLeft: isMacOS  // macOS 按钮在左边
}
