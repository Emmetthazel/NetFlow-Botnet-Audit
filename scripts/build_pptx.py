"""Présentation orale de l'audit ALPHANET. Les chiffres viennent du rapport et des JSON."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Presentation_Projet5_ALPHANET.pptx"
EMSI = Path(
    r"C:\Users\abdelkhalek\.cursor\projects\c-Users-abdelkhalek-Desktop-Audit\assets"
    r"\emsi_logo-9c98c0ac-48d5-4f7a-a7ae-4f71afbae6d0.png"
)
HONORIS = Path(
    r"C:\Users\abdelkhalek\.cursor\projects\c-Users-abdelkhalek-Desktop-Audit\assets"
    r"\honoris_logo-eaa98dca-5683-40ea-b7d5-bc93a253e53b.png"
)
FIGURES = ROOT / "results" / "figures"

GREEN = RGBColor(0x00, 0x80, 0x30)
GREEN_DEEP = RGBColor(0x0B, 0x4F, 0x22)
BURG = RGBColor(0x68, 0x10, 0x20)
INK = RGBColor(0x1A, 0x1C, 0x1A)
MUTED = RGBColor(0x5C, 0x63, 0x5E)
CREAM = RGBColor(0xF6, 0xF4, 0xEF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xDD, 0xD9, 0xD0)
SOFT_GREEN = RGBColor(0xE6, 0xF2, 0xE9)
SOFT_BURG = RGBColor(0xF7, 0xEC, 0xEE)
SOFT_SAND = RGBColor(0xF3, 0xF0, 0xE8)
TITLE = "Cambria"
BODY = "Calibri"

W = 13.333
H = 7.5


def rgb(color):
    return f"{color[0]:02X}{color[1]:02X}{color[2]:02X}"


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    return shape


def rrect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.adjustments[0] = 0.08
    return shape


def R(text, size=16, bold=False, color=INK, font=BODY, italic=False):
    return {
        "text": text,
        "size": size,
        "bold": bold,
        "color": color,
        "font": font,
        "italic": italic,
    }


def P(*runs, align=None, before=0, after=0, spacing=1.0):
    return {
        "runs": runs,
        "align": align,
        "before": before,
        "after": after,
        "spacing": spacing,
    }


def add_text(slide, x, y, w, h, paragraphs, anchor="t"):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    frame.margin_left = Inches(0.06)
    frame.margin_right = Inches(0.06)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    frame._txBody.bodyPr.set("anchor", anchor)
    for index, paragraph in enumerate(paragraphs):
        block = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        block.alignment = paragraph["align"] or PP_ALIGN.LEFT
        block.space_before = Pt(paragraph["before"])
        block.space_after = Pt(paragraph["after"])
        block.line_spacing = paragraph["spacing"]
        for item in paragraph["runs"]:
            run = block.add_run()
            run.text = item["text"]
            run.font.size = Pt(item["size"])
            run.font.bold = item["bold"]
            run.font.italic = item["italic"]
            run.font.color.rgb = item["color"]
            run.font.name = item["font"]
    return shape


def note(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def paint(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def new_slide(prs, title):
    slide = blank(prs)
    paint(slide, CREAM)
    rect(slide, 0, 0, 0.08, H, GREEN)
    add_text(
        slide,
        0.32,
        0.16,
        12.5,
        0.52,
        [P(R(title, 26, True, INK, TITLE))],
    )
    rect(slide, 0.42, 0.74, 1.2, 0.03, GREEN)
    return slide


def footer(slide, index, total):
    rect(slide, 0.42, 7.16, 12.5, 0.01, LINE)
    add_text(
        slide,
        0.36,
        7.18,
        8.4,
        0.28,
        [P(R("ALPHANET    ·    Sujet 5    ·    CIRR G6", 11, False, MUTED))],
    )
    add_text(
        slide,
        10.4,
        7.18,
        2.5,
        0.28,
        [P(R(f"{index}   /   {total}", 11, False, MUTED), align=PP_ALIGN.RIGHT)],
    )


def set_cell(cell, text, size, bold, color, fill, align=PP_ALIGN.CENTER):
    cell.text = ""
    cell.fill.solid()
    cell.fill.fore_color.rgb = fill
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.06)
    cell.margin_right = Inches(0.06)
    cell.margin_top = Inches(0.04)
    cell.margin_bottom = Inches(0.04)
    paragraph = cell.text_frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = BODY
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        ln = tcPr.find(qn(f"a:{edge}"))
        if ln is not None:
            tcPr.remove(ln)
        node = tcPr.makeelement(qn(f"a:{edge}"), {"w": str(int(Pt(0.6))), "cap": "flat", "cmpd": "sng"})
        solid = node.makeelement(qn("a:solidFill"), {})
        srgb = solid.makeelement(qn("a:srgbClr"), {"val": "E4E0D6"})
        solid.append(srgb)
        node.append(solid)
        tcPr.append(node)


def add_table(slide, x, y, w, h, rows, col_widths, header=True, font=14):
    table_shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    table = table_shape.table
    for index, width in enumerate(col_widths):
        table.columns[index].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if header and r == 0:
                set_cell(table.cell(r, c), value, font, True, WHITE, GREEN)
            else:
                fill = WHITE if r % 2 else SOFT_SAND
                weight = c == 0
                set_cell(
                    table.cell(r, c),
                    value,
                    font,
                    weight,
                    INK,
                    fill,
                    PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER,
                )
    return table_shape


def cover(prs):
    slide = blank(prs)
    paint(slide, CREAM)
    rect(slide, 0, 0, 0.08, H, GREEN)
    slide.shapes.add_picture(str(EMSI), Inches(0.42), Inches(0.28), Inches(7.15), Inches(1.56))
    slide.shapes.add_picture(str(HONORIS), Inches(9.85), Inches(0.48), Inches(2.95), Inches(1.14))
    rect(slide, 0.42, 2.08, 12.45, 0.015, GREEN)
    rect(slide, 0.42, 2.12, 12.45, 0.008, BURG)
    add_text(
        slide,
        0.4,
        2.4,
        12.4,
        1.7,
        [
            P(R("Audit d'un dispositif", 40, True, INK, TITLE), after=0),
            P(R("de détection de botnets", 40, True, INK, TITLE), before=2),
        ],
    )
    add_text(
        slide,
        0.42,
        4.25,
        12.2,
        0.85,
        [
            P(R("ENTREPRISE AUDITÉE", 12, True, MUTED, BODY), after=2),
            P(R("ALPHANET", 26, True, GREEN_DEEP, TITLE)),
        ],
    )
    add_text(
        slide,
        0.42,
        5.2,
        12.2,
        0.4,
        [P(R("Identifier un hôte compromis et son serveur de commande, à partir du seul NetFlow.", 16, False, MUTED))],
    )
    labels = [("Sujet 5", GREEN), ("CIRR", GREEN_DEEP), ("Groupe 6", BURG)]
    x = 0.42
    for label, color in labels:
        rrect(slide, x, 5.78, 1.7, 0.4, color)
        add_text(
            slide,
            x,
            5.78,
            1.7,
            0.4,
            [P(R(label, 14, True, WHITE), align=PP_ALIGN.CENTER)],
            anchor="ctr",
        )
        x += 1.88
    rect(slide, 0, 6.55, W, 0.95, GREEN_DEEP)
    add_text(
        slide,
        0.42,
        6.62,
        8.2,
        0.75,
        [
            P(R("Binôme 1", 11, False, RGBColor(0xC9, 0xE6, 0xD0)), after=1),
            P(R("AIT-IDIR Abdelkhalek    ·    BOULAHBACH Zineb", 16, True, WHITE)),
        ],
    )
    add_text(
        slide,
        9.3,
        6.72,
        3.6,
        0.55,
        [P(R("Décembre 2026", 16, True, WHITE), align=PP_ALIGN.RIGHT)],
        anchor="ctr",
    )
    note(
        slide,
        "Se présenter, annoncer le binôme et la question : ALPHANET peut-il, avec du NetFlow, "
        "désigner un hôte compromis et le serveur qui le commande ?",
    )


def question(prs):
    slide = new_slide(prs, "La question, et la réponse")
    rrect(slide, 0.38, 0.98, 12.55, 1.05, WHITE)
    rect(slide, 0.38, 0.98, 0.08, 1.05, GREEN)
    add_text(
        slide,
        0.6,
        1.08,
        12.1,
        0.85,
        [
            P(
                R(
                    "Le dispositif peut-il identifier un hôte compromis qui communique avec une infrastructure de commande et de contrôle ?",
                    18,
                    False,
                    INK,
                ),
                after=4,
            ),
            P(R("Visibilité testée : flux NetFlow bidirectionnels. Le contenu des paquets n'est pas lu.", 14, False, MUTED)),
        ],
    )
    cards = [
        (SOFT_GREEN, GREEN_DEEP, "Hôte", "7  /  8", "Rappel  87,5 %", "Précision  4,83 %", "F1  9,15 %"),
        (SOFT_BURG, BURG, "Canal C2", "3  /  35", "Rappel  8,57 %", "Précision  0,30 %", "F1  0,57 %"),
        (GREEN_DEEP, WHITE, "Avis", "Partiel", "sur l'hôte", "Insuffisant", "sur le C2"),
    ]
    x = 0.38
    for fill, accent, kicker, big, a, b, c in cards:
        rrect(slide, x, 2.22, 4.05, 3.15, fill)
        add_text(
            slide,
            x + 0.15,
            2.35,
            3.7,
            2.85,
            [
                P(R(kicker.upper(), 13, True, accent if fill != GREEN_DEEP else RGBColor(0xC9, 0xE6, 0xD0)), after=6),
                P(R(big, 32, True, accent if fill != GREEN_DEEP else WHITE, TITLE), after=8),
                P(R(a, 16, False, INK if fill != GREEN_DEEP else WHITE), after=2),
                P(R(b, 16, False, INK if fill != GREEN_DEEP else WHITE), after=2),
                P(R(c, 16, True if fill == GREEN_DEEP else False, INK if fill != GREEN_DEEP else WHITE)),
            ],
        )
        x += 4.22
    add_text(
        slide,
        0.38,
        5.52,
        12.55,
        1.4,
        [
            P(
                R(
                    "Ces 7 sur 8 sont des observations hôte-scénario, pas huit machines. Les adresses infectées sont trois : 147.32.84.165, 147.32.84.191 et 147.32.84.192.",
                    15,
                    False,
                    INK,
                ),
                after=4,
            ),
            P(
                R(
                    "L'exactitude, 95 % au niveau hôte et 99 % au niveau canal, vient de l'immense classe saine. Elle ne répond pas à la question.",
                    15,
                    False,
                    MUTED,
                )
            ),
        ],
    )
    note(
        slide,
        "Donner la réponse tout de suite. Insister sur la différence entre rappel d'hôte, qui est élevé, "
        "et précision, qui rend la file inexploitable. Dire explicitement : trois adresses, pas huit machines. "
        "Si on vous cite l'exactitude de 95 %, répondre qu'elle est portée par 2 748 vrais négatifs.",
    )


def perimeter(prs):
    slide = new_slide(prs, "Quatre familles, une seule visibilité")
    add_text(
        slide,
        0.38,
        0.92,
        12.5,
        0.7,
        [
            P(
                R(
                    "Le préfixe 147.32.0.0/16 tient le rôle du réseau d'ALPHANET. Quatre scénarios CTU-13 sur treize, un par famille.",
                    16,
                    False,
                    MUTED,
                )
            )
        ],
    )
    rows = [
        ["Scénario", "Malware", "Ce que la capture contient", "Flux", "Part botnet"],
        ["1", "Neris", "IRC, spam, click-fraud", "2 121 527", "1,91 %"],
        ["5", "Virut", "HTTP, spam, tentatives courtes", "129 832", "0,69 %"],
        ["11", "Rbot", "Deux flux IRC et un flood ICMP", "107 251", "7,61 %"],
        ["12", "NSIS.ay", "Écoute pair-à-pair en UDP", "325 471", "0,67 %"],
    ]
    add_table(
        slide,
        0.38,
        1.7,
        12.55,
        2.7,
        rows,
        [1.7, 1.8, 5.15, 2.05, 1.85],
        font=15,
    )
    points = [
        ("Le botnet est mince", "Sauf quand Rbot inonde une cible, classer les hôtes par volume ne met pas le bot en tête."),
        ("NetFlow seul", "Pas de rejeu PCAP, pas de Suricata. L'audit dit ce que les flux permettent, pas ce qu'un IDS applicatif ferait."),
        ("Source publique", "Stratosphere, CTU-13, licence CC-BY. García, Grill, Stiborek et Zunino."),
    ]
    x = 0.38
    for title, body in points:
        rrect(slide, x, 4.65, 4.05, 2.2, WHITE)
        add_text(
            slide,
            x + 0.12,
            4.78,
            3.8,
            1.95,
            [
                P(R(title, 16, True, GREEN_DEEP), after=6),
                P(R(body, 14, False, INK)),
            ],
        )
        x += 4.22
    note(
        slide,
        "Les quatre captures sont Neris, Virut, Rbot et NSIS.ay. Dire que 7,61 % de botnet sur Rbot "
        "est presque entièrement le flood ICMP, pas le canal de commande. Les PCAP n'ont pas été rejoués.",
    )


def method(prs):
    slide = new_slide(prs, "Vérité terrain et unités de mesure")
    rrect(slide, 0.38, 0.98, 6.2, 5.85, WHITE)
    rrect(slide, 6.75, 0.98, 6.18, 5.85, WHITE)
    rect(slide, 0.38, 0.98, 6.2, 0.08, GREEN)
    rect(slide, 6.75, 0.98, 6.18, 0.08, BURG)
    add_text(
        slide,
        0.52,
        1.2,
        5.9,
        5.4,
        [
            P(R("Comment un cas est jugé positif", 18, True, GREEN_DEEP, TITLE), after=10),
            P(R("Hôte infecté", 15, True, INK), after=2),
            P(R("Adresse interne présente dans un flux From-Botnet.", 15), after=8),
            P(R("Canal C2", 15, True, INK), after=2),
            P(R("Ce même flux porte la marque -CC des auteurs du dataset.", 15), after=8),
            P(R("To-Botnet", 15, True, INK), after=2),
            P(R("Machine extérieure qui parle vers le botnet. Ce n'est pas un hôte infecté.", 15), after=8),
            P(R("Les règles", 15, True, INK), after=2),
            P(R("Elles ne lisent jamais le label. Le label ne sert qu'à compter, ensuite, les réussites et les ratés.", 15), after=8),
            P(R("Déduplication", 15, True, INK), after=2),
            P(R("Une adresse compte une fois dans un scénario. La même adresse, dans une autre capture, compte une nouvelle observation.", 15)),
        ],
    )
    add_text(
        slide,
        6.9,
        1.2,
        5.85,
        5.4,
        [
            P(R("Ce que les totaux additionnent", 18, True, BURG, TITLE), after=10),
            P(R("7 / 8 n'est pas huit machines", 15, True, INK), after=2),
            P(R("Trois adresses : 147.32.84.165, .191 et .192. L'adresse .165 revient dans les quatre captures.", 15), after=8),
            P(R("Le seul manque", 15, True, INK), after=2),
            P(R("147.32.84.192 dans Rbot. La même adresse est vue dans NSIS.ay.", 15), after=8),
            P(R("Deux façons de compter le C2", 15, True, INK), after=2),
            P(R("Le couple (hôte, destination) et l'adresse de destination seule donnent les mêmes vrais positifs, faux positifs et faux négatifs : 3, 1\u00a0007 et 32.", 15), after=8),
            P(R("Ce qui change", 15, True, INK), after=2),
            P(R("Les vrais négatifs : 183\u00a0375 couples, 153\u00a0930 adresses. La spécificité change. Le constat de détection, non.", 15)),
        ],
    )
    note(
        slide,
        "Si on demande pourquoi 7 et non 3 : parce que les scénarios ne sont pas fusionnés. "
        "147.32.84.165 est une observation dans chaque capture. "
        "Préciser que P2P et ICMP ne sont pas des identifications de serveur.",
    )


def rules(prs):
    slide = new_slide(prs, "Cinq règles, deux rôles")
    items = [
        (GREEN, "Beacon", "Nomme un C2", "Sortie TCP ou UDP, 6 à 2 000 flux, coefficient de variation ≤ 0,40, intervalle médian de 5 à 900 s. DNS, web, mail, SSH et BitTorrent sont exclus."),
        (GREEN, "Canal dédié", "Nomme un C2", "Une seule machine interne parle à la destination. Port web : au moins 30 flux et 300 s. Autre port : au moins 6 flux et 60 s."),
        (BURG, "Pair-à-pair", "Hôte seulement", "UDP entrant sur un port local supérieur à 1024, de 30 à 2 000 pairs, et au moins 15 destinations UDP sortantes. Le port est signalé, pas le serveur."),
        (BURG, "Flood ICMP", "Attaque, pas un C2", "Au moins 80 flux ICMP vers la même cible. La règle qualifie l'inondation. Elle ne désigne pas le serveur de commande."),
        (MUTED, "Scan", "Aucun infecté", "Au moins 40 destinations sur le même port, avec au plus 3 paquets par flux en moyenne. Cette règle ne retrouve aucun hôte infecté."),
    ]
    y = 0.96
    for color, name, tag, body in items:
        rrect(slide, 0.38, y, 12.55, 1.08, WHITE)
        rect(slide, 0.38, y, 0.08, 1.08, color)
        add_text(slide, 0.55, y + 0.08, 3.3, 0.9, [P(R(name, 18, True, INK, TITLE), after=2), P(R(tag, 13, True, color))], anchor="ctr")
        add_text(slide, 3.9, y + 0.12, 8.8, 0.84, [P(R(body, 14, False, INK))], anchor="ctr")
        y += 1.16
    note(
        slide,
        "Bien séparer les deux rôles. Beacon et canal dédié sont les seules règles dont une alerte compte "
        "comme un serveur C2 nommé. Le pair-à-pair et le flood peuvent trouver l'hôte sans dire où est le C2.",
    )


def host_results(prs):
    slide = new_slide(prs, "L'hôte est souvent vu, rarement prioritaire")
    metrics = [
        ("7", "vrais positifs", "sur 8 observations", SOFT_GREEN, GREEN_DEEP),
        ("138", "faux positifs", "61, 24, 14 et 39", SOFT_BURG, BURG),
        ("1", "faux négatif", "147.32.84.192, Rbot", SOFT_SAND, INK),
        ("9,15 %", "F1 hôte", "précision 4,83 %", WHITE, GREEN_DEEP),
    ]
    y = 0.98
    for big, label, detail, fill, color in metrics:
        rrect(slide, 0.38, y, 4.55, 1.35, fill)
        add_text(
            slide,
            0.5,
            y + 0.08,
            4.3,
            1.18,
            [
                P(R(big, 26, True, color, TITLE), after=0),
                P(R(label, 14, True, INK), after=0),
                P(R(detail, 13, False, MUTED)),
            ],
            anchor="ctr",
        )
        y += 1.45
    slide.shapes.add_picture(str(FIGURES / "host_metrics.png"), Inches(5.15), Inches(0.95), Inches(7.75), Inches(4.28))
    add_text(
        slide,
        5.15,
        5.3,
        7.75,
        1.6,
        [
            P(R("Rappel 87,5 %. Spécificité 95,22 %. Exactitude 95,20 %.", 14, True, INK), after=4),
            P(R("L'exactitude est haute parce que 2 748 hôtes sains ne sont pas alertés. Aucun infecté n'est le premier poste du réseau : Neris est 4e sur 1 074, Virut 16e sur 591.", 14, False, MUTED)),
        ],
    )
    note(
        slide,
        "Lire le graphique : le rappel est haut, la précision et le F1 restent bas. "
        "Le seul faux négatif est 147.32.84.192 dans Rbot, une machine qui ne flood pas. "
        "Ne pas laisser l'exactitude de 95 % devenir la conclusion.",
    )


def c2_results(prs):
    slide = new_slide(prs, "Trois canaux C2 nommés sur trente-cinq")
    metrics = [
        ("3", "vrais canaux", "tous dans Neris", SOFT_GREEN, GREEN_DEEP),
        ("1 007", "faux canaux", "850 dans Neris seul", SOFT_BURG, BURG),
        ("32", "canaux manqués", "rappel global 8,57 %", SOFT_SAND, INK),
        ("0,57 %", "F1 des canaux", "précision 0,30 %", WHITE, BURG),
    ]
    y = 0.98
    for big, label, detail, fill, color in metrics:
        rrect(slide, 0.38, y, 4.55, 1.35, fill)
        add_text(
            slide,
            0.5,
            y + 0.08,
            4.3,
            1.18,
            [
                P(R(big, 26, True, color, TITLE), after=0),
                P(R(label, 14, True, INK), after=0),
                P(R(detail, 13, False, MUTED)),
            ],
            anchor="ctr",
        )
        y += 1.45
    slide.shapes.add_picture(str(FIGURES / "c2_metrics.png"), Inches(5.15), Inches(0.95), Inches(7.75), Inches(4.28))
    add_text(
        slide,
        5.15,
        5.3,
        7.75,
        1.6,
        [
            P(R("Neris : 3 canaux sur 20, soit 15 %. Ce n'est pas le 8,57 %.", 14, True, INK), after=4),
            P(R("Ces trois canaux portent 273 des 309 flux C2 de Neris, donc 88 % du volume. Virut, Rbot et NSIS.ay n'ont aucun couple -CC nommé.", 14, False, MUTED)),
        ],
    )
    note(
        slide,
        "Ne pas confondre trois chiffres. Rappel d'adresses sur Neris : 15 %, soit 3 sur 20. "
        "Rappel global : 8,57 %, soit 3 sur 35. Part du volume C2 de Neris portée par les trois canaux retrouvés : 88 %. "
        "Les trois autres malwares sont à zéro sur les deux unités.",
    )


def scenarios(prs):
    slide = new_slide(prs, "Le résultat dépend du malware")
    rows = [
        ["Scénario", "Hôtes vus", "Précision", "Rappel hôte", "Canaux C2 nommés", "F1 canal"],
        ["Neris", "1 / 1", "1,61 %", "100 %", "3 / 20", "0,69 %"],
        ["Virut", "1 / 1", "4,00 %", "100 %", "0 / 7", "0 %"],
        ["Rbot", "2 / 3", "12,50 %", "66,7 %", "0 / 2", "0 %"],
        ["NSIS.ay", "3 / 3", "7,14 %", "100 %", "0 / 6", "0 %"],
    ]
    add_table(slide, 0.38, 1.05, 12.55, 2.55, rows, [2.0, 1.7, 1.9, 2.15, 2.9, 1.9], font=15)
    cards = [
        ("Neris", "Le canal HTTP principal a un rythme irrégulier, CV = 2,1. C'est l'exclusivité de la destination qui le nomme, pas la périodicité. Les 17 ratés sont des sessions IRC de 1 à 5 flux."),
        ("Virut", "L'hôte est alerté pour d'autres destinations, dont 46.4.36.120:443, que les auteurs ne marquent pas -CC. Les vrais C2 HTTP ont 11 et 7 flux."),
        ("Rbot", "8 143 des 8 164 flux de botnet sont le flood ICMP. Le C2 tient en deux flux IRC. L'hôte silencieux, .192, est au 68e rang et disparaît."),
        ("NSIS.ay", "Les trois hôtes écoutent en UDP. Le port est le bon. Chaque pair marqué C2 ne fait que 4 ou 5 flux, dans un nuage de centaines d'adresses."),
    ]
    x = 0.38
    for title, body in cards:
        rrect(slide, x, 3.85, 3.05, 3.0, WHITE)
        add_text(
            slide,
            x + 0.08,
            3.98,
            2.88,
            2.75,
            [P(R(title, 16, True, GREEN_DEEP, TITLE), after=6), P(R(body, 13, False, INK))],
        )
        x += 3.18
    note(
        slide,
        "Passer les quatre cas sans les lire mot à mot. L'idée : on voit l'hôte dans trois familles, "
        "on ne nomme un serveur que pour les canaux lourds de Neris. Sur Virut, l'alerte pointe une mauvaise adresse.",
    )


def analyst(prs):
    slide = new_slide(prs, "Ce qu'un analyste peut reconstruire")
    rows = [
        ["Besoin", "Neris", "Virut", "Rbot", "NSIS.ay"],
        ["Quel hôte", "Oui, parmi 62 alertes", "Oui, mauvaise cible", "2 hôtes sur 3", "Oui, parmi 42 alertes"],
        ["Quelle adresse C2", "3 canaux lourds", "Non", "Non", "Non, seulement le port"],
        ["Quel service", "HTTP 80, TCP 5296", "Non", "ICMP, pas le C2", "UDP 32234, 7600…"],
        ["À partir de quand", "Dès l'ouverture", "L'alerte est à côté", "Après 80 flux ICMP", "Après 30 pairs"],
    ]
    add_table(slide, 0.38, 1.05, 12.55, 3.15, rows, [2.35, 2.7, 2.55, 2.45, 2.5], font=13)
    rrect(slide, 0.38, 4.5, 12.55, 2.3, GREEN_DEEP)
    add_text(
        slide,
        0.6,
        4.7,
        12.1,
        1.95,
        [
            P(R("Lecture d'audit", 14, True, RGBColor(0xC9, 0xE6, 0xD0)), after=6),
            P(
                R(
                    "Le NetFlow permet de dire qu'une machine a un comportement rare. Il ne permet pas, seul, de rédiger une qualification C2, sauf quand le canal est déjà long, exclusif et volumineux, comme le HTTP de Neris.",
                    20,
                    False,
                    WHITE,
                    TITLE,
                )
            ),
        ],
    )
    note(
        slide,
        "S'arrêter sur la phrase du bandeau. C'est la réponse opérationnelle : le flux retrouve l'hôte une fois qu'un autre indice existe. "
        "Sur Neris, le canal dédié commence environ 40 secondes avant le premier flux étiqueté C2.",
    )


def rule_value(prs):
    slide = new_slide(prs, "La meilleure règle hôte ne nomme pas le C2")
    slide.shapes.add_picture(str(FIGURES / "rules_host_f1.png"), Inches(0.3), Inches(0.9), Inches(7.55), Inches(4.14))
    cards = [
        (SOFT_BURG, BURG, "Flood ICMP, Rbot", "F1 hôte 57 %. Précision 50 %, rappel 66,7 %. Meilleur score hôte de l'audit. Le serveur IRC reste inconnu."),
        (SOFT_SAND, INK, "Beacon, Virut", "F1 hôte 50 %, F1 des canaux 0. La machine est dans l'alerte. La destination signalée n'est pas le C2."),
        (SOFT_GREEN, GREEN_DEEP, "Canal dédié, Neris", "Seule règle qui cite de vrais serveurs : les trois canaux lourds. F1 des canaux : 0,69 %. F1 hôte : 3,8 %."),
        (WHITE, MUTED, "Scan", "F1 hôte nul sur les quatre scénarios. Sur NSIS.ay, le pair-à-pair atteint 27\u00a0% de F1 hôte et noie les pairs."),
    ]
    y = 0.95
    for fill, color, title, body in cards:
        rrect(slide, 7.95, y, 4.95, 1.4, fill)
        add_text(
            slide,
            8.08,
            y + 0.06,
            4.7,
            1.26,
            [P(R(title, 14, True, color), after=2), P(R(body, 13, False, INK))],
        )
        y += 1.48
    note(
        slide,
        "Le graphique est en pourcentage de F1 hôte. 57 % pour le flood n'est pas un succès C2 : "
        "cette règle n'a pas de F1 canal, parce qu'elle n'identifie pas un serveur. "
        "Le 0,69 % du canal dédié est, lui, un F1 de canaux.",
    )


def sensitivity(prs):
    slide = new_slide(prs, "Bouger un seuil ne ferme pas l'angle mort")
    add_text(
        slide,
        0.38,
        0.9,
        12.5,
        0.55,
        [P(R("Un seul seuil varie. Les autres conditions restent celles du dispositif. Aucun nouveau seuil n'est retenu : le balayage porte sur les mêmes quatre captures.", 15, False, MUTED))],
    )
    slide.shapes.add_picture(str(FIGURES / "sensitivity_beacon.png"), Inches(0.25), Inches(1.5), Inches(6.5), Inches(3.67))
    moves = [
        ("Beacon", "De 0,20 à 0,80, le coefficient de variation laisse les vrais canaux C2 à zéro. Ports web exclus, sessions trop courtes, ou rythme irrégulier."),
        ("Canal web", "À 10 flux, Virut gagne un vrai canal et passe de 38 à 88 faux canaux. À 50 flux, Neris perd un des trois canaux : le rappel tombe de 15 % à 10 %."),
        ("Canal court", "Passer de 6 à 4 flux fait monter le rappel d'adresses de Neris de 15 % à 25 %, et les faux canaux de 850 à 4 794."),
        ("Flood et pairs", "ICMP à 500 flux : le rappel Rbot reste 66,7 %, la précision passe de 50 % à 67 %. L'hôte silencieux manque toujours. Pairs à 200 : la précision NSIS.ay passe de 16 % à 50 % dans cette capture seulement."),
    ]
    y = 1.5
    for title, body in moves:
        add_text(
            slide,
            6.85,
            y,
            6.05,
            1.2,
            [P(R(title, 14, True, GREEN_DEEP), after=1), P(R(body, 13, False, INK))],
        )
        y += 1.25
    note(
        slide,
        "La courbe plate est le message : assouplir le beacon ne fait apparaître aucun vrai C2. "
        "Les autres mouvements échangent un peu de rappel contre beaucoup de faux positifs, "
        "ou l'inverse, sans nouveau réglage défendable hors de ces captures.",
    )


def findings(prs):
    slide = new_slide(prs, "Cinq constats")
    items = [
        ("01", "Visible, jamais prioritaire", "Sept des huit observations déclenchent une règle. Aucune n'est le premier poste du réseau. Une file triée par volume place des machines saines devant le bot."),
        ("02", "Le C2 court disparaît", "En dessous d'environ six flux, IRC comme pair UDP, aucune règle ne retient le canal. C'est le cas de Virut, du Rbot qui ne flood pas, et de chaque pair NSIS.ay."),
        ("03", "Le HTTP n'est pas un beacon", "Sur Neris, le principal serveur a un CV de 2,1. L'exclusivité le fait sortir, et elle confond le C2 avec un site visité par un seul utilisateur."),
        ("04", "L'attaque cache le pilote", "Sur Rbot, le flood est 8 143 flux. Le C2 est deux flux. Le SOC voit l'incident. Il ne voit pas qui le commande."),
        ("05", "La file n'est pas exploitable", "De 16 à 62 hôtes alertés, pour un à trois infectés. Sans un second indice, l'alerte NetFlow ne se qualifie pas."),
    ]
    y = 0.95
    for number, title, body in items:
        add_text(slide, 0.38, y, 0.8, 1.05, [P(R(number, 20, True, GREEN, TITLE))], anchor="ctr")
        add_text(
            slide,
            1.25,
            y,
            11.5,
            1.05,
            [P(R(title, 16, True, INK), after=1), P(R(body, 14, False, MUTED))],
            anchor="ctr",
        )
        y += 1.15
    note(
        slide,
        "Cinq phrases, pas plus. Le jury retient surtout 1, 3 et 5 : "
        "l'hôte n'est pas prioritaire, le beacon rate le vrai HTTP, la précision interdit l'exploitation.",
    )


def recommendations(prs):
    slide = new_slide(prs, "Ce qu'ALPHANET devrait changer")
    items = [
        ("1", "Escalader sur un second indice", "Ne pas ouvrir un incident par destination exclusive. Regrouper par hôte, puis confirmer par un DNS rare, une règle Suricata ou Zeek, ou un certificat inhabituel."),
        ("2", "Alerter sur le port, pas sur chaque pair", "Les C2 IRC de ce dataset font un à cinq flux : seule une signature les voit. En pair-à-pair, l'alerte doit porter sur le port d'écoute et le nombre de pairs."),
        ("3", "Relier l'attaque à son canal", "Sur Rbot, le flood et le flux IRC ne sont pas le même enregistrement. Chercher, sur l'hôte qui flood, les destinations rares apparues avant. Ici, il n'y a presque rien : il faut plus que le NetFlow."),
        ("4", "Retirer le bruit déjà connu", "DNS du campus, BitTorrent 6881 et 51413, le puits UDP 147.32.84.229:13363, l'ICMP de supervision. Sans cette liste, la précision mesurée est un plafond."),
        ("5", "Séparer compromission et volume", "Le C2 de Neris, c'est 309 flux dans 2,1 millions. Le flood de Rbot est énorme, et ce n'est pas le C2. La gravité ne se pilote pas sur le seul volume."),
    ]
    y = 0.95
    for number, title, body in items:
        rrect(slide, 0.38, y, 0.55, 0.55, GREEN if number != "5" else BURG)
        add_text(slide, 0.38, y, 0.55, 0.55, [P(R(number, 16, True, WHITE), align=PP_ALIGN.CENTER)], anchor="ctr")
        add_text(
            slide,
            1.1,
            y - 0.06,
            11.7,
            1.1,
            [P(R(title, 15, True, INK), after=1), P(R(body, 13, False, MUTED))],
        )
        y += 1.15
    note(
        slide,
        "Les recommandations ne prétendent pas qu'un nouveau seuil réglerait le problème. "
        "Le balayage de la section sensibilité ne fournit pas un réglage à déployer.",
    )


def limits(prs):
    slide = new_slide(prs, "Ce que ces chiffres ne généralisent pas")
    items = [
        ("Quatre scénarios sur treize", "Neris, Virut, Rbot et NSIS.ay. Les résultats ne se transportent pas seuls à Sogou, Menti ou Murlo."),
        ("Des seuils vus sur les mêmes données", "Écarter DNS, web très court et BitTorrent rend l'image un peu favorable. Les faux négatifs qui restent — un seul flux IRC, le HTTP de Virut, l'hôte Rbot silencieux — sont solides."),
        ("La marque -CC n'est pas toute la malveillance", "46.4.36.120:443, sur Virut, est une grosse destination du malware sans cette marque. L'audit s'en tient à -CC pour ne pas redéfinir le C2 après coup."),
        ("Pas de sonde applicative dans le périmètre", "Aucun PCAP n'a été rejoué dans Suricata. Le constat vaut pour le NetFlow testé ici."),
    ]
    y = 1.0
    for title, body in items:
        rect(slide, 0.42, y, 0.08, 1.2, BURG)
        add_text(
            slide,
            0.65,
            y,
            12.1,
            1.2,
            [P(R(title, 16, True, INK), after=2), P(R(body, 14, False, MUTED))],
        )
        y += 1.35
    note(
        slide,
        "Annoncer les limites avant qu'on les demande. "
        "Les chiffres sont produits par scripts/analyze_ctu13.py et confrontés aux tests du dépôt. "
        "Rien n'a été ajusté pour améliorer le tableau.",
    )


def closing(prs):
    slide = blank(prs)
    paint(slide, CREAM)
    rect(slide, 0, 0, 0.08, H, GREEN)
    slide.shapes.add_picture(str(EMSI), Inches(0.42), Inches(0.28), Inches(4.6), Inches(1.01))
    slide.shapes.add_picture(str(HONORIS), Inches(10.35), Inches(0.38), Inches(2.45), Inches(0.95))
    add_text(
        slide,
        0.42,
        1.6,
        12.4,
        0.4,
        [P(R("AVIS", 13, True, GREEN_DEEP))],
    )
    add_text(
        slide,
        0.42,
        2.05,
        12.4,
        1.8,
        [
            P(
                R(
                    "Partiellement efficace pour soupçonner un hôte. Insuffisant pour identifier une infrastructure C2 et pour tenir une file d'incidents.",
                    28,
                    True,
                    INK,
                    TITLE,
                )
            )
        ],
    )
    chips = [
        ("7 / 8", "observations hôte", GREEN_DEEP),
        ("4,83 %", "de précision hôte", BURG),
        ("3 / 35", "canaux C2", BURG),
        ("0,57 %", "de F1 canal", BURG),
    ]
    x = 0.42
    for big, label, color in chips:
        rrect(slide, x, 4.15, 3.05, 1.25, WHITE)
        add_text(
            slide,
            x + 0.08,
            4.25,
            2.9,
            1.05,
            [P(R(big, 22, True, color, TITLE), align=PP_ALIGN.CENTER, after=2), P(R(label, 13, False, MUTED), align=PP_ALIGN.CENTER)],
        )
        x += 3.2
    rect(slide, 0, 6.55, W, 0.95, GREEN_DEEP)
    add_text(
        slide,
        0.42,
        6.68,
        8.5,
        0.65,
        [P(R("Merci de votre attention", 22, True, WHITE, TITLE))],
        anchor="ctr",
    )
    add_text(
        slide,
        8.6,
        6.68,
        4.3,
        0.65,
        [P(R("AIT-IDIR  ·  BOULAHBACH", 14, False, WHITE), align=PP_ALIGN.RIGHT)],
        anchor="ctr",
    )
    note(
        slide,
        "Conclure sur la phrase d'avis, puis laisser les quatre chiffres affichés. "
        "Ne pas rouvrir le détail technique sauf question.",
    )


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "Audit ALPHANET — détection de botnets"
    prs.core_properties.author = "AIT-IDIR Abdelkhalek, BOULAHBACH Zineb"
    prs.core_properties.subject = "Sujet 5 — CIRR G6"
    prs.core_properties.category = "Présentation"
    cover(prs)
    question(prs)
    perimeter(prs)
    method(prs)
    rules(prs)
    host_results(prs)
    c2_results(prs)
    scenarios(prs)
    analyst(prs)
    rule_value(prs)
    sensitivity(prs)
    findings(prs)
    recommendations(prs)
    limits(prs)
    closing(prs)
    total = len(prs.slides) - 2
    for index, slide in enumerate(prs.slides):
        if index == 0 or index == len(prs.slides) - 1:
            continue
        footer(slide, index, total)
    prs.save(OUT)
    print(OUT)
    print("slides", len(prs.slides))


if __name__ == "__main__":
    build()
