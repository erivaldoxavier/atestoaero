from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "atestoaero-material-institucional.pdf"


GREEN = colors.HexColor("#047857")
INK = colors.HexColor("#0f172a")
MUTED = colors.HexColor("#475569")
LIGHT = colors.HexColor("#f8fafc")
LINE = colors.HexColor("#cbd5e1")
AMBER = colors.HexColor("#b45309")


def styles():
    base = getSampleStyleSheet()
    base.add(
        ParagraphStyle(
            name="CoverKicker",
            parent=base["Normal"],
            alignment=TA_CENTER,
            textColor=GREEN,
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            spaceAfter=8,
        )
    )
    base.add(
        ParagraphStyle(
            name="CoverTitle",
            parent=base["Title"],
            alignment=TA_CENTER,
            textColor=INK,
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=31,
            spaceAfter=10,
        )
    )
    base.add(
        ParagraphStyle(
            name="CoverSubtitle",
            parent=base["Normal"],
            alignment=TA_CENTER,
            textColor=MUTED,
            fontSize=12,
            leading=17,
            spaceAfter=18,
        )
    )
    base.add(
        ParagraphStyle(
            name="SectionTitle",
            parent=base["Heading1"],
            textColor=INK,
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            spaceBefore=8,
            spaceAfter=7,
        )
    )
    base.add(
        ParagraphStyle(
            name="SubTitle",
            parent=base["Heading2"],
            textColor=GREEN,
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            spaceBefore=5,
            spaceAfter=4,
        )
    )
    base.add(
        ParagraphStyle(
            name="Body",
            parent=base["Normal"],
            alignment=TA_LEFT,
            textColor=colors.HexColor("#334155"),
            fontSize=9,
            leading=12,
            spaceAfter=5,
        )
    )
    base.add(
        ParagraphStyle(
            name="Small",
            parent=base["Normal"],
            textColor=colors.HexColor("#64748b"),
            fontSize=7.5,
            leading=9.5,
        )
    )
    base.add(
        ParagraphStyle(
            name="Cell",
            parent=base["Normal"],
            textColor=colors.HexColor("#1e293b"),
            fontSize=8,
            leading=10,
        )
    )
    base.add(
        ParagraphStyle(
            name="CellBold",
            parent=base["Cell"],
            fontName="Helvetica-Bold",
        )
    )
    base.add(
        ParagraphStyle(
            name="Callout",
            parent=base["Normal"],
            textColor=colors.HexColor("#164e63"),
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
        )
    )
    return base


def p(text, style):
    return Paragraph(text, style)


def section(title, style):
    return p(title, style["SectionTitle"])


def bullet(items, style):
    rows = []
    for item in items:
        rows.append([p("-", style["CellBold"]), p(item, style["Body"])])
    table = Table(rows, colWidths=[8 * mm, 160 * mm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 1),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]
        )
    )
    return table


def info_table(rows, style, widths=(55 * mm, 112 * mm)):
    rendered = []
    for left, right in rows:
        rendered.append([p(left, style["CellBold"]), p(right, style["Cell"])])
    table = Table(rendered, colWidths=list(widths))
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                ("BACKGROUND", (0, 0), (0, -1), LIGHT),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def card_grid(cards, style):
    rows = []
    for index in range(0, len(cards), 2):
        row = []
        for title, body in cards[index : index + 2]:
            row.append([p(title, style["CellBold"]), Spacer(1, 2), p(body, style["Cell"])])
        while len(row) < 2:
            row.append("")
        rows.append(row)
    table = Table(rows, colWidths=[82 * mm, 82 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.5, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def callout(text, style, color=GREEN):
    table = Table([[p(text, style["Callout"])]], colWidths=[168 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, color),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#ecfeff")),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.setFont("Helvetica", 7)
    canvas.drawString(18 * mm, 10 * mm, "AtestoAero - Material institucional")
    canvas.drawRightString(192 * mm, 10 * mm, f"Pagina {doc.page}")
    canvas.restoreState()


def build_pdf():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    style = styles()
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        title="AtestoAero - Material Institucional",
        author="AtestoAero",
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    today = datetime.now().strftime("%d/%m/%Y")
    story = []

    story.extend(
        [
            Spacer(1, 20 * mm),
            p("MATERIAL INSTITUCIONAL", style["CoverKicker"]),
            p("AtestoAero", style["CoverTitle"]),
            p("Cartorio Digital da Deriva para aplicacoes agricolas com drones", style["CoverSubtitle"]),
            Spacer(1, 8 * mm),
            callout(
                "Um SaaS para transformar logs de pulverizacao com drones em atestados digitais auditaveis, "
                "verificaveis por QR Code e preparados para assinatura ICP-Brasil.",
                style,
            ),
            Spacer(1, 16 * mm),
            info_table(
                [
                    ("Foco inicial", "Pulverizacao de soja com drones DJI Agras T40/T50."),
                    ("Regiao piloto", "Cristalina-GO/DF, com possibilidade de expansao para operadores indicados."),
                    ("Demo publica", "https://atestoaero.tech"),
                    ("Publico-alvo", "Operadores, produtores, entidades setoriais, seguradoras e orgaos reguladores."),
                    ("Objetivo", "Validar um padrao privado, auditavel e verificavel de evidencias de deriva."),
                    ("Data", today),
                ],
                style,
            ),
            Spacer(1, 18 * mm),
            p(
                "Documento preparado para conversas institucionais com SINDAG, MAPA, ANAC, operadores e parceiros.",
                style["Small"],
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            section("1. Tese institucional", style),
            p(
                "A aplicacao agricola com drones cresce rapidamente, mas a rastreabilidade operacional ainda e fragmentada. "
                "O AtestoAero nasce para organizar evidencias de aplicacoes com drones e gerar um atestado digital com valor "
                "documental, tecnico e comercial.",
                style["Body"],
            ),
            p(
                "O produto nao substitui reguladores. Ele cria uma camada privada de evidencias padronizadas para apoiar "
                "operadores, produtores, entidades setoriais, fiscalizacoes, seguradoras e auditorias.",
                style["Body"],
            ),
            callout(
                "Mensagem curta: o AtestoAero transforma logs tecnicos dispersos em um dossie digital auditavel, "
                "verificavel e preparado para assinatura ICP-Brasil.",
                style,
            ),
            Spacer(1, 6),
            section("2. Problema de mercado", style),
            bullet(
                [
                    "Logs de voo e aplicacao ficam dispersos em formatos diferentes.",
                    "Dados meteorologicos, documentos e mapas raramente ficam conectados ao mesmo registro.",
                    "Em caso de contestacao, o operador precisa provar onde, quando, como e com quais condicoes aplicou.",
                    "Produtores e contratantes precisam de uma prova simples, consultavel e padronizada.",
                    "O setor precisa de evidencias organizadas para dialogar melhor com reguladores e seguradoras.",
                ],
                style,
            ),
            Spacer(1, 5),
            section("3. Solucao AtestoAero", style),
            card_grid(
                [
                    ("Upload de telemetria", "Importacao de CSV/TXT/KML exportado de controladores ou nuvem DJI."),
                    ("Mapa da operacao", "Trilha, ponto inicial/final, periodo, coordenadas e bounding box."),
                    ("Motor de conformidade", "Cruzamento com limites de bula e condicoes meteorologicas cadastradas."),
                    ("Atestado digital", "PDF com QR Code, hash dos dados, hash do PDF e evidencias da operacao."),
                    ("Portal publico", "Consulta sem login para produtor, contratante, fiscal ou auditor."),
                    ("Dossie institucional", "Tela e PDF com voo, documentos, hashes, auditoria e pacote regulatorio."),
                ],
                style,
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            section("4. Status atual do MVP", style),
            p(
                "O MVP ja foi testado localmente em fluxo completo: login, dashboard, upload, documentos, dossie, portal publico, "
                "PDF, backup, restore e auditoria.",
                style["Body"],
            ),
            info_table(
                [
                    ("Funcional", "Dashboard, upload, parser canonico, processamento, mapa, PDF, portal publico e documentos."),
                    ("Auditoria", "Hashes SHA-256, eventos encadeados e snapshot imutavel do payload canonico do atestado."),
                    ("Backup e restore", "PostgreSQL e MinIO testados em ambiente separado com validacao automatizada."),
                    ("Assinatura ICP-Brasil", "Adaptador BRy preparado; homologacao real em andamento."),
                    ("Bulas oficiais", "Estrutura pronta para AGROFIT/MAPA, com cadastro inicial manual e fonte auditavel."),
                ],
                style,
            ),
            Spacer(1, 8),
            section("5. Rastreabilidade MAPA 298/2021", style),
            p(
                "O sistema esta sendo estruturado para registrar os principais campos operacionais de rastreabilidade, aproximando "
                "o atestado de uma linguagem compreensivel para operadores, contratantes e orgaos publicos.",
                style["Body"],
            ),
            bullet(
                [
                    "Data e hora de inicio e fim.",
                    "Coordenadas geograficas e evidencia de mapa.",
                    "Cultura tratada, area, tipo de aplicacao, produto comercial e dose.",
                    "Altura de voo, dados meteorologicos, aeronave e tipo de ponta/bico.",
                    "Fonte da regra tecnica/bula, data de captura, URL e hash quando disponivel.",
                ],
                style,
            ),
            Spacer(1, 6),
            section("6. Cadeia de custodia", style),
            p(
                "O atestado so tem valor se for possivel demonstrar de onde vieram os dados, quando foram processados, "
                "qual arquivo original foi usado e se o documento final foi alterado. Por isso, o AtestoAero registra hashes "
                "do arquivo original, dos dados canonicos, do PDF, dos anexos e dos eventos de auditoria.",
                style["Body"],
            ),
            callout(
                "Evolucao importante do MVP: cada novo atestado guarda o payload canonico usado no hash. Assim, o documento "
                "continua verificavel mesmo se cadastros forem enriquecidos depois.",
                style,
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            section("7. Proposta de piloto institucional", style),
            p(
                "Propomos um piloto tecnico-institucional para avaliar o AtestoAero como ferramenta de apoio a rastreabilidade, "
                "conformidade e auditoria de aplicacoes agricolas com drones.",
                style["Body"],
            ),
            info_table(
                [
                    ("Operadores", "2 a 5 operadores voluntarios indicados por entidade parceira ou rede tecnica."),
                    ("Equipamentos", "DJI Agras T40/T50 ou modelos equivalentes com logs exportaveis."),
                    ("Cultura inicial", "Soja."),
                    ("Defensivos", "20 produtos prioritarios com fonte oficial e revisao manual."),
                    ("Entregas", "Atestados digitais, dossies, portal publico, JSON regulatorio e relatorio de aprendizados."),
                    ("Duracao sugerida", "4 a 8 semanas para primeira validacao com dados reais."),
                ],
                style,
            ),
            Spacer(1, 8),
            section("8. Beneficios esperados", style),
            card_grid(
                [
                    ("Operadores", "Diferenciacao comercial, prova objetiva da operacao e melhor organizacao documental."),
                    ("Produtores", "Transparencia, consulta por QR Code e historico consolidado de aplicacoes."),
                    ("Entidades setoriais", "Padronizacao progressiva, boas praticas e base tecnica para dialogo institucional."),
                    ("Reguladores", "Modelo auditavel de evidencias digitais e reducao de assimetria de informacao."),
                ],
                style,
            ),
            Spacer(1, 8),
            section("9. Demonstracao recomendada", style),
            bullet(
                [
                    "Apresentar o problema e a tese do Cartorio Digital da Deriva.",
                    "Abrir dashboard, detalhe do voo, mapa e documentos do operador.",
                    "Mostrar PDF do atestado e QR Code.",
                    "Abrir o portal publico sem login.",
                    "Abrir o dossie institucional e destacar hashes, auditoria e pacote regulatorio.",
                    "Encerrar com proposta de piloto e perguntas sobre campos essenciais.",
                ],
                style,
            ),
            PageBreak(),
        ]
    )

    story.extend(
        [
            section("10. Pendencias honestas", style),
            p(
                "A apresentacao deve ser transparente. O produto esta em MVP avancado, mas ainda existem etapas antes de uso publico "
                "com pretensao juridica plena.",
                style["Body"],
            ),
            info_table(
                [
                    ("ICP-Brasil", "Concluir homologacao BRy/Soluti e testar assinatura PAdES real."),
                    ("Ambiente publico", "Publicado em https://atestoaero.tech com HTTPS, QR Code e portal publico."),
                    ("Bulas oficiais", "Cadastrar defensivos prioritarios a partir de AGROFIT/MAPA com fonte, data e hash."),
                    ("Logs reais", "Validar arquivos reais de operadores e fluxos de exportacao DJI."),
                    ("Governanca", "Formalizar politicas de uso, privacidade, retencao e responsabilidade tecnica."),
                ],
                style,
            ),
            Spacer(1, 8),
            section("11. Pedido institucional", style),
            p(
                "Nesta fase, o AtestoAero nao solicita exclusividade, chancela regulatoria imediata ou investimento obrigatorio. "
                "O pedido inicial e de aproximacao tecnica, avaliacao do MVP e construcao conjunta de um piloto.",
                style["Body"],
            ),
            bullet(
                [
                    "Avaliar a aderencia da proposta ao setor.",
                    "Indicar operadores para piloto.",
                    "Revisar campos essenciais do atestado.",
                    "Apoiar agenda de demonstracao institucional.",
                    "Contribuir para um padrao setorial de evidencias digitais.",
                ],
                style,
            ),
            Spacer(1, 12),
            callout(
                "Fechamento sugerido: iniciar pequeno, com operadores reais e evidencias reais, para construir um padrao brasileiro "
                "de rastreabilidade digital para aplicacoes agricolas com drones.",
                style,
                color=AMBER,
            ),
            Spacer(1, 18),
            p("Contato sugerido: Erivaldo Xavier - AtestoAero", style["Small"]),
            p("Demo publica: https://atestoaero.tech", style["Small"]),
        ]
    )

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build_pdf()
    print(OUTPUT)
