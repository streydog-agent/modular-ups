"""One printable guide, read from the rendered text of docs/User-Manual.md."""
from html import escape
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

PHYSICAL = Path(__file__).resolve().parents[1]
FONTS = Path('/usr/share/fonts/truetype/dejavu')
W, H = letter
M = 40
WIDTH = W - 2 * M
INK, TEAL, RULE, RUST = map(colors.HexColor, ('#172E3E', '#006B6E', '#D7E2E5', '#893614'))
VIEWS = {
    'before-installation': 'Load/Views/Rear.jpg',
    'identify-the-parts': 'Case/Views/Deployed.png',
    'cold-setup-after-approval': None,
    'controls-and-faults': 'Load/Views/Factory.jpg',
    'cold-plug-removal': 'Station/Views/Boot.jpg',
    'repacking': 'Load/Views/Packed.jpg',
}


def inline(node):
    text = escape(node.text or '')
    for child in node:
        content = inline(child)
        if child.tag == 'strong':
            content = f'<b>{content}</b>'
        elif child.tag == 'a':
            url = child.get('href')
            if url.startswith('https://'):
                content = f'<link color="#006B6E" href="{escape(url)}"><u>{content}</u></link>'
            elif url.endswith('/Boot.jpg'):
                content = f'<link color="#006B6E" href="#plug"><u>{content}</u></link>'
            # Local cross-references remain text. The standalone PDF needs no companion files.
        else:
            raise ValueError(child.tag)
        text += content + escape(child.tail or '')
    return text


def para(node, size=10.9, face='Manual', ink=INK):
    style = ParagraphStyle('owner', fontName=face, fontSize=size, leading=size * 1.44,
                           textColor=ink, splitLongWords=False)
    return Paragraph(inline(node), style)


def table(node):
    data = []
    size = 10.4 if len(node.findall('.//tr')) == 5 else 9.9
    for i, row in enumerate(node.iter('tr')):
        data.append([para(cell, size, 'ManualBold' if not i or not j else 'Manual',
                          colors.white if not i else INK) for j, cell in enumerate(row)])
    left = 198 if len(data) == 5 else 133
    return Table(data, colWidths=[left, WIDTH - left], style=TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), INK),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F1F6F6')]),
        ('LINEBELOW', (0, 1), (-1, -1), 0.45, RULE),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))


def label(pdf, x, y, text, size, ink=TEAL, face='ManualBold'):
    pdf.setFillColor(ink)
    pdf.setFont(face, size)
    pdf.drawString(x, y, text)


def frame(pdf, number, heading):
    pdf.bookmarkPage(str(number))
    pdf.addOutlineEntry(heading, str(number))
    label(pdf, M, H - 39, 'MODULAR UPS    /    DISTRIBUTED 450', 9.3)
    label(pdf, W - M - pdfmetrics.stringWidth('DESIGN REVIEW', 'ManualBold', 9.3),
          H - 39, 'DESIGN REVIEW', 9.3, RUST)
    pdf.setStrokeColor(RULE)
    pdf.line(M, H - 51, W - M, H - 51)
    pdf.line(M, 49, W - M, 49)
    label(pdf, M, 30, 'Engineering hold    ·    0 units    ·    0 J', 9.3, RUST)
    label(pdf, W - M - 123, 30, f'User manual     {number:02d} / 07', 9.3, INK)
    label(pdf, M, H - 92, heading, 25, INK)
    return H - 109


def image(pdf, name, x, top, width, height):
    reader = ImageReader(str(PHYSICAL / name))
    w, h = reader.getSize()
    factor = min(height / h, width / w)
    if name.endswith('/Boot.jpg'):
        pdf.bookmarkPage('plug', fit='FitR', left=x, bottom=top-height, right=x+width, top=top)
    pdf.drawImage(reader, x + (width - w * factor) / 2, top - (height + h * factor) / 2,
                  w * factor, h * factor)


def item(pdf, obj, y, width=WIDTH, x=M, highlight=False, number=None):
    if highlight:
        width, x = width - 28, x + 14
    if number:
        label(pdf, x, y - 12, f'{number:02d}', 11)
        x, width = x + 30, width - 30
    w, h = obj.wrap(width, H)
    if highlight:
        pdf.setFillColor(colors.HexColor('#FFF3E9'))
        pdf.rect(M, y - h - 18, WIDTH, h + 18, fill=1, stroke=0)
        pdf.setFillColor(RUST)
        pdf.rect(M, y - h - 18, 3, h + 18, fill=1, stroke=0)
        y -= 9
    obj.drawOn(pdf, x, y - h)
    return y - h - (19 if highlight else 10)


def owner_guide(html):
    """Typeset the manual body. The printed edition follows the seven source sections."""
    document = ElementTree.fromstring(b'<guide>' + html.split(b'<main>')[1].split(b'</main>')[0] + b'</guide>')
    cover, lead, first, summary, *sections = document
    pages = {}
    for node in sections:
        if node.tag == 'h2':
            page = node.get('id')
            pages[page] = [node.text]
        else:
            pages[page].append(node)
    if list(pages) != list(VIEWS) or first.get('id') != 'what-the-kit-does':
        raise ValueError('User manual structure changed. Review the print layout.')
    rl_config.useA85 = 0
    pdfmetrics.registerFont(TTFont('Manual', str(FONTS / 'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('ManualBold', str(FONTS / 'DejaVuSans-Bold.ttf')))
    pdfmetrics.registerFontFamily('Manual', normal='Manual', bold='ManualBold')
    output = BytesIO()
    pdf = Canvas(output, pagesize=letter, invariant=1, pageCompression=1)
    pdf.setTitle(cover.text)
    pdf.setAuthor('Modular UPS')
    y = frame(pdf, 1, cover.text)
    y = item(pdf, para(lead, 10.9, ink=RUST), y, highlight=True)
    image(pdf, 'Case/Views/Split.png', M, y - 2, WIDTH, 236)
    label(pdf, M, y - 266, first.text, 17, INK)
    y = item(pdf, para(summary), y - 276)
    if y < 132:
        raise ValueError(f'Cover overflow at {y}')
    for i, (heading, *_) in enumerate(pages.values()):
        x, top = M + (i % 2) * 269, 119 - 22 * (i // 2)
        label(pdf, x, top, f'{i+2:02d}    {heading}', 10)
        pdf.linkRect(heading, str(i+2), (x, top - 3, x + 254, top + 12), thickness=0)
    pdf.showPage()
    for number, (key, (heading, *nodes)) in enumerate(pages.items(), 2):
        y = frame(pdf, number, heading)
        if number in (3, 5, 6, 7):
            width = 243 if number in (3, 5) else 207
            intro = para(nodes.pop(0), 11.4 if number >= 5 else 10.9)
            _, h = intro.wrap(width, H)
            frame_h = max(h, 165 if number < 6 else 211)
            item(pdf, intro, y - (frame_h - h) / 2, width)
            image(pdf, VIEWS[key], M + width + 15, y, WIDTH - width - 15, frame_h)
            y -= frame_h + 16
        for node in nodes:
            if node.tag == 'p':
                y = item(pdf, para(node, 11.6 if number >= 5 else 10.9), y, highlight=number == 3)
            elif node.tag == 'blockquote':
                y = item(pdf, para(node[0], 10.9, 'ManualBold', RUST), y, highlight=True)
            elif node.tag == 'div' and node[0].tag == 'table':
                y = item(pdf, table(node[0]), y)
            elif node.tag == 'ol':
                for n, step in enumerate(node, 1):
                    y = item(pdf, para(step, 11.1 if number == 4 else 11.75), y, number=n)
            else:
                raise ValueError(node.tag)
        if y < 52:
            raise ValueError(f'User manual overflow on page {number} at {y}')
        if number == 2:
            image(pdf, VIEWS[key], M, y - 2, WIDTH, y - 63)
        pdf.showPage()
    pdf.save()
    return output.getvalue()
