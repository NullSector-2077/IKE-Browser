// The ground of one tab in Cyber QML: its outline for each geometry (Look.shape) and side.
// facet: the current tab rises from the strip with 45-degree shoulders (half of I.K.E.'s octagon);
// line: no ground, a bar with cut ends marks the current tab; chip: a small octagon-cut plate.
// Only edges and fills, no glow: the window stays clear with the effects off.
import QtQuick
import QtQuick.Shapes

Shape {
    id: shape
    required property QtObject look
    property bool vertical: false
    property bool current: false
    property real hover: 0                // 0..1, the hover coming and going
    property real cut: look.shape === "chip" ? 5 : 9
    readonly property bool facet: look.shape === "facet"
    readonly property bool chip: look.shape === "chip"
    readonly property real w: width
    readonly property real h: height
    preferredRendererType: Shape.CurveRenderer
    asynchronous: false

    // the plate: facet across = shoulders up, square foot on the strip's base line;
    // facet down the side = cut corners on the page's side; chip = all four corners cut
    ShapePath {
        id: plate
        strokeWidth: shape.current && !shape.facet ? 1 : (shape.current ? 1 : 0)
        strokeColor: shape.current ? Qt.alpha(look.accent, shape.facet ? 0.55 : 0.7) : "transparent"
        fillColor: shape.current ? (shape.chip ? Qt.alpha(look.accent, look.dark ? 0.16 : 0.12) : look.raised)
                                 : Qt.alpha(look.text, 0.07 * shape.hover)
        joinStyle: ShapePath.MiterJoin
        startX: 0; startY: shape.h
        PathPolyline {
            path: shape.look.shape === "line" ? [] : (shape.chip ? shape.chipPath()
                  : (shape.vertical ? shape.sidePath() : shape.acrossPath()))
        }
    }

    // the mark of the current tab: a bar with cut ends, along the top (across) or the left (down)
    ShapePath {
        strokeWidth: 0
        strokeColor: "transparent"
        fillColor: shape.current ? look.accent : Qt.alpha(look.accent, 0.45 * shape.hover)
        PathPolyline { path: shape.markPath() }
    }

    function acrossPath() {
        const c = cut, ww = w, hh = h
        return [Qt.point(0, hh), Qt.point(0, c + 1), Qt.point(c, 1), Qt.point(ww - c, 1),
                Qt.point(ww, c + 1), Qt.point(ww, hh)]
    }
    function sidePath() {
        const c = cut * 0.7, ww = w, hh = h
        return [Qt.point(0, 0), Qt.point(ww - c, 0), Qt.point(ww, c), Qt.point(ww, hh - c),
                Qt.point(ww - c, hh), Qt.point(0, hh), Qt.point(0, 0)]
    }
    function chipPath() {
        const c = cut, ww = w - 0.5, hh = h - 0.5, o = 0.5
        return [Qt.point(o + c, o), Qt.point(ww - c, o), Qt.point(ww, o + c), Qt.point(ww, hh - c),
                Qt.point(ww - c, hh), Qt.point(o + c, hh), Qt.point(o, hh - c), Qt.point(o, o + c),
                Qt.point(o + c, o)]
    }
    function markPath() {
        if (!current && hover <= 0)
            return []
        const t = look.shape === "line" ? 2.5 : 2, e = t
        if (vertical) {
            const y0 = look.shape === "chip" ? cut + 2 : 6, y1 = h - y0
            return [Qt.point(0, y0), Qt.point(t, y0 + e), Qt.point(t, y1 - e), Qt.point(0, y1)]
        }
        if (look.shape === "line") {
            const x0 = 8, x1 = w - 8
            return [Qt.point(x0, h), Qt.point(x0 + e, h - t), Qt.point(x1 - e, h - t), Qt.point(x1, h)]
        }
        if (look.shape === "chip")
            return []
        const x0 = cut + 1, x1 = w - cut - 1
        return [Qt.point(x0, 1), Qt.point(x1, 1), Qt.point(x1 - e, 1 + t), Qt.point(x0 + e, 1 + t)]
    }
}
