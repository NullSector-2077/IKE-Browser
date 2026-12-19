// Cyber QML's tab strip (ike/qmltabs.py): the window's tabs across its top or down its side.
// It shows `rows` (the window's own tab list) and asks `strip` (the bridge) for every action; it keeps
// nothing of its own but the mouse's state. Nothing runs at rest: no timer, no animation, no repaint
// unless the model, the look or the mouse changes something.
import QtQuick
import QtQuick.Shapes

FocusScope {
    id: root
    required property var rows
    required property QtObject look
    required property QtObject strip
    property bool vertical: false
    readonly property bool iconsOnly: vertical && look.iconsOnly
    readonly property bool chip: look.shape === "chip"
    readonly property int motionMs: look.motion ? 120 : 0
    // the drag of a tab: its row, how far it has come along the strip, and where it would land
    property int dragRow: -1
    property real dragShift: 0
    property real dragSize: 0
    readonly property int dropRow: dragRow < 0 ? -1 : landing()

    activeFocusOnTab: true
    Accessible.role: Accessible.PageTabList
    Accessible.name: root.strip.words["Tabs"]
    Keys.onLeftPressed: strip.cycle(-1)
    Keys.onRightPressed: strip.cycle(1)
    Keys.onUpPressed: strip.cycle(-1)
    Keys.onDownPressed: strip.cycle(1)

    // across: every tab the same width, between a floor (icon and a few letters) and a ceiling
    readonly property real tabSpan: {
        const most = chip ? 188 : 232, least = chip ? 52 : 76
        const room = list.width - (vertical ? 0 : 2)
        return Math.max(least, Math.min(most, room / Math.max(1, list.count)))
    }
    readonly property real rowHeight: iconsOnly ? 38 : (chip ? 30 : 34)

    function landing() {
        // the row whose middle the dragged tab's middle has passed
        const step = vertical ? rowHeight : tabSpan
        return Math.max(0, Math.min(list.count - 1, dragRow + Math.round(dragShift / step)))
    }

    ListView {
        id: list
        anchors.fill: parent
        anchors.leftMargin: vertical ? 0 : 2
        anchors.topMargin: vertical ? 2 : 0
        anchors.rightMargin: vertical ? 0 : plus.width + 6
        orientation: vertical ? ListView.Vertical : ListView.Horizontal
        model: root.rows
        spacing: chip ? 4 : 0
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: vertical
        reuseItems: true
        cacheBuffer: 0
        currentIndex: -1
        header: vertical ? sideHead : null
        delegate: tabDelegate
        // the strip's own wheel across: one tab to the next, as the classic bar does
        WheelHandler {
            enabled: !root.vertical
            onWheel: (e) => { const d = e.angleDelta.y || e.angleDelta.x; if (d) root.strip.cycle(d > 0 ? -1 : 1) }
        }
    }

    // New tab, at the end of the tabs across (it follows them until the strip is full)
    Item {
        id: plus
        visible: !root.vertical
        width: 30; height: 28
        x: Math.min(list.x + list.contentWidth - list.contentX + 4, root.width - width - 2)
        anchors.verticalCenter: parent.verticalCenter
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: plusArea.containsMouse ? 1 : 0
                strokeColor: Qt.alpha(root.look.accent, 0.6)
                fillColor: plusArea.pressed ? Qt.alpha(root.look.accent, 0.22)
                           : Qt.alpha(root.look.text, plusArea.containsMouse ? 0.08 : 0)
                PathPolyline { path: [Qt.point(6, 0.5), Qt.point(23.5, 0.5), Qt.point(29.5, 6.5), Qt.point(29.5, 21.5),
                                      Qt.point(23.5, 27.5), Qt.point(6.5, 27.5), Qt.point(0.5, 21.5), Qt.point(0.5, 6.5),
                                      Qt.point(6, 0.5)] }
            }
        }
        Image {
            anchors.centerIn: parent
            width: 16; height: 16
            sourceSize: Qt.size(16, 16)
            source: "image://ike-icon/" + root.look.serial + "/tab-new"
        }
        MouseArea {
            id: plusArea
            anchors.fill: parent
            hoverEnabled: true
            onClicked: root.strip.newTab()
        }
        Accessible.role: Accessible.Button
        Accessible.name: root.strip.words["New tab"]
    }

    // empty room across: a double click opens a new tab; tabs of other windows land here
    TapHandler {
        acceptedButtons: Qt.LeftButton
        onDoubleTapped: (pt) => { if (list.indexAt(pt.position.x + list.contentX - list.x, 4) < 0) root.strip.newTab() }
    }
    DropArea {
        anchors.fill: parent
        keys: ["application/x-ike-tab"]
        onDropped: (drop) => { root.strip.take(drop.getDataAsString("application/x-ike-tab")); drop.accept() }
    }
    HoverHandler { onHoveredChanged: if (hovered) root.strip.entered(); else root.strip.leave() }

    Component {
        id: sideHead
        Item {
            width: list.width
            height: root.iconsOnly ? 36 : 34
            Rectangle {
                anchors.fill: parent
                anchors.margins: 3
                color: headArea.containsMouse ? Qt.alpha(root.look.text, 0.08) : "transparent"
                radius: 0
            }
            Row {
                anchors.verticalCenter: parent.verticalCenter
                x: root.iconsOnly ? (parent.width - 16) / 2 : 12
                spacing: 8
                Image {
                    width: 16; height: 16
                    sourceSize: Qt.size(16, 16)
                    source: "image://ike-icon/" + root.look.serial + "/tab-new"
                }
                Text {
                    visible: !root.iconsOnly
                    text: root.strip.words["New tab"]
                    color: root.look.text
                    font.pixelSize: 13
                    renderType: Text.NativeRendering
                }
            }
            MouseArea { id: headArea; anchors.fill: parent; hoverEnabled: true; onClicked: root.strip.newTab() }
        }
    }

    Component {
        id: tabDelegate
        Item {
            id: tab
            required property int index
            required property string title
            required property string tip
            required property string audio
            required property string picture
            required property bool sleeping
            required property bool current
            required property bool folded
            readonly property bool dragged: root.dragRow === index
            property real hover: area.containsMouse && root.dragRow < 0 ? 1 : 0

            // a folded group's tab narrows to nothing (look.foldMs: the classic bars' fold, or at once)
            visible: width > 0.5 && height > 0.5
            clip: root.vertical ? height < root.rowHeight - 0.5 : width < root.tabSpan - 0.5
            opacity: folded ? 0 : 1
            width: root.vertical ? list.width : (folded ? 0 : root.tabSpan)
            height: root.vertical ? (folded ? 0 : root.rowHeight) : list.height
            Behavior on width { enabled: root.look.foldMs > 0 && !root.vertical; NumberAnimation { duration: root.look.foldMs; easing.type: Easing.OutCubic } }
            Behavior on height { enabled: root.look.foldMs > 0 && root.vertical; NumberAnimation { duration: root.look.foldMs; easing.type: Easing.OutCubic } }
            Behavior on opacity { enabled: root.look.foldMs > 0; NumberAnimation { duration: root.look.foldMs } }
            z: dragged ? 2 : (current ? 1 : 0)
            // the others step aside while one is dragged over them
            readonly property real aside: {
                if (root.dragRow < 0 || dragged)
                    return 0
                const from = root.dragRow, to = root.dropRow
                if (from < to && index > from && index <= to) return -root.dragSize
                if (from > to && index < from && index >= to) return root.dragSize
                return 0
            }
            transform: Translate {
                x: root.vertical ? 0 : (tab.dragged ? root.dragShift : tab.aside)
                y: root.vertical ? (tab.dragged ? root.dragShift : tab.aside) : 0
                Behavior on x { enabled: !tab.dragged && root.motionMs > 0; NumberAnimation { duration: root.motionMs; easing.type: Easing.OutCubic } }
                Behavior on y { enabled: !tab.dragged && root.motionMs > 0; NumberAnimation { duration: root.motionMs; easing.type: Easing.OutCubic } }
            }
            Behavior on hover { enabled: root.motionMs > 0; NumberAnimation { duration: root.motionMs } }

            Accessible.role: Accessible.PageTab
            Accessible.name: title
            Accessible.description: tip
            Accessible.selected: current

            TabShape {
                anchors.fill: parent
                anchors.topMargin: root.vertical || root.chip ? (root.chip ? 3 : 1) : 4
                anchors.bottomMargin: root.vertical ? 1 : (root.chip ? 3 : 0)
                anchors.leftMargin: root.vertical ? (root.chip ? 4 : 0) : 0
                anchors.rightMargin: root.vertical ? (root.chip ? 4 : 2) : 0
                look: root.look
                vertical: root.vertical
                current: tab.current
                hover: tab.hover
            }
            // a slanted divider between two quiet tabs (facet), I.K.E.'s 45 degrees
            Shape {
                visible: !root.vertical && root.look.shape === "facet" && !tab.current && tab.hover === 0
                         && index < list.count - 1
                x: tab.width - 3; y: 11; width: 6; height: tab.height - 18
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeWidth: 1; strokeColor: root.look.line; fillColor: "transparent"
                    startX: 5; startY: 0
                    PathLine { x: 1; y: tab.height - 18 }
                }
            }

            Item {
                id: inside
                anchors.fill: parent
                anchors.topMargin: root.vertical || root.chip ? 0 : 3
                anchors.leftMargin: root.iconsOnly ? 0 : (root.vertical ? 12 : (root.chip ? 10 : 14))
                anchors.rightMargin: root.iconsOnly ? 0 : (root.chip ? 8 : 8)
                opacity: tab.sleeping ? 0.55 : 1

                Image {
                    id: favicon
                    width: 16; height: 16
                    sourceSize: Qt.size(16, 16)
                    anchors.verticalCenter: parent.verticalCenter
                    x: root.iconsOnly ? (parent.width - width) / 2 : 0
                    source: tab.picture
                    cache: false
                    smooth: true
                }
                Text {
                    id: label
                    visible: !root.iconsOnly && tab.width > 70
                    anchors.left: favicon.right
                    anchors.leftMargin: 8
                    anchors.right: buttons.left
                    anchors.rightMargin: 4
                    anchors.verticalCenter: parent.verticalCenter
                    text: tab.title
                    elide: Text.ElideRight
                    color: tab.current ? root.look.text : Qt.tint(root.look.dim, Qt.alpha(root.look.text, tab.hover * 0.8))
                    font.pixelSize: 13
                    font.weight: tab.current ? Font.DemiBold : Font.Normal
                    renderType: Text.NativeRendering
                }
                Row {
                    id: buttons
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 2
                    visible: !root.iconsOnly
                    // sound: on, or muted; a click mutes or unmutes
                    Item {
                        width: tab.audio ? 20 : 0; height: 20
                        visible: tab.audio !== ""
                        Image {
                            anchors.centerIn: parent
                            width: 14; height: 14
                            sourceSize: Qt.size(14, 14)
                            source: tab.audio ? "image://ike-icon/" + root.look.serial + "/"
                                                + (tab.audio === "muted" ? "audio-volume-muted" : "audio-volume-high") : ""
                            opacity: muteArea.containsMouse ? 1 : 0.8
                        }
                        MouseArea { id: muteArea; anchors.fill: parent; hoverEnabled: true; onClicked: root.strip.mute(tab.index) }
                        Accessible.role: Accessible.Button
                        Accessible.name: tab.audio === "muted" ? root.strip.words["Unmute tab"] : root.strip.words["Mute tab"]
                    }
                    CloseMark {
                        look: root.look
                        name: root.strip.words["Close tab"]
                        shown: tab.current || tab.hover > 0 || !root.chip
                        onPressed: root.strip.close(tab.index)
                    }
                }
            }
            // the icons-only side: the sound's dot over the icon
            Rectangle {
                visible: root.iconsOnly && tab.audio !== ""
                width: 6; height: 6; radius: 0; rotation: 45
                color: tab.audio === "muted" ? root.look.dim : root.look.accent
                x: parent.width / 2 + 6; y: parent.height / 2 - 11
            }

            MouseArea {
                id: area
                anchors.fill: parent
                z: -1
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                property point start
                property bool moving: false
                onPressed: (m) => {
                    start = Qt.point(m.x, m.y)
                    moving = false
                    preview.stop()
                    root.strip.leave()
                    if (m.button === Qt.LeftButton && !tab.current)
                        root.strip.choose(tab.index)
                }
                onPositionChanged: (m) => {
                    if (!pressed) {
                        if (root.dragRow < 0) preview.restart()
                        return
                    }
                    if (!(m.buttons & Qt.LeftButton))
                        return
                    const along = root.vertical ? m.y - start.y : m.x - start.x
                    const off = root.vertical ? m.x - start.x : m.y - start.y
                    if (!moving && Math.abs(along) + Math.abs(off) > 6) {
                        moving = true
                        root.dragSize = root.vertical ? tab.height + list.spacing : tab.width + list.spacing
                        root.dragRow = tab.index
                    }
                    if (!moving)
                        return
                    // pulled away from the strip: it follows the mouse as a picture (windowtabs._tear_off)
                    const away = root.vertical ? (m.x < -40 || m.x > tab.width + 40)
                                               : (m.y < -40 || m.y > tab.height + 40)
                    if (away) {
                        const row = tab.index
                        root.dragRow = -1
                        root.dragShift = 0
                        moving = false
                        area.enabled = false        // lets the press go: the drag has its own loop
                        area.enabled = true
                        root.strip.tearOff(row)
                        return
                    }
                    root.dragShift = along
                }
                onReleased: (m) => {
                    if (moving && root.dragRow >= 0) {
                        const from = root.dragRow, to = root.dropRow
                        root.dragRow = -1
                        root.dragShift = 0
                        if (to !== from)
                            root.strip.move(from, to)
                    }
                    moving = false
                }
                onCanceled: { root.dragRow = -1; root.dragShift = 0; moving = false }
                onClicked: (m) => {
                    if (m.button === Qt.RightButton)
                        root.strip.menu(tab.index, mapToItem(null, m.x, m.y).x, mapToItem(null, m.x, m.y).y)
                    else if (m.button === Qt.MiddleButton)
                        root.strip.close(tab.index)
                }
                onExited: { preview.stop(); root.strip.leave() }
                Timer {
                    id: preview
                    interval: 600
                    onTriggered: {
                        const p = area.mapToItem(null, area.mouseX, area.mouseY)
                        root.strip.hover(tab.index, p.x, p.y)
                    }
                }
            }
        }
    }

    Connections {
        target: root.rows
        function onDataChanged() { root.keepCurrentShown() }
    }
    // where tab row is drawn, in the strip's pixels (Cyber effects play there); empty when not shown
    function tabRect(row) {
        const it = list.itemAtIndex(row)
        if (!it || !it.visible)
            return Qt.rect(0, 0, 0, 0)
        const at = it.mapToItem(root, 0, 0)
        return Qt.rect(at.x, at.y, it.width, it.height)
    }
    function keepCurrentShown() {
        for (let i = 0; i < list.count; i++) {
            const it = list.itemAtIndex(i)
            if (it && it.current) {
                list.positionViewAtIndex(i, ListView.Contain)
                return
            }
        }
    }
}
