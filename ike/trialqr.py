"""Local byte-mode QR encoder for the trial (Model 2, version 5, ECC L)."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPainter, QPixmap
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QMessageBox, QVBoxLayout

from .i18n import T

SIZE = 37
DATA_BYTES = 108
ECC_BYTES = 26
MAX_BYTES = DATA_BYTES - 2
QUIET = 4
MASKS = (
    lambda x, y: (x + y) % 2, lambda x, y: y % 2, lambda x, y: x % 3,
    lambda x, y: (x + y) % 3, lambda x, y: (y // 2 + x // 3) % 2,
    lambda x, y: x * y % 2 + x * y % 3,
    lambda x, y: (x * y % 2 + x * y % 3) % 2,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2,
)


def _multiply(x, y):
    result = 0
    while y:
        if y & 1:
            result ^= x
        x = (x << 1) ^ (0x11D if x & 0x80 else 0)
        y >>= 1
    return result


def _codewords(payload):
    if len(payload) > MAX_BYTES:
        raise ValueError("QR payload exceeds version 5-L capacity")
    bits = f"0100{len(payload):08b}" + "".join(f"{byte:08b}" for byte in payload) + "0000"
    data = [int(bits[i:i+8], 2) for i in range(0, len(bits), 8)]
    data.extend((0xEC, 0x11)[i % 2] for i in range(DATA_BYTES - len(data)))
    generator, root = [1], 1
    for _ in range(ECC_BYTES):
        builder = generator + [0]
        for j, coefficient in enumerate(generator):
            builder[j + 1] ^= _multiply(coefficient, root)
        generator = builder
        root = _multiply(root, 2)
    remainder = data + [0] * ECC_BYTES
    for i in range(DATA_BYTES):
        leading = remainder[i]
        for j, coefficient in enumerate(generator):
            remainder[i + j] ^= _multiply(leading, coefficient)
    return "".join(f"{byte:08b}" for byte in data + remainder[-ECC_BYTES:])


def _format_positions():
    a = ([(8, y) for y in range(6)] + [(8, 7), (8, 8), (7, 8)]
         + [(14 - i, 8) for i in range(9, 15)])
    b = [(SIZE - 1 - i, 8) for i in range(8)] + [(8, SIZE - 15 + i) for i in range(8, 15)]
    return list(zip(a, b))


def _fixed():
    matrix = [[None] * SIZE for _ in range(SIZE)]
    for i in range(SIZE):
        matrix[i][6] = matrix[6][i] = int(i % 2 == 0)
    for cx, cy in ((3, 3), (SIZE - 4, 3), (3, SIZE - 4)):
        for y in range(max(0, cy - 4), min(SIZE, cy + 5)):
            for x in range(max(0, cx - 4), min(SIZE, cx + 5)):
                matrix[y][x] = int(max(abs(x - cx), abs(y - cy)) not in (2, 4))
    center = SIZE - 7
    for y in range(center - 2, center + 3):
        for x in range(center - 2, center + 3):
            matrix[y][x] = int(max(abs(x - center), abs(y - center)) != 1)
    for pair in _format_positions():
        for x, y in pair:
            matrix[y][x] = 0
    matrix[SIZE - 8][8] = 1
    return matrix


def _positions(matrix):
    right = SIZE - 1
    up = True
    while right >= 1:
        if right == 6:
            right -= 1
        for y in (range(SIZE - 1, -1, -1) if up else range(SIZE)):
            for x in (right, right - 1):
                if matrix[y][x] is None:
                    yield x, y
        right -= 2
        up = not up


def _masked(fixed, positions, data, mask):
    matrix = [row.copy() for row in fixed]
    for i, (x, y) in enumerate(positions):
        bit = int(data[i]) if i < len(data) else 0
        matrix[y][x] = bit ^ int(MASKS[mask](x, y) == 0)
    fmt = 8 | mask   # L
    remainder = fmt << 10
    for bit in range(14, 9, -1):
        if remainder & (1 << bit):
            remainder ^= 0x537 << (bit - 10)
    pattern = ((fmt << 10) | remainder) ^ 0x5412
    for bit, pair in enumerate(_format_positions()):
        for x, y in pair:
            matrix[y][x] = (pattern >> bit) & 1
    return matrix


def _penalty(matrix):
    from itertools import groupby

    cost = 0
    for row in [*matrix, *zip(*matrix)]:
        cost += sum(n - 2 for _, group in groupby(row) if (n := len(list(group))) >= 5)
        bits = "".join(map(str, row))
        cost += 40 * (bits.count("00001011101") + bits.count("10111010000"))
    for y in range(SIZE - 1):
        for x in range(SIZE - 1):
            if matrix[y][x] == matrix[y][x + 1] == matrix[y + 1][x] == matrix[y + 1][x + 1]:
                cost += 3
    return cost + abs(sum(map(sum, matrix)) * 20 - SIZE * SIZE * 10) // (SIZE * SIZE) * 10


def render(payload, scale=4):
    code = _codewords(payload)
    fixed = _fixed()
    positions = list(_positions(fixed))
    matrix = min((_masked(fixed, positions, code, mask) for mask in range(8)), key=_penalty)
    size = scale * (SIZE + 2 * QUIET)
    image = QImage(size, size, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    with QPainter(image) as painter:
        for y, row in enumerate(matrix, QUIET):
            for x, dark in enumerate(row, QUIET):
                if dark:
                    painter.fillRect(x * scale, y * scale, scale, scale, Qt.GlobalColor.black)
    return image


def show(win, url):
    from PyQt6.QtCore import QRect

    from .cybereffects import later

    if url.scheme() not in ("http", "https") or url.userInfo():
        return
    try:
        image = render(bytes(url.toEncoded()))
    except ValueError:
        QMessageBox.information(win, "QR", f"{T('Address')} · ≤ {MAX_BYTES} B")
        return
    dlg = QDialog(win)
    dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dlg.setWindowTitle("QR")
    layout = QVBoxLayout(dlg)
    code = QLabel(dlg)
    code.setFixedSize(330, image.height())
    code.setAlignment(Qt.AlignmentFlag.AlignCenter)
    code.setPixmap(QPixmap.fromImage(image))
    code.setAccessibleName(f"QR · {T('Address')}")
    layout.addWidget(code)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=dlg)
    buttons.rejected.connect(dlg.close)
    layout.addWidget(buttons)
    dlg.show()
    # CE-G: four corners close round the code, outside it and its quiet zone
    later(code, win.app.config, "G", 40,
          area=QRect((code.width() - image.width()) // 2, 0, image.width(), image.height()))
    return dlg
