// Ventana principal
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

AppWindow {
    id: root

    width: 600
    height: 520
    minimumWidth: 360
    minimumHeight: 420
    title: ""
    // Visibilidad controlada por QmlAppHost.show_root; evita que robe el foco al cargar QML
    visible: false

    // Se usa un ColumnLayout directo (columna), sin un Rectangle extra encima
    // AppWindow ya da el contenedor con esquinas redondeadas
    ColumnLayout {
        anchors.fill: parent
        spacing: 0

            // Barra de título propia: se adapta a Windows / Mac / Linux
            TitleBar {
                Layout.fillWidth: true
                showMaximize: true
                onMinimizeClicked: root.showMinimized()
                onMaximizeClicked: {
                    if (root.visibility === Window.FullScreen || root.visibility === Window.Maximized) {
                        root.showNormal()
                    } else {
                        root.showMaximized()
                    }
                }
                onCloseClicked: {
                    if (eventBridge) eventBridge.onQuitRequest()
                }
            }

            // Zona de la tarjeta de estado (parte de arriba)
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: "transparent"

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: Theme.spacingMd
                    spacing: Theme.spacingMd

                    // Etiqueta de estado ("Escuchando...", "Hablando...")
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 40
                        color: Theme.primaryLight
                        radius: Theme.radiusMd

                        Text {
                            anchors.centerIn: parent
                            text: (mainModel && mainModel.statusText) ? mainModel.statusText : i18n.s["main.status.idle"]
                            font.pixelSize: Theme.fontSizeMd
                            font.weight: Font.Bold
                            color: Theme.primaryText
                        }
                    }

                    // Zona de la carita (animación de emociones)
                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 80

                        property string currentEmotionUrl: (mainModel && mainModel.emotionUrl) ? mainModel.emotionUrl : ""

                        AnimatedImage {
                            anchors.centerIn: parent
                            width: Math.max(Math.min(parent.width, parent.height) * 0.7, 60)
                            height: width
                            source: parent.currentEmotionUrl
                            fillMode: Image.PreserveAspectFit
                            playing: true
                            visible: parent.currentEmotionUrl.length > 0 && parent.currentEmotionUrl.indexOf("file://") === 0
                        }

                        Text {
                            anchors.centerIn: parent
                            text: parent.currentEmotionUrl.indexOf("file://") !== 0 ? (parent.currentEmotionUrl || "😊") : ""
                            font.pixelSize: 80
                            visible: parent.currentEmotionUrl.indexOf("file://") !== 0
                        }
                    }

                    // Texto de la conversación + línea de música
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 72
                        color: "transparent"

                        Column {
                            anchors.fill: parent
                            anchors.margins: Theme.spacingSm
                            spacing: Theme.spacingXs

                            Text {
                                width: parent.width
                                height: parent.height - (mediaLineText.visible ? 22 : 0)
                                text: (mainModel && mainModel.ttsText) ? mainModel.ttsText : i18n.s["main.status.idle"]
                                font.pixelSize: Theme.fontSizeSm
                                color: Theme.textSecondary
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                wrapMode: Text.WordWrap
                                elide: Text.ElideRight
                            }

                            Text {
                                id: mediaLineText
                                width: parent.width
                                visible: mainModel && mainModel.mediaLine && mainModel.mediaLine.length > 0
                                text: mainModel ? mainModel.mediaLine : ""
                                font.pixelSize: Theme.fontSizeXs
                                color: Theme.textPlaceholder
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                            }
                        }
                    }
                }
            }

            // Zona de botones (parte de abajo)
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 72
                color: Theme.backgroundSecondary

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: Theme.spacingMd
                    anchors.rightMargin: Theme.spacingMd
                    anchors.bottomMargin: 10
                    spacing: Theme.spacingSm

                    // Botón de modo manual (clic para empezar/parar de grabar)
                    Button {
                        id: manualBtn
                        Layout.preferredWidth: 100
                        Layout.fillWidth: true
                        Layout.maximumWidth: 140
                        Layout.preferredHeight: 38
                        text: (mainModel && mainModel.buttonText) ? mainModel.buttonText : i18n.s["main.button.hold_to_talk"]
                        visible: !(mainModel && mainModel.autoMode)

                        background: Rectangle {
                            color: manualBtn.pressed ? Theme.primaryPressed : (manualBtn.hovered ? Theme.primaryHover : Theme.primary)
                            radius: Theme.radiusMd
                        }

                        contentItem: Text {
                            text: manualBtn.text
                            font.pixelSize: Theme.fontSizeSm
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }

                        onClicked: if (eventBridge) eventBridge.onManualToggle()
                    }

                    // Botón de modo automático
                    Button {
                        id: autoBtn
                        Layout.preferredWidth: 100
                        Layout.fillWidth: true
                        Layout.maximumWidth: 140
                        Layout.preferredHeight: 38
                        text: (mainModel && mainModel.buttonText) ? mainModel.buttonText : i18n.s["main.button.start_chat"]
                        visible: mainModel && mainModel.autoMode

                        background: Rectangle {
                            color: autoBtn.pressed ? Theme.primaryPressed : (autoBtn.hovered ? Theme.primaryHover : Theme.primary)
                            radius: Theme.radiusMd
                        }

                        contentItem: Text {
                            text: autoBtn.text
                            font.pixelSize: Theme.fontSizeSm
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }

                        onClicked: if (eventBridge) eventBridge.onAutoStart()
                    }

                    // Botón para interrumpir la conversación
                    Button {
                        id: abortBtn
                        Layout.preferredWidth: 80
                        Layout.fillWidth: true
                        Layout.maximumWidth: 120
                        Layout.preferredHeight: 38
                        text: i18n.s["main.button.abort_chat"]

                        background: Rectangle {
                            color: abortBtn.pressed ? Theme.divider : (abortBtn.hovered ? Theme.backgroundHover : Theme.backgroundSecondary)
                            radius: Theme.radiusMd
                            border.width: 1
                            border.color: Theme.border
                        }

                        contentItem: Text {
                            text: abortBtn.text
                            font.pixelSize: Theme.fontSizeSm
                            color: Theme.textPrimary
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }

                        onClicked: if (eventBridge) eventBridge.onAbort()
                    }

                    // Caja para escribir + botón Enviar
                    RowLayout {
                        Layout.fillWidth: true
                        Layout.minimumWidth: 120
                        Layout.preferredHeight: 38
                        spacing: Theme.spacingSm

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 38
                            color: Theme.background
                            radius: Theme.radiusMd
                            border.color: textInput.activeFocus ? Theme.primary : Theme.border
                            border.width: 1

                            TextInput {
                                id: textInput
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                verticalAlignment: TextInput.AlignVCenter
                                font.pixelSize: Theme.fontSizeSm
                                color: Theme.textPrimary
                                selectByMouse: true
                                clip: true

                                Text {
                                    anchors.fill: parent
                                    text: i18n.s["main.input.placeholder"]
                                    font: textInput.font
                                    color: Theme.textPlaceholder
                                    verticalAlignment: Text.AlignVCenter
                                    elide: Text.ElideRight
                                    visible: !textInput.text && !textInput.activeFocus
                                }

                                Keys.onReturnPressed: sendText()
                            }
                        }

                        Button {
                            id: sendBtn
                            Layout.preferredWidth: 64
                            Layout.maximumWidth: 88
                            Layout.preferredHeight: 38
                            text: i18n.s["common.send"]

                            background: Rectangle {
                                color: sendBtn.pressed ? Theme.primaryPressed : (sendBtn.hovered ? Theme.primaryHover : Theme.primary)
                                radius: Theme.radiusMd
                            }

                            contentItem: Text {
                                text: sendBtn.text
                                font.pixelSize: Theme.fontSizeSm
                                color: "white"
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                elide: Text.ElideRight
                            }

                            onClicked: sendText()
                        }
                    }

                    // Botón para cambiar de modo (manual / automático)
                    Button {
                        id: modeBtn
                        Layout.preferredWidth: 80
                        Layout.fillWidth: true
                        Layout.maximumWidth: 120
                        Layout.preferredHeight: 38
                        text: (mainModel && mainModel.modeText) ? mainModel.modeText : i18n.s["main.mode.manual"]

                        background: Rectangle {
                            color: modeBtn.pressed ? Theme.divider : (modeBtn.hovered ? Theme.backgroundHover : Theme.backgroundSecondary)
                            radius: Theme.radiusMd
                            border.width: 1
                            border.color: Theme.border
                        }

                        contentItem: Text {
                            text: modeBtn.text
                            font.pixelSize: Theme.fontSizeSm
                            color: Theme.textPrimary
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }

                        onClicked: if (eventBridge) eventBridge.onAutoToggle()
                    }

                    // Botón de configuración
                    Button {
                        id: settingsBtn
                        Layout.preferredWidth: 80
                        Layout.fillWidth: true
                        Layout.maximumWidth: 120
                        Layout.preferredHeight: 38
                        text: i18n.s["main.button.settings"]

                        background: Rectangle {
                            color: settingsBtn.pressed ? Theme.divider : (settingsBtn.hovered ? Theme.backgroundHover : Theme.backgroundSecondary)
                            radius: Theme.radiusMd
                            border.width: 1
                            border.color: Theme.border
                        }

                        contentItem: Text {
                            text: settingsBtn.text
                            font.pixelSize: Theme.fontSizeSm
                            color: Theme.textPrimary
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }

                        onClicked: if (eventBridge) eventBridge.onOpenSettings()
                    }
            }
        }
    }

    function sendText() {
        let text = textInput.text.trim()
        if (text.length > 0 && eventBridge) {
            eventBridge.onSendText(text)
            textInput.text = ""
        }
    }
}
