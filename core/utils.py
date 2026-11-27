# =====================================================================
# core/utils.py · Utilidades reutilizables (campos, Excel, Word, PDF, QR)
# =====================================================================
import base64
import zipfile
from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.http import HttpResponse
from django.template.loader import render_to_string
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from PIL import Image, ImageDraw
from reportlab.graphics.barcode import qr
from xhtml2pdf import pisa


def valor_campo(objeto, ruta):
    """Lee un dato siguiendo una ruta con '__': valor_campo(est, 'carrera__facultad__nombre')."""
    for parte in ruta.split("__"):
        if objeto is None:
            return ""
        display = getattr(objeto, f"get_{parte}_display", None)
        objeto = display() if display else getattr(objeto, parte, "")
        if callable(objeto):
            objeto = objeto()
    return "" if objeto is None else objeto


def exportar_excel(titulo, encabezados, filas, nombre_archivo):
    """Genera y descarga un archivo .xlsx con los datos filtrados."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = titulo[:31]
    hoja.append([titulo])
    hoja["A1"].font = Font(bold=True, size=14, color="0B3D91")
    hoja.append([])
    hoja.append(encabezados)
    for celda in hoja[3]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="0B3D91")
    for fila in filas:
        hoja.append([v if isinstance(v, (int, float)) else str(v) for v in fila])
    for columna in hoja.columns:
        largo = max(len(str(c.value or "")) for c in columna)
        hoja.column_dimensions[columna[0].column_letter].width = min(largo + 3, 50)
    hoja.freeze_panes = "A4"

    respuesta = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre_archivo}.xlsx"'
    libro.save(respuesta)
    return respuesta


def exportar_word(titulo, subtitulo, encabezados, filas, nombre_archivo):
    """Genera un documento Word (.docx) nativo con tabla estilizada sin dependencias externas."""
    filas_xml = []

    # Fila de encabezado
    celdas_head = "".join(
        f'<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="0B3D91"/></w:tcPr>'
        f'<w:p><w:r><w:rPr><w:b/><w:color w:val="FFFFFF"/><w:sz w:val="20"/></w:rPr>'
        f'<w:t>{escape(str(e))}</w:t></w:r></w:p></w:tc>'
        for e in encabezados
    )
    filas_xml.append(f"<w:tr>{celdas_head}</w:tr>")

    # Filas de datos
    for idx, fila in enumerate(filas):
        fondo = "F0F6FF" if idx % 2 == 1 else "FFFFFF"
        celdas = "".join(
            f'<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{fondo}"/></w:tcPr>'
            f'<w:p><w:r><w:rPr><w:sz w:val="18"/></w:rPr>'
            f'<w:t>{escape(str(v))}</w:t></w:r></w:p></w:tc>'
            for v in fila
        )
        filas_xml.append(f"<w:tr>{celdas}</w:tr>")

    document_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:r>
        <w:rPr><w:b/><w:color w:val="0B3D91"/><w:sz w:val="32"/></w:rPr>
        <w:t>{escape(str(titulo))}</w:t>
      </w:r>
    </w:p>
    <w:p>
      <w:r>
        <w:rPr><w:color w:val="555555"/><w:sz w:val="20"/></w:rPr>
        <w:t>{escape(str(subtitulo))}</w:t>
      </w:r>
    </w:p>
    <w:tbl>
      <w:tblPr>
        <w:tblW w:w="5000" w:type="pct"/>
        <w:tblBorders>
          <w:top w:val="single" w:sz="6" w:space="0" w:color="CCCCCC"/>
          <w:bottom w:val="single" w:sz="6" w:space="0" w:color="CCCCCC"/>
          <w:insideH w:val="single" w:sz="4" w:space="0" w:color="DDDDDD"/>
          <w:insideV w:val="single" w:sz="4" w:space="0" w:color="DDDDDD"/>
        </w:tblBorders>
      </w:tblPr>
      {''.join(filas_xml)}
    </w:tbl>
    <w:sectPr><w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/></w:sectPr>
  </w:body>
</w:document>'''

    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>'''

    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types)
        docx.writestr("_rels/.rels", rels)
        docx.writestr("word/document.xml", document_xml)

    respuesta = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre_archivo}.docx"'
    return respuesta


def generar_qr_base64(texto, size=140):
    """Genera un código QR en PNG codificado en base64 usando reportlab + Pillow."""
    widget = qr.QrCodeWidget(texto)
    drawing = widget.draw()
    # Extraer los rectángulos negros de la matriz QR generada por reportlab
    bounds = widget.getBounds()
    w = bounds[2] - bounds[0]
    h = bounds[3] - bounds[1]
    img = Image.new("RGB", (size, size), "white")
    draw = ImageDraw.Draw(img)
    scale_x = size / w if w else 1
    scale_y = size / h if h else 1

    def _draw_group(group):
        for item in getattr(group, "contents", []):
            if hasattr(item, "contents"):
                _draw_group(item)
            elif item.__class__.__name__ == "Rect":
                fill = getattr(item, "fillColor", None)
                if fill is not None and (fill.red, fill.green, fill.blue) != (1, 1, 1):
                    x0 = item.x * scale_x
                    y0 = size - (item.y + item.height) * scale_y
                    x1 = (item.x + item.width) * scale_x
                    y1 = size - item.y * scale_y
                    draw.rectangle([x0, y0, x1, y1], fill="black")

    _draw_group(drawing)
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def enlazar_archivos(uri, rel):
    """Convierte URLs /media/ y /static/ a rutas del disco para xhtml2pdf."""
    if uri.startswith(settings.MEDIA_URL):
        return str(settings.MEDIA_ROOT / uri.replace(settings.MEDIA_URL, ""))
    if uri.startswith(settings.STATIC_URL):
        return str(settings.BASE_DIR / "static" / uri.replace(settings.STATIC_URL, ""))
    return uri


def render_pdf(template, contexto, nombre_archivo, descargar=False):
    """Renderiza un template Django a PDF con xhtml2pdf."""
    html = render_to_string(template, contexto)
    buffer = BytesIO()
    resultado = pisa.CreatePDF(html, dest=buffer, link_callback=enlazar_archivos)
    if resultado.err:
        return HttpResponse("Error al generar el PDF", status=500)
    respuesta = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    modo = "attachment" if descargar else "inline"
    respuesta["Content-Disposition"] = f'{modo}; filename="{nombre_archivo}.pdf"'
    return respuesta
