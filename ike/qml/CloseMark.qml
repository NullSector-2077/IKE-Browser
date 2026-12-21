// A tab's close button in Cyber QML: a cross in a plate with cut corners, I.K.E.'s red under the
// mouse (as ike/closebutton.py draws the classic one), darker when pressed.
import QtQuick
import QtQuick.Shapes

Item {
    id: mark
    required property QtObject look
    property bool shown: true
    property string name: ""
    signal pressed()
    width: 20; height: 20
    opacity: shown ? 1 : 0
    Accessible.role: Accessible.Button
    Accessible.name: name

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: 0; strokeColor: "transparent"
            fillColor: hit.pressed ? Qt.darker(mark.look.danger, 1.25) : (hit.containsMouse ? mark.look.danger : "transparent")
            PathPolyline { path: [Qt.point(4, 0), Qt.point(16, 0), Qt.point(20, 4), Qt.point(20, 16), Qt.point(16, 20),
                                  Qt.point(4, 20), Qt.point(0, 16), Qt.point(0, 4), Qt.point(4, 0)] }
        }
        ShapePath {
            strokeWidth: 1.5
            capStyle: ShapePath.FlatCap
            strokeColor: hit.containsMouse ? "#ffffff" : mark.look.dim
            fillColor: "transparent"
            startX: 6.5; startY: 6.5
            PathLine { x: 13.5; y: 13.5 }
            PathMove { x: 13.5; y: 6.5 }
            PathLine { x: 6.5; y: 13.5 }
        }
    }
    MouseArea {
        id: hit
        anchors.fill: parent
        enabled: mark.shown
        hoverEnabled: true
        onClicked: mark.pressed()
    }
}
