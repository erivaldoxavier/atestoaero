from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "atestoaero-kit-ceub-administracao.pdf"


BRAND_GREEN = colors.HexColor("#0F6B4C")
BRAND_BLUE = colors.HexColor("#1D4E89")
INK = colors.HexColor("#17202A")
MUTED = colors.HexColor("#5E6B75")
LIGHT = colors.HexColor("#EFF6F2")
LINE = colors.HexColor("#C9D7CF")


class Rule(Flowable):
    def __init__(self, color=LINE, width=1):
        super().__init__()
        self.color = color
        self.width = width

    def wrap(self, avail_width, avail_height):
        self.width_available = avail_width
        return avail_width, 0.25 * cm

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.width)
        self.canv.line(0, 0.12 * cm, self.width_available, 0.12 * cm)


def make_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=30,
            textColor=BRAND_GREEN,
            alignment=TA_LEFT,
            spaceAfter=10,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=13,
            leading=18,
            textColor=INK,
            spaceAfter=12,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=21,
            textColor=BRAND_GREEN,
            spaceBefore=6,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=16,
            textColor=BRAND_BLUE,
            spaceBefore=7,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10.2,
            leading=14.5,
            textColor=INK,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.4,
            leading=11.4,
            textColor=MUTED,
            spaceAfter=4,
        ),
        "quote": ParagraphStyle(
            "quote",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=BRAND_GREEN,
            alignment=TA_CENTER,
            backColor=LIGHT,
            borderColor=LINE,
            borderWidth=0.7,
            borderPadding=9,
            spaceBefore=8,
            spaceAfter=10,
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
        "table_head": ParagraphStyle(
            "table_head",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8.8,
            leading=11,
            textColor=colors.white,
        ),
        "table_cell": ParagraphStyle(
            "table_cell",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=11.2,
            textColor=INK,
        ),
    }


def p(text, style):
    return Paragraph(text, style)


def bullet(text, styles):
    return p(f"- {text}", styles["body"])


def qr_drawing(value, size=3.0 * cm):
    qr = QrCodeWidget(value)
    bounds = qr.getBounds()
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    drawing = Drawing(size, size, transform=[size / width, 0, 0, size / height, 0, 0])
    drawing.add(qr)
    return drawing


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(doc.leftMargin, A4[1] - 1.2 * cm, A4[0] - doc.rightMargin, A4[1] - 1.2 * cm)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.setFillColor(BRAND_GREEN)
    canvas.drawString(doc.leftMargin, A4[1] - 0.9 * cm, "AtestoAero")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(A4[0] - doc.rightMargin, A4[1] - 0.9 * cm, "Kit CEUB Administracao")
    canvas.setStrokeColor(LINE)
    canvas.line(doc.leftMargin, 1.35 * cm, A4[0] - doc.rightMargin, 1.35 * cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, 0.95 * cm, "https://atestoaero.tech | xxavier17@gmail.com | (61) 99808-1361")
    canvas.drawRightString(A4[0] - doc.rightMargin, 0.95 * cm, f"Pagina {doc.page}")
    canvas.restoreState()


def cover(styles):
    data = [
        [
            [
                p("AtestoAero", styles["title"]),
                p("Kit institucional para reuniao com CEUB Administracao", styles["subtitle"]),
                p("Voce ja faz a aplicacao. O AtestoAero transforma essa aplicacao em prova.", styles["quote"]),
                p(
                    "SaaS brasileiro para rastreabilidade regulatoria de pulverizacao agricola com drones, reunindo telemetria, clima, mapa, bula, documentos, hashes, auditoria, QR code, portal publico e assinatura digital em um Dossie Regulatorio do Voo.",
                    styles["body"],
                ),
                Spacer(1, 0.2 * cm),
                p("<b>Empresa:</b> TEC DDM | <b>Fundador:</b> Erivaldo Xavier Duarte", styles["body"]),
                p("<b>Demo:</b> https://atestoaero.tech", styles["body"]),
                p("<b>Consulta publica:</b> https://atestoaero.tech/consulta/", styles["body"]),
            ],
            [
                p("<b>Acesse a demo</b>", styles["center"]),
                qr_drawing("https://atestoaero.tech", 3.6 * cm),
                Spacer(1, 0.15 * cm),
                p("QR code para abrir a demo publica.", styles["center"]),
            ],
        ]
    ]
    table = Table(data, colWidths=[11.1 * cm, 4.2 * cm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.7, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 14),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    return [Spacer(1, 1.3 * cm), table, Spacer(1, 1.0 * cm), p("Material para apresentacao impressa - Agosto de 2026", styles["small"])]


def problem_solution(styles):
    return [
        p("1. Problema e oportunidade", styles["h1"]),
        p(
            "A pulverizacao agricola com drones cresce rapidamente, mas a comprovacao regulatoria ainda costuma ficar dispersa em planilhas, prints, PDFs manuais, arquivos de telemetria, mensagens e documentos soltos.",
            styles["body"],
        ),
        p(
            "Quando surge fiscalizacao, demanda de cooperativa, exigencia de seguradora, duvida do produtor ou conflito por deriva, o operador precisa provar com rapidez: quando aplicou, onde aplicou, qual cultura e area foram tratadas, qual produto e dose foram usados, quais eram as condicoes meteorologicas, qual aeronave participou, se os documentos estavam validos e se o relatorio permaneceu integro.",
            styles["body"],
        ),
        p("2. Solucao proposta", styles["h1"]),
        p(
            "O AtestoAero transforma cada operacao em um Dossie Regulatorio do Voo. A plataforma organiza dados operacionais, evidencias documentais e registros criptograficos em uma experiencia verificavel por QR code.",
            styles["body"],
        ),
        Rule(),
        p("O dossie reune:", styles["h2"]),
        bullet("mapa e trilha do voo;", styles),
        bullet("telemetria, clima, produto, dose, altura e bico;", styles),
        bullet("matriz regulatoria MAPA, ANAC, DECEA, ANATEL, AGROFIT, ICP-Brasil e LGPD;", styles),
        bullet("documentos do operador e da aeronave;", styles),
        bullet("PDF, QR code, portal publico, hashes SHA-256 e auditoria;", styles),
        bullet("pacote regulatorio ZIP para auditoria e apresentacao.", styles),
    ]


def mvp_page(styles):
    rows = [
        ["Camada", "Status do MVP"],
        ["Produto", "Dashboard, upload, documentos, dossie, consulta publica e PDF."],
        ["Dados", "Telemetria TXT/CSV/KML e modelo canonico preparado para DJI Agras."],
        ["Conformidade", "Matriz regulatoria com Portaria MAPA 298/2021, ANAC, DECEA, ANATEL, AGROFIT, ICP-Brasil e LGPD."],
        ["Prova digital", "QR code, portal publico, hashes, trilha de auditoria e pacote ZIP."],
        ["Infraestrutura", "Deploy em VPS com Docker, PostgreSQL, MinIO, Caddy/HTTPS, backup e restore."],
        ["Proximo marco", "Assinatura PAdES/ICP-Brasil real com certificadora parceira e piloto com dados reais."],
    ]
    table_data = [[p(cell, styles["table_head"] if i == 0 else styles["table_cell"]) for cell in row] for i, row in enumerate(rows)]
    table = Table(table_data, colWidths=[3.6 * cm, 11.8 * cm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("GRID", (0, 0), (-1, -1), 0.35, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FBFDFB")),
            ]
        )
    )
    return [
        p("3. MVP atual", styles["h1"]),
        p(
            "O produto ja esta online em ambiente demonstrativo e permite apresentar uma jornada completa: upload, processamento, regularidade documental, dossie, PDF, consulta publica e evidencias de auditoria.",
            styles["body"],
        ),
        table,
        Spacer(1, 0.35 * cm),
        p(
            "Importante: o AtestoAero nao substitui licencas, autorizacoes ou responsabilidade tecnica. Ele organiza evidencias para facilitar verificacao, auditoria, confianca comercial e tomada de decisao.",
            styles["small"],
        ),
    ]


def partnership_page(styles):
    rows = [
        ["Formato", "Como o CEUB pode participar"],
        ["Projeto aplicado", "Turma ou grupo trabalhando em validacao comercial, mercado e canais."],
        ["Pesquisa de campo", "Entrevistas com operadores, produtores, cooperativas, revendas e entidades setoriais."],
        ["Modelo de negocio", "Refino de proposta de valor, ICP, pricing, estrategia de prospeccao e piloto fundador."],
        ["Estudo de caso", "Caso real de startup brasiliense em SaaS, agro, GovTech regulatoria e inovacao."],
    ]
    table_data = [[p(cell, styles["table_head"] if i == 0 else styles["table_cell"]) for cell in row] for i, row in enumerate(rows)]
    table = Table(table_data, colWidths=[4.0 * cm, 11.4 * cm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_BLUE),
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
        p("4. Proposta de parceria academica", styles["h1"]),
        p(
            "Propor uma cooperacao de 60 a 90 dias com o curso de Administracao para transformar o MVP em um caso pratico de validacao de mercado, empreendedorismo e estrategia comercial.",
            styles["body"],
        ),
        table,
        Spacer(1, 0.25 * cm),
        p("Entregaveis esperados", styles["h2"]),
        bullet("mapa de stakeholders e concorrentes;", styles),
        bullet("entrevistas e analise de objeções;", styles),
        bullet("perfil ideal de cliente inicial;", styles),
        bullet("proposta de precificacao;", styles),
        bullet("plano piloto de 90 dias;", styles),
        bullet("pitch final e recomendacoes comerciais.", styles),
    ]


def plan_page(styles):
    rows = [
        ["Periodo", "Atividades", "Entregaveis"],
        ["Dias 1 a 30", "Alinhamento do desafio, demonstracao do MVP, definicao de hipoteses e roteiro de entrevistas.", "Hipoteses comerciais, segmentos priorizados e roteiro de entrevistas."],
        ["Dias 31 a 60", "Entrevistas, analise de objeções, validacao da mensagem e estudo de concorrentes.", "Relatorio de mercado, ICP, dores priorizadas e proposta preliminar de pricing."],
        ["Dias 61 a 90", "Consolidacao dos resultados, proposta de piloto fundador e revisao do pitch.", "Plano comercial, pitch executivo e recomendacoes para entrada no mercado."],
    ]
    table_data = [[p(cell, styles["table_head"] if i == 0 else styles["table_cell"]) for cell in row] for i, row in enumerate(rows)]
    table = Table(table_data, colWidths=[2.7 * cm, 6.3 * cm, 6.4 * cm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                ("GRID", (0, 0), (-1, -1), 0.35, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return [
        p("5. Plano de 90 dias", styles["h1"]),
        table,
        Spacer(1, 0.35 * cm),
        p("Indicadores de sucesso", styles["h2"]),
        bullet("numero de entrevistas realizadas;", styles),
        bullet("clareza do perfil ideal do cliente inicial;", styles),
        bullet("evidencia de disposicao a pagar;", styles),
        bullet("lista de parceiros potenciais para piloto;", styles),
        bullet("recomendacao objetiva de precificacao e canal de entrada.", styles),
    ]


def meeting_page(styles):
    return [
        p("6. Roteiro para a conversa", styles["h1"]),
        p("Abertura - 2 min: apresentar TEC DDM, AtestoAero e objetivo da reuniao.", styles["body"]),
        p("Problema - 5 min: mostrar a fragilidade da comprovacao regulatoria atual.", styles["body"]),
        p("Solucao - 6 min: explicar o Dossie Regulatorio do Voo e a prova por QR code.", styles["body"]),
        p("Demo - 8 a 10 min: abrir o site, o dossie, matriz regulatoria, PDF e consulta publica.", styles["body"]),
        p("Mercado - 5 min: operadores, produtores, cooperativas, seguradoras, revendas e entidades setoriais.", styles["body"]),
        p("Proposta CEUB - 8 min: projeto aplicado de Administracao para mercado, pricing e piloto.", styles["body"]),
        p("Fechamento - 3 min: combinar proximo passo, professor responsavel e calendario.", styles["body"]),
        Rule(),
        p("Perguntas para fazer ao CEUB", styles["h2"]),
        bullet("Qual disciplina ou nucleo poderia acolher esse projeto?", styles),
        bullet("Ha empresa junior, extensao ou laboratorio de inovacao que possa participar?", styles),
        bullet("Quais entregaveis academicos fariam mais sentido para a faculdade?", styles),
        bullet("Quem mais dentro do CEUB deveria conhecer o projeto?", styles),
        Spacer(1, 0.25 * cm),
        p("Fala curta de abertura", styles["h2"]),
        p(
            "Meu nome e Erivaldo Xavier Duarte, sou fundador da TEC DDM e estamos desenvolvendo o AtestoAero, um SaaS brasiliense para rastreabilidade regulatoria de pulverizacao agricola com drones. Estamos buscando uma parceria com o CEUB para transformar esse MVP em um caso aplicado de validacao de mercado, modelo de negocio e estrategia comercial.",
            styles["body"],
        ),
    ]


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    styles = make_styles()
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=2.0 * cm,
        rightMargin=2.0 * cm,
        topMargin=1.65 * cm,
        bottomMargin=1.65 * cm,
        title="AtestoAero - Kit CEUB Administracao",
        author="TEC DDM",
    )
    story = []
    sections = [
        cover(styles),
        problem_solution(styles),
        mvp_page(styles),
        partnership_page(styles),
        plan_page(styles),
        meeting_page(styles),
    ]
    for index, section in enumerate(sections):
        if index:
            story.append(PageBreak())
        story.extend(section)
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(OUTPUT)


if __name__ == "__main__":
    build()
