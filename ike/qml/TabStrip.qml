// Cyber QML's tab strip (ike/qmltabs.py, ike/quickstrip.py): the window's tabs across its top or down
// its side. It shows `rows` (the window's own tab list) and asks `strip` (the bridge) for every action;
// it keeps nothing of its own but the mouse's state. Nothing runs at rest: no timer, no animation, no
// repaint unless the model, the look or the mouse changes something. Every text a page or a user
// writes is shown as plain text (Text.PlainText): never read as markup, never a way to load anything.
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
    readonly property bool mirrored: Qt.application.layoutDirection === Qt.RightToLeft
    readonly property int fontPx: look.fontPx
    // the drag of a tab: its row, how far the mouse has come along the strip, and where it would land
    property int dragRow: -1
    property real dragShift: 0
    property real dragSize: 0
    readonly property int dropRow: dragRow < 0 ? -1 : landing()
    property real wheelRest: 0          // a high-resolution wheel's part of a step
    property bool previewing: false     // a preview card is showing: the next tab's comes at once, as classic
    // more tabs across than fit at their narrowest: arrows beside "+" scroll them, as the classic bar's
    readonly property bool crowded: !vertical && rows.shown * (chip ? 52 : 76) > width - plus.width - 10

    LayoutMirroring.enabled: mirrored
    LayoutMirroring.childrenInherit: true
    activeFocusOnTab: true
    focus: true                         // the widget's keyboard focus is the strip's
    Accessible.role: Accessible.PageTabList
    Accessible.name: root.strip.words["Tabs"]
    Keys.onLeftPressed: strip.step(mirrored ? 1 : -1)
    Keys.onRightPressed: strip.step(mirrored ? -1 : 1)
    Keys.onUpPressed: strip.step(-1)
    Keys.onDownPressed: strip.step(1)

    // across: every tab drawn the same width, between a floor (icon and a few letters) and a ceiling
    readonly property real tabSpan: {
        const most = chip ? 188 : 232, least = chip ? 52 : 76      // least: as in `crowded`
        const room = list.width - (vertical ? 0 : 2)
        return Math.max(least, Math.min(most, room / Math.max(1, rows.shown)))
    }
    readonly property real rowHeight: iconsOnly ? 38 : Math.max(chip ? 30 : 34, fontPx + 21)

    // the row the dragged tab would land on: as many drawn tabs on as the mouse has come, folded ones
    // skipped (they take no room)
    function landing() {
        const step = vertical ? rowHeight : tabSpan
        let todo = Math.round(dragShift / step)
        const dir = todo > 0 ? 1 : -1
        let row = dragRow
        while (todo !== 0) {
            const next = row + dir
            if (next < 0 || next >= list.count)
                break
            row = next
            if (!rows.folded(row))
                todo -= dir
        }
        return row
    }
    // a point of the mouse along the strip, in the strip's own pixels (they do not move with a tab)
    function along(item, x, y) {
        const p = item.mapToItem(root, x, y)
        return vertical ? p.y : (mirrored ? -p.x : p.x)
    }
    // the strip's tabs scrolled by a few tabs, toward their end (1) or their start (-1)
    function scrollBy(way) {
        const most = list.originX + list.contentWidth - list.width
        const to = list.contentX + way * root.tabSpan * 3 * (mirrored ? -1 : 1)
        list.contentX = Math.max(list.originX, Math.min(most, to))
    }
    function showCurrent() {
        if (rows.currentRow >= 0)
            list.positionViewAtIndex(rows.currentRow, ListView.Contain)
    }
    function stopDrag() {
        dragRow = -1
        dragShift = 0
    }

    ListView {
        id: list
        anchors.fill: parent
        anchors.leftMargin: vertical ? 0 : 2
        anchors.topMargin: vertical ? 2 : 0
        anchors.rightMargin: vertical ? 0 : plus.width + 6 + (root.crowded ? arrows.width + 4 : 0)
        orientation: vertical ? ListView.Vertical : ListView.Horizontal
        model: root.rows
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: vertical
        cacheBuffer: 0
        currentIndex: -1
        header: vertical ? sideHead : null
        headerPositioning: ListView.OverlayHeader      // "New tab" stays in sight, as the classic button
        delegate: tabDelegate
        onWidthChanged: Qt.callLater(root.showCurrent)    // once the list has laid its tabs out again
        // the strip's own wheel across: a step for each notch, as the classic bar does
        WheelHandler {
            enabled: !root.vertical
            onWheel: (e) => {
                root.wheelRest += e.angleDelta.y || e.angleDelta.x
                while (Math.abs(root.wheelRest) >= 120) {
                    const notch = root.wheelRest > 0 ? 1 : -1
                    root.wheelRest -= 120 * notch
                    root.strip.step(-notch)
                }
            }
        }
    }

    // New tab, at the end of the tabs across (it follows them until the strip is full)
    Item {
        id: plus
        visible: !root.vertical
        width: 30; height: 28
        // how far the tabs reach from the strip's leading edge: their width less what is scrolled away
        // (a mirrored list scrolls from its right: contentX runs from -width down)
        readonly property real scrolled: root.mirrored ? -list.width - list.contentX : list.contentX - list.originX
        readonly property real end: root.crowded ? root.width - width - 2       // the arrows before it
                                                 : Math.min(2 + list.contentWidth - scrolled + 6, root.width - width - 2)
        x: root.mirrored ? root.width - width - end : end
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
            // the second click of two: a second tab, as on the classic button (and not the empty room's)
            onDoubleClicked: root.strip.newTab()
        }
        Accessible.role: Accessible.Button
        Accessible.name: root.strip.words["New tab"]
    }

    // the arrows of a crowded strip, before "+": toward the start, toward the end
    Row {
        id: arrows
        visible: root.crowded
        spacing: 0
        x: root.mirrored ? plus.x + plus.width + 4 : plus.x - width - 4
        anchors.verticalCenter: parent.verticalCenter
        Repeater {
            model: [-1, 1]
            Item {
                required property int modelData
                width: 22; height: 28
                Rectangle {
                    anchors.fill: parent
                    anchors.margins: 2
                    color: Qt.alpha(root.look.text, arrowArea.containsMouse ? 0.08 : 0)
                }
                Image {
                    anchors.centerIn: parent
                    width: 14; height: 14
                    sourceSize: Qt.size(14, 14)
                    source: "image://ike-icon/" + root.look.serial + "/"
                            + ((modelData < 0) !== root.mirrored ? "go-previous" : "go-next")
                }
                MouseArea {
                    id: arrowArea
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: root.scrollBy(parent.modelData)
                }
                Accessible.role: Accessible.Button
                Accessible.name: modelData < 0 ? root.strip.words["Back"] : root.strip.words["Forward"]
            }
        }
    }

    // empty room across: a double click opens a new tab, a press moves a window without a frame;
    // tabs of other windows land anywhere on the strip
    function emptyAt(pt) {
        const inPlus = plus.visible && plus.contains(plus.mapFromItem(root, pt.x, pt.y))
        const inArrows = arrows.visible && arrows.contains(arrows.mapFromItem(root, pt.x, pt.y))
        return !inPlus && !inArrows && list.indexAt(pt.x + list.contentX - list.x, pt.y + list.contentY - list.y) < 0
    }
    TapHandler {
        acceptedButtons: Qt.LeftButton
        onPressedChanged: if (pressed && root.emptyAt(point.position)) root.strip.moveWindow()
        onDoubleTapped: (pt) => { if (root.emptyAt(pt.position)) root.strip.newTab() }
    }
    DropArea {
        anchors.fill: parent
        keys: ["application/x-ike-tab"]
        onDropped: (drop) => { root.strip.take(drop.getDataAsString("application/x-ike-tab")); drop.accept() }
    }
    HoverHandler {
        onHoveredChanged: {
            if (hovered) {
                root.strip.entered()
            } else {
                root.previewing = false
                root.strip.leave()
            }
        }
    }

    Component {
        id: sideHead
        Item {
            width: list.width
            height: root.rowHeight
            z: 3
            Rectangle {                     // the tabs scroll beneath it
                anchors.fill: parent
                color: root.look.ground
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: 3
                color: headArea.containsMouse ? Qt.alpha(root.look.text, 0.08) : "transparent"
            }
            Image {
                id: headIcon
                width: 16; height: 16
                sourceSize: Qt.size(16, 16)
                anchors.verticalCenter: parent.verticalCenter
                anchors.left: parent.left
                anchors.leftMargin: root.iconsOnly ? (parent.width - 16) / 2 : 12
                source: "image://ike-icon/" + root.look.serial + "/tab-new"
            }
            Text {
                visible: !root.iconsOnly
                anchors.left: headIcon.right
                anchors.leftMargin: 8
                anchors.right: parent.right
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                text: root.strip.words["New tab"]
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: root.look.text
                font.pixelSize: root.fontPx
                renderType: Text.NativeRendering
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
            // the whole tab's hover, its close and mute buttons included (they have mouse areas of their own)
            property real hover: pointer.hovered && root.dragRow < 0 ? 1 : 0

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
            readonly property real shift: dragged ? root.dragShift : aside
            transform: Translate {
                x: root.vertical ? 0 : (root.mirrored ? -tab.shift : tab.shift)
                y: root.vertical ? tab.shift : 0
                Behavior on x { enabled: !tab.dragged && root.motionMs > 0; NumberAnimation { duration: root.motionMs; easing.type: Easing.OutCubic } }
                Behavior on y { enabled: !tab.dragged && root.motionMs > 0; NumberAnimation { duration: root.motionMs; easing.type: Easing.OutCubic } }
            }
            Behavior on hover { enabled: root.motionMs > 0; NumberAnimation { duration: root.motionMs } }

            Accessible.role: Accessible.PageTab
            Accessible.name: title
            Accessible.description: tip
            Accessible.selected: current

            HoverHandler { id: pointer }

            TabShape {
                anchors.fill: parent
                anchors.topMargin: root.vertical || root.chip ? (root.chip ? 3 : 1) : 4
                anchors.bottomMargin: root.vertical ? 1 : (root.chip ? 3 : 0)
                anchors.leftMargin: root.chip ? (root.vertical ? 4 : 2) : 0
                anchors.rightMargin: root.chip ? (root.vertical ? 4 : 2) : (root.vertical ? 2 : 0)
                look: root.look
                vertical: root.vertical
                current: tab.current
                hover: tab.hover
                transform: Scale { xScale: root.mirrored ? -1 : 1; origin.x: tab.width / 2 }
            }
            // the keyboard is on the strip: the current tab says so (its outline, as a focused button)
            Rectangle {
                visible: root.activeFocus && tab.current
                anchors.fill: parent
                anchors.margins: 2
                color: "transparent"
                border.width: 1
                border.color: root.look.accent
            }
            // a slanted divider between two quiet tabs (facet), I.K.E.'s 45 degrees
            Shape {
                visible: !root.vertical && root.look.shape === "facet" && !tab.current && tab.hover === 0
                         && index < list.count - 1
                x: root.mirrored ? -3 : tab.width - 3
                y: 11; width: 6; height: tab.height - 18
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
                anchors.rightMargin: root.iconsOnly ? 0 : 8
                opacity: tab.sleeping ? 0.55 : 1

                Image {
                    id: favicon
                    width: 16; height: 16
                    sourceSize: Qt.size(16, 16)
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.left: parent.left
                    anchors.leftMargin: root.iconsOnly ? (parent.width - width) / 2 : 0
                    source: tab.picture
                    cache: false
                }
                Text {
                    id: label
                    anchors.left: favicon.right
                    anchors.leftMargin: 8
                    anchors.right: buttons.left
                    anchors.rightMargin: 4
                    anchors.verticalCenter: parent.verticalCenter
                    // a few letters at least, or none: a narrow tab shows its icon alone
                    visible: !root.iconsOnly && width >= 3 * root.fontPx
                    text: tab.title
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    color: tab.current ? root.look.text : Qt.tint(root.look.dim, Qt.alpha(root.look.text, tab.hover * 0.8))
                    font.pixelSize: root.fontPx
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
                width: 6; height: 6; rotation: 45
                color: tab.audio === "muted" ? root.look.dim : root.look.accent
                x: parent.width / 2 + 6; y: parent.height / 2 - 11
            }

            MouseArea {
                id: area
                anchors.fill: parent
                z: -1
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                preventStealing: true           // down the side the list scrolls by the wheel: a drag is the tab's
                property real start
                property point pressedAt
                property bool moving: false
                property bool torn: false           // pulled out: the rest of this press is the drag's own
                property bool carded: false         // this tab's preview was asked for since the mouse came
                onPressed: (m) => {
                    start = root.along(area, m.x, m.y)
                    pressedAt = area.mapToItem(root, m.x, m.y)
                    moving = torn = false
                    preview.stop()
                    root.previewing = false
                    root.strip.leave()
                    if (m.button === Qt.LeftButton && !tab.current)
                        root.strip.choose(tab.index)
                }
                onPositionChanged: (m) => {
                    if (!pressed) {
                        if (root.dragRow >= 0 || carded)
                            return
                        if (root.previewing)
                            preview.triggered()
                        else
                            preview.restart()
                        return
                    }
                    if (torn || !(m.buttons & Qt.LeftButton))
                        return
                    const now = area.mapToItem(root, m.x, m.y)
                    const shift = root.along(area, m.x, m.y) - start
                    const off = root.vertical ? now.x - pressedAt.x : now.y - pressedAt.y
                    if (!moving && Math.abs(shift) + Math.abs(off) > 6) {
                        moving = true
                        root.dragSize = root.vertical ? tab.height : tab.width
                        root.dragRow = tab.index
                    }
                    if (!moving)
                        return
                    // pulled away from the strip: it follows the mouse as a picture (windowtabs._tear_off)
                    const away = root.vertical ? (now.x < -40 || now.x > root.width + 40)
                                               : (now.y < -40 || now.y > root.height + 40)
                    if (away) {
                        const row = tab.index
                        root.stopDrag()
                        moving = false
                        torn = true
                        root.strip.tearOff(row)
                        return
                    }
                    root.dragShift = shift
                }
                onReleased: (m) => {
                    if (moving && root.dragRow >= 0) {
                        const from = root.dragRow, to = root.dropRow
                        root.stopDrag()
                        if (to !== from)
                            root.strip.move(from, to)
                    }
                    moving = false
                }
                onCanceled: { root.stopDrag(); moving = false }
                onClicked: (m) => {
                    const at = area.mapToItem(null, m.x, m.y)
                    if (m.button === Qt.RightButton)
                        root.strip.menu(tab.index, at.x, at.y)
                    else if (m.button === Qt.MiddleButton)
                        root.strip.close(tab.index)
                }
                onExited: { preview.stop(); carded = false; root.strip.leave() }
                Timer {
                    id: preview
                    interval: 600
                    onTriggered: {
                        const p = area.mapToItem(null, area.mouseX, area.mouseY)
                        root.previewing = area.carded = true
                        root.strip.hover(tab.index, p.x, p.y)
                    }
                }
            }
        }
    }

    // the current tab is always in sight (a new tab, a click, a key, a tab of another window); a tab
    // that comes or goes while one is dragged ends the drag (its row would no longer be the same)
    Connections {
        target: root.rows
        function onChanged() { root.showCurrent() }
        function onRowsInserted() { root.stopDrag() }
        function onRowsRemoved() { root.stopDrag() }
        function onModelReset() { root.stopDrag() }
    }
    // where tab row is drawn, in the strip's pixels (Cyber effects play there); empty when not shown
    function tabRect(row) {
        const it = list.itemAtIndex(row)
        if (!it || !it.visible)
            return Qt.rect(0, 0, 0, 0)
        const at = it.mapToItem(root, 0, 0)
        return Qt.rect(at.x, at.y, it.width, it.height)
    }
}
