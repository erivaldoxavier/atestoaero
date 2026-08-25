from pathlib import Path

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "resumo-executivo-atestoaero-uniceub.pdf"

GREEN = colors.HexColor("#0F6B4C")
GREEN_DARK = colors.HexColor("#0A4F3A")
BLUE = colors.HexColor("#1D4E89")
INK = colors.HexColor("#17202A")
MUTED = colors.HexColor("#5E6B75")
LIGHT = colors.HexColor("#F6F8F7")
LIGHT_GREEN = colors.HexColor("#EFF6F2")
LINE = colors.HexColor("#C8D6CF")
YELLOW = colors.HexColor("#C58A16")


class Rule(Flowable):
    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        return avail_width, 0.25 * cm

    def draw(self):
        self.canv.setStrokeColor(LINE)
        self.canv.setLineWidth(0.7)
        self.canv.line(0, 0.12 * cm, self.width, 0.12 * cm)


def styles():
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle(
            "cover_title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=31,
            leading=36,
            textColor=GREEN,
            alignment=TA_LEFT,
            spaceAfter=10,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=15,
            leading=21,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=10,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=GREEN,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=16,
            textColor=BLUE,
            spaceBefore=7,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10.2,
            leading=14.6,
            textColor=INK,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.8,
            leading=11.5,
            textColor=MUTED,
            spaceAfter=4,
        ),
        "quote": ParagraphStyle(
            "quote",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=GREEN,
            alignment=TA_CENTER,
            backColor=LIGHT_GREEN,
            borderColor=LINE,
            borderWidth=0.7,
            borderPadding=10,
            spaceBefore=8,
            spaceAfter=10,
        ),
        "table_head": ParagraphStyle(
            "table_head",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=colors.white,
        ),
        "table_cell": ParagraphStyle(
            "table_cell",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.7,
            leading=11.2,
            textColor=INK,
        ),
        "center": ParagraphStyle(
            "center",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


def p(text, style):
    return Paragraph(text, style)


def bullet(text, s):
    return p(f"- {text}", s["body"])


def qr(value, size=3.0 * cm):
    code = QrCodeWidget(value)
    bounds = code.getBounds()
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    drawing = Drawing(size, size, transform=[size / width, 0, 0, size / height, 0, 0])
    drawing.add(code)
    return drawing


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(doc.leftMargin, A4[1] - 1.2 * cm, A4[0] - doc.rightMargin, A4[1] - 1.2 * cm)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.setFillColor(GREEN)
    canvas.drawString(doc.leftMargin, A4[1] - 0.9 * cm, "AtestoAero")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(A4[0] - doc.rightMargin, A4[1] - 0.9 * cm, "Resumo executivo")
    canvas.setStrokeColor(LINE)
    canvas.line(doc.leftMargin, 1.35 * cm, A4[0] - doc.rightMargin, 1.35 * cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, 0.95 * cm, "TECHDDM Inova | atestoaero.tech | xxavier17@gmail.com | (61) 99808-1361")
    canvas.drawRightString(A4[0] - doc.rightMargin, 0.95 * cm, f"Pagina {doc.page}")
    canvas.restoreState()


def cover(s):
    left = [
        p("Resumo executivo", s["cover_title"]),
        p("Projeto AtestoAero", s["cover_sub"]),
        p("Voce ja faz a aplicacao. O AtestoAero transforma essa aplicacao em prova.", s["quote"]),
        p(
            "Plataforma SaaS de compliance e rastreabilidade agricola para pulverizacao com drones, reunindo telemetria, clima, mapa, bula, documentos, hashes, auditoria, QR code e assinatura digital em um Dossie Regulatorio do Voo.",
            s["body"],
        ),
        Spacer(1, 0.2 * cm),
        p("<b>Empresa:</b> TECHDDM INOVA SIMPLES (I.S.)", s["body"]),
        p("<b>Fundador/CEO:</b> Erivaldo Xavier Duarte", s["body"]),
        p("<b>Website:</b> https://atestoaero.tech", s["body"]),
    ]
    right = [
        p("<b>Acesse a demo</b>", s["center"]),
        qr("https://atestoaero.tech", 3.6 * cm),
        Spacer(1, 0.15 * cm),
        p("QR code para abrir o site demonstrativo.", s["center"]),
    ]
    table = Table([[left, right]], colWidths=[11.1 * cm, 4.2 * cm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.7, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 14),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    return [Spacer(1, 1.2 * cm), table, Spacer(1, 1.0 * cm), p("Material para reunioes com UniCEUB, operadores e parceiros - Agosto de 2026", s["small"])]


def problem_solution(s):
    rows = [
        ["Evidencia dispersa hoje", "Como o AtestoAero organiza"],
        ["Log de voo, mapa, clima, documentos e relatorio ficam em sistemas, pastas e prints separados.", "Consolida evidencias em um Dossie Regulatorio do Voo com mapa, PDF, QR code, hash e auditoria."],
        ["A bula e os limites tecnicos precisam ser conferidos manualmente.", "Cadastra regras tecnicas e permite cruzamento com dados operacionais e meteorologicos."],
        ["Em fiscalizacao ou contestacao, a prova precisa ser montada as pressas.", "Gera um pacote de evidencias pronto para apresentacao e verificacao publica."],
    ]
    table = Table(
        [[p(cell, s["table_head"] if i == 0 else s["table_cell"]) for cell in row] for i, row in enumerate(rows)],
        colWidths=[7.5 * cm, 7.8 * cm],
        repeatRows=1,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), GREEN),
                ("GRID", (0, 0), (-1, -1), 0.35, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return [
        p("1. Cenario e problema de mercado", s["h1"]),
        p(
            "O uso de drones para pulverizacao agricola cresce no Brasil, mas a comprovacao regulatoria ainda e muito manual. O operador aplica com tecnica, porem precisa provar rapidamente quando, onde, como e em quais condicoes a operacao ocorreu.",
            s["body"],
        ),
        p(
            "Quando surge fiscalizacao, exigencia de cooperativa, acionamento de seguradora ou contestacao por deriva, informacoes espalhadas em logs, prints, planilhas e PDFs fragilizam a resposta.",
            s["body"],
        ),
        Spacer(1, 0.2 * cm),
        table,
        Spacer(1, 0.35 * cm),
        p("2. A solucao", s["h1"]),
        p(
            "O AtestoAero atua como cartorio digital da pulverizacao agricola com drones. Seu diferencial nao e substituir sistemas de mapa ou gestao de frota, mas criar uma camada de prova, conformidade e rastreabilidade regulatoria.",
            s["body"],
        ),
        p("O Dossie Regulatorio do Voo consolida mapa, telemetria, clima, produto, documentos, matriz regulatoria, hash SHA-256, trilha de auditoria e QR code de validacao publica.", s["body"]),
    ]


def model_page(s):
    return [
        p("3. Modelo de negocio e maturidade tecnica", s["h1"]),
        p(
            "O AtestoAero esta em fase de MVP funcional publicado e validacao comercial. A plataforma ja possui ambiente demonstrativo online e arquitetura enxuta baseada em Django, PostgreSQL, MinIO/S3, Caddy e Docker em VPS.",
            s["body"],
        ),
        p("Hipotese inicial de monetizacao", s["h2"]),
        bullet("SaaS B2B para operadores autonomos e pequenas empresas de drones agricolas.", s),
        bullet("Assinatura mensal entre R$ 150 e R$ 250 como hipotese inicial.", s),
        bullet("Franquia de dossies mensais e cobranca adicional por excedente.", s),
        bullet("Possibilidade futura de planos por operador, drone, volume ou integracao corporativa.", s),
        Spacer(1, 0.25 * cm),
        p("Pontos de transparencia", s["h2"]),
        bullet("A assinatura ICP-Brasil/PAdES esta preparada/em homologacao com certificadora parceira.", s),
        bullet("Preco, margem, canais e disposicao a pagar ainda precisam ser validados com mercado real.", s),
        bullet("O proximo marco e um piloto com 3 a 5 voos reais, termo de privacidade e feedback estruturado.", s),
        Spacer(1, 0.2 * cm),
        p("4. Objetivo da consultoria de Administracao - UniCEUB", s["h1"]),
        p(
            "A engenharia do MVP esta encaminhada. O desafio atual e validar posicionamento comercial, precificacao e estrategia de entrada no mercado. A consultoria pode apoiar com entrevistas, analise competitiva, ICP, pricing e funil de vendas.",
            s["body"],
        ),
    ]


def request_page(s):
    rows = [
        ["Pilar", "Entregavel esperado"],
        ["Mapeamento de mercado", "Segmentos prioritarios, concorrentes diretos/indiretos e solucoes substitutas."],
        ["Precificacao", "Validacao de modelos: mensalidade, por dossie, por drone, por volume ou hibrido."],
        ["Go-to-market", "Funil de prospeccao por WhatsApp, Instagram, e-mail, indicacoes e parcerias."],
        ["Piloto fundador", "Plano de 90 dias para testar com operadores reais e coletar feedback comercial."],
    ]
    table = Table(
        [[p(cell, s["table_head"] if i == 0 else s["table_cell"]) for cell in row] for i, row in enumerate(rows)],
        colWidths=[4.3 * cm, 11.0 * cm],
        repeatRows=1,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                ("GRID", (0, 0), (-1, -1), 0.35, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return [
        p("5. Resultado esperado", s["h1"]),
        p(
            "Ao final da consultoria, o objetivo e transformar um MVP tecnologicamente pronto em uma solucao comercialmente validada, com proposta de valor clara, preco defensavel e estrategia realista de entrada no mercado agro brasileiro.",
            s["body"],
        ),
        table,
        Spacer(1, 0.5 * cm),
        p("Pedido objetivo ao UniCEUB", s["h2"]),
        p(
            "Estruturar um projeto aplicado de 60 a 90 dias com alunos e professores de Administracao, focado em validacao de mercado, pricing, funil comercial e plano de piloto fundador para o AtestoAero.",
            s["body"],
        ),
        p("Encaminhamento sugerido", s["h2"]),
        bullet("Definir professor, nucleo, disciplina ou grupo de consultoria que possa acolher o projeto.", s),
        bullet("Agendar uma segunda reuniao para demonstracao do MVP e alinhamento do escopo.", s),
        bullet("Construir um cronograma de entrevistas, analise e entrega executiva.", s),
    ]


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    s = styles()
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=2.0 * cm,
        rightMargin=2.0 * cm,
        topMargin=1.65 * cm,
        bottomMargin=1.65 * cm,
        title="Resumo executivo - AtestoAero",
        author="TECHDDM Inova",
    )
    story = []
    for i, section in enumerate([cover(s), problem_solution(s), model_page(s), request_page(s)]):
        if i:
            story.append(PageBreak())
        story.extend(section)
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(OUTPUT)


if __name__ == "__main__":
    build()
