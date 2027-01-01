import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_scratchNote: scratchField.text
    property alias cfg_textScale: textScaleBox.value
    property alias cfg_cardWidth: widthBox.value
    property alias cfg_cardHeight: heightBox.value

    Kirigami.FormLayout {
        QQC2.SpinBox {
            id: textScaleBox
            Kirigami.FormData.label: "Text size (%):"
            from: 80; to: 200; stepSize: 5
        }
        QQC2.SpinBox {
            id: widthBox
            Kirigami.FormData.label: "Card width:"
            from: 260; to: 636; stepSize: 10
        }
        QQC2.SpinBox {
            id: heightBox
            Kirigami.FormData.label: "Card height:"
            from: 360; to: 640; stepSize: 10
        }
        QQC2.TextField {
            id: scratchField
            Kirigami.FormData.label: "Scratch note:"
            placeholderText: "Scratch note text"
        }
    }
}
