"""mkpdf.py OUT.pdf: a PDF whose fonts are named and not carried in the file (the engine's PDF
viewer then asks the system for each by its name): Helvetica, which every viewer stands in
for, and families of the common packs, regular, bold and italic. For hooks/shot.py."""
import sys

FONTS = ["Helvetica", "DejaVuSans", "LiberationSerif", "NotoSans", "DejaVuSans-Bold", "NotoSerif-Italic",
         "Cantarell-Regular"]


def font_objects(name, add):
    """The objects of one font; the number of the font's own."""
    if name == "Helvetica":
        return add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    about = add("<< /Type /FontDescriptor /FontName /%s /Flags 32 /FontBBox [-200 -250 1200 950] /ItalicAngle 0"
                " /Ascent 900 /Descent -250 /CapHeight 700 /StemV 80 >>" % name)
    return add("<< /Type /Font /Subtype /TrueType /BaseFont /%s /Encoding /WinAnsiEncoding /FontDescriptor %d 0 R >>"
               % (name, about))


def document():
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", ""]

    def add(text):
        objects.append(text)
        return len(objects)

    fonts = [font_objects(name, add) for name in FONTS]
    lines = "".join("/F%d 22 Tf 1 0 0 1 40 %d Tm (%s: The quick brown fox 0123456789) Tj\n" % (i, 760 - 60 * i, name)
                    for i, name in enumerate(FONTS))
    content = add("<< /Length %d >>\nstream\nBT\n%sET\nendstream" % (len(lines) + 6, lines))
    page = add("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents %d 0 R /Resources << /Font << %s >> >> >>"
               % (content, " ".join("/F%d %d 0 R" % (i, n) for i, n in enumerate(fonts))))
    objects[1] = "<< /Type /Pages /Kids [%d 0 R] /Count 1 >>" % page
    out, places = b"%PDF-1.4\n", []
    for number, text in enumerate(objects, 1):
        places.append(len(out))
        out += ("%d 0 obj\n%s\nendobj\n" % (number, text)).encode()
    table = len(out)
    out += ("xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)).encode()
    out += b"".join(("%010d 00000 n \n" % place).encode() for place in places)
    return out + ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, table)).encode()


open(sys.argv[1], "wb").write(document())
