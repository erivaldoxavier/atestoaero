# -*- coding: utf-8 -*-

from pathlib import Path
import math
import random

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "academico" / "assets"

W, H = 1920, 1080

GREEN = "#0F6B4C"
BLUE = "#1D4E89"
INK = "#17202A"
MUTED = "#62707A"
LIGHT_GREEN = "#EFF6F2"
LIGHT_BLUE = "#EDF4FB"
PAPER = "#FFFFFF"
BG = "#F6F8F7"
LINE = "#C8D6CF"
RED = "#B5443C"
YELLOW = "#C58A16"


def font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


F = {
    "title": font(58, True),
    "subtitle": font(30, False),
    "h": font(29, True),
    "body": font(24, False),
    "small": font(18, False),
    "tiny": font(14, False),
    "mono": font(18, False),
}


def draw_round(draw, xy, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def text(draw, xy, value, fill=INK, fnt=None, anchor=None):
    draw.text(xy, value, fill=fill, font=fnt or F["body"], anchor=anchor)


def wrap_lines(draw, value, fnt, max_width):
    words = value.split()
    lines = []
    line = ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textlength(test, font=fnt) <= max_width:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def paragraph(draw, xy, value, max_width, fnt=None, fill=INK, leading=8):
    x, y = xy
    fnt = fnt or F["body"]
    for line in wrap_lines(draw, value, fnt, max_width):
        draw.text((x, y), line, fill=fill, font=fnt)
        y += fnt.size + leading
    return y


def card(draw, xy, title, lines, color=BLUE, icon=None, angle=0):
    x, y, w, h = xy
    draw_round(draw, (x, y, x + w, y + h), 18, PAPER, LINE, 2)
    draw_round(draw, (x, y, x + w, y + 54), 18, color)
    draw.rectangle((x, y + 34, x + w, y + 54), fill=color)
    text(draw, (x + 22, y + 15), title, fill="white", fnt=F["h"])
    yy = y + 78
    for line in lines:
        yy = paragraph(draw, (x + 24, yy), line, w - 48, F["small"], MUTED, 5)
        yy += 8


def draw_fake_qr(draw, x, y, size):
    draw.rectangle((x, y, x + size, y + size), fill="white", outline=INK, width=2)
    cell = size // 13
    random.seed(42)
    for row in range(13):
        for col in range(13):
            finder = (
                (row < 4 and col < 4)
                or (row < 4 and col > 8)
                or (row > 8 and col < 4)
            )
            if finder or random.random() > 0.58:
                draw.rectangle(
                    (x + col * cell + 3, y + row * cell + 3, x + (col + 1) * cell - 3, y + (row + 1) * cell - 3),
                    fill=INK,
                )
    for fx, fy in [(0, 0), (9, 0), (0, 9)]:
        draw.rectangle((x + fx * cell + 4, y + fy * cell + 4, x + (fx + 4) * cell - 4, y + (fy + 4) * cell - 4), outline=INK, width=4)
        draw.rectangle((x + (fx + 1) * cell + 6, y + (fy + 1) * cell + 6, x + (fx + 3) * cell - 6, y + (fy + 3) * cell - 6), fill=INK)


def draw_map(draw, x, y, w, h):
    draw_round(draw, (x, y, x + w, y + h), 14, "#EAF1EA", "#B7C8BA", 2)
    for i in range(6):
        yy = y + 28 + i * 48
        draw.line((x + 15, yy, x + w - 15, yy + random.randint(-18, 18)), fill="#C8D9C8", width=3)
    path = [(x + 48, y + h - 55), (x + 120, y + h - 125), (x + 210, y + h - 110), (x + 285, y + 70), (x + 350, y + 100)]
    draw.line(path, fill=GREEN, width=8, joint="curve")
    for px, py in path[::2]:
        draw.ellipse((px - 9, py - 9, px + 9, py + 9), fill=BLUE)


def draw_chart(draw, x, y, w, h):
    draw_round(draw, (x, y, x + w, y + h), 14, "white", LINE, 2)
    for i in range(4):
        yy = y + 25 + i * 35
        draw.line((x + 20, yy, x + w - 20, yy), fill="#E6ECE8", width=1)
    points = []
    for i in range(9):
        px = x + 28 + i * ((w - 56) / 8)
        py = y + h - 30 - (math.sin(i / 1.3) + 1.1) * 34
        points.append((px, py))
    draw.line(points, fill=YELLOW, width=5)
    text(draw, (x + 20, y + 12), "Vento, temp. e umidade", fill=MUTED, fnt=F["tiny"])


def before_image():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    text(draw, (92, 72), "ANTES DO ATESTOAERO", fill=RED, fnt=F["title"])
    text(draw, (96, 145), "Evidências técnicas espalhadas em arquivos, prints, pastas e sistemas diferentes.", fill=MUTED, fnt=F["subtitle"])

    items = [
        ("Log de voo", ["TXT/CSV/KML", "Pontos, velocidade", "vazão e timestamp"], BLUE, "LOG"),
        ("Mapa", ["Print da área", "rota em KML", "polígono separado"], GREEN, "MAP"),
        ("Documento", ["ANAC/SISANT", "seguro, operador", "validade manual"], "#5E5C8A", "DOC"),
        ("Bula", ["PDF AGROFIT", "dose, cultura", "limites climáticos"], "#7A5C2E", "PDF"),
        ("Clima", ["Print do app", "INMET/estação", "vento e umidade"], YELLOW, "CLM"),
        ("Relatório", ["Planilha manual", "PDF avulso", "sem padrão único"], "#555555", "REL"),
        ("Assinatura", ["Assinatura simples", "sem cadeia clara", "arquivo solto"], "#8B3A62", "ICP"),
        ("Auditoria", ["Histórico disperso", "sem trilha única", "difícil verificar"], RED, "AUD"),
    ]
    positions = [
        (110, 250, 360, 190),
        (530, 230, 360, 190),
        (955, 250, 360, 190),
        (1370, 225, 360, 190),
        (180, 545, 360, 190),
        (610, 575, 360, 190),
        (1045, 545, 360, 190),
        (1440, 590, 360, 190),
    ]
    for (title, lines, color, icon), pos in zip(items, positions):
        card(draw, pos, title, lines, color, icon)

    text(draw, (W // 2, 855), "Resultado: prova fraca, montagem manual e maior risco em fiscalização ou contestação.", fill=RED, fnt=F["h"], anchor="ma")
    draw.line((220, 890, W - 220, 890), fill=LINE, width=3)
    text(draw, (W // 2, 925), "O operador sabe aplicar. O desafio é provar tudo depois do voo.", fill=INK, fnt=F["subtitle"], anchor="ma")
    return img


def after_image():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    text(draw, (92, 72), "DEPOIS DO ATESTOAERO", fill=GREEN, fnt=F["title"])
    text(draw, (96, 145), "As evidências viram um Dossiê Regulatório do Voo, verificável por QR code.", fill=MUTED, fnt=F["subtitle"])

    x, y, w, h = 310, 220, 1300, 700
    draw_round(draw, (x, y, x + w, y + h), 24, PAPER, LINE, 3)
    draw_round(draw, (x, y, x + w, y + 82), 24, GREEN)
    draw.rectangle((x, y + 45, x + w, y + 82), fill=GREEN)
    text(draw, (x + 38, y + 25), "Dossiê Regulatório do Voo", fill="white", fnt=F["h"])
    text(draw, (x + w - 38, y + 28), "AtestoAero", fill="white", fnt=F["h"], anchor="ra")

    draw_map(draw, x + 44, y + 120, 520, 320)
    text(draw, (x + 44, y + 462), "Trilha geográfica + área aplicada", fill=GREEN, fnt=F["body"])

    draw_chart(draw, x + 610, y + 120, 320, 160)
    text(draw, (x + 610, y + 306), "Conformidade: VERDE", fill=GREEN, fnt=F["h"])
    text(draw, (x + 610, y + 352), "Vento: 8 km/h | Temp.: 27 C | UR: 68%", fill=MUTED, fnt=F["small"])
    text(draw, (x + 610, y + 382), "Produto: fungicida | Dose: 1,5 L/ha", fill=MUTED, fnt=F["small"])
    text(draw, (x + 610, y + 412), "Cultura: soja | Área: 42,8 ha", fill=MUTED, fnt=F["small"])

    draw_fake_qr(draw, x + 1000, y + 120, 185)
    text(draw, (x + 1092, y + 320), "Validação pública", fill=BLUE, fnt=F["body"], anchor="ma")
    text(draw, (x + 1092, y + 352), "sem login para fiscal", fill=MUTED, fnt=F["small"], anchor="ma")

    draw_round(draw, (x + 44, y + 530, x + 560, y + 640), 14, LIGHT_GREEN, LINE, 2)
    text(draw, (x + 70, y + 552), "Hash SHA-256", fill=GREEN, fnt=F["h"])
    text(draw, (x + 70, y + 596), "a8f2...91c7 | integridade dos dados", fill=MUTED, fnt=F["small"])

    draw_round(draw, (x + 610, y + 530, x + 930, y + 640), 14, LIGHT_BLUE, LINE, 2)
    text(draw, (x + 636, y + 552), "PDF + ICP/PAdES", fill=BLUE, fnt=F["h"])
    text(draw, (x + 636, y + 596), "assinatura em homologação", fill=MUTED, fnt=F["small"])

    draw_round(draw, (x + 970, y + 530, x + 1255, y + 640), 14, "#FFF8EA", LINE, 2)
    text(draw, (x + 996, y + 552), "Auditoria", fill=YELLOW, fnt=F["h"])
    text(draw, (x + 996, y + 596), "upload > PDF > QR", fill=MUTED, fnt=F["small"])

    text(draw, (W // 2, 970), "Resultado: uma única prova técnica, documental, geográfica e criptográfica.", fill=GREEN, fnt=F["h"], anchor="ma")
    return img


def comparison_image(before, after):
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)
    left = before.resize((900, 506))
    right = after.resize((900, 506))
    text(draw, (W // 2, 55), "Antes e Depois do AtestoAero", fill=INK, fnt=F["title"], anchor="ma")
    text(draw, (W // 2, 125), "Da evidência dispersa ao Dossiê Regulatório do Voo", fill=MUTED, fnt=F["subtitle"], anchor="ma")
    img.paste(left, (70, 220))
    img.paste(right, (950, 220))
    draw.rounded_rectangle((70, 220, 970, 726), radius=18, outline=LINE, width=3)
    draw.rounded_rectangle((950, 220, 1850, 726), radius=18, outline=LINE, width=3)
    draw.polygon([(920, 470), (990, 505), (920, 540)], fill=GREEN)
    draw.rectangle((875, 490, 930, 520), fill=GREEN)
    text(draw, (520, 775), "Prova dispersa", fill=RED, fnt=F["h"], anchor="ma")
    text(draw, (1400, 775), "Prova consolidada", fill=GREEN, fnt=F["h"], anchor="ma")
    text(draw, (W // 2, 880), "Você já faz a aplicação. O AtestoAero transforma essa aplicação em prova.", fill=GREEN, fnt=F["h"], anchor="ma")
    text(draw, (W // 2, 945), "Mockup ilustrativo para apresentação institucional - não usa dados reais de operadores.", fill=MUTED, fnt=F["small"], anchor="ma")
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    before = before_image()
    after = after_image()
    comparison = comparison_image(before, after)
    files = {
        "antes-evidencias-soltas.png": before,
        "depois-dossie-atestoaero.png": after,
        "comparativo-antes-depois-atestoaero.png": comparison,
    }
    for name, image in files.items():
        path = OUT / name
        image.save(path, quality=95)
        print(path)


if __name__ == "__main__":
    main()
