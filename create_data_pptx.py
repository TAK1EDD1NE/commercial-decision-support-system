from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
import os

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

# === Colors ===
BLACK = RGBColor(0x1f, 0x29, 0x37)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PRIMARY = RGBColor(0x1a, 0x56, 0xdb)
SECONDARY = RGBColor(0x0e, 0x9f, 0x6e)
ACCENT1 = RGBColor(0xf5, 0x9e, 0x0b)
ACCENT2 = RGBColor(0xe0, 0x24, 0x5c)
ACCENT3 = RGBColor(0x8b, 0x5c, 0xf6)
ACCENT4 = RGBColor(0x06, 0xb6, 0xd4)
GRAY = RGBColor(0x6b, 0x72, 0x80)
LIGHT_BG = RGBColor(0xfa, 0xfa, 0xfa)
DARK_BG = RGBColor(0x11, 0x1f, 0x33)
CARD_BG = WHITE

ASSETS = 'pres_assets_data'
ICONS = 'presentation_assets'

os.makedirs(ASSETS, exist_ok=True)

# === Helpers ===
def add_bg(slide, color=LIGHT_BG):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color

def add_shape(slide, left, top, width, height, color):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    return s

def add_round(slide, left, top, width, height, color):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    return s

def add_text(slide, left, top, width, height, text, size=14, color=BLACK, bold=False, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.text = text; p.font.size = Pt(size)
    p.font.color.rgb = color; p.font.bold = bold; p.font.name = 'Calibri'; p.alignment = align
    return tf

def add_para(tf, text, size=14, color=BLACK, bold=False, align=PP_ALIGN.LEFT, space=Pt(4)):
    p = tf.add_paragraph(); p.text = text; p.font.size = Pt(size)
    p.font.color.rgb = color; p.font.bold = bold; p.font.name = 'Calibri'; p.alignment = align; p.space_before = space

def add_bullet(tf, text, size=12, color=GRAY, indent=Pt(20)):
    p = tf.add_paragraph(); p.text = text; p.font.size = Pt(size)
    p.font.color.rgb = color; p.font.name = 'Calibri'; p.level = 0; p.space_before = Pt(3)

def add_img(slide, path, left, top, width=None, height=None):
    if os.path.exists(path):
        kw = {}
        if width: kw['width'] = width
        if height: kw['height'] = height
        slide.shapes.add_picture(path, left, top, **kw)

def add_header(slide, label, title, subtitle=''):
    add_shape(slide, Inches(0), Inches(0), Inches(13.333), Inches(1.5), DARK_BG)
    add_shape(slide, Inches(0), Inches(1.5), Inches(13.333), Inches(0.05), PRIMARY)
    badge = add_round(slide, Inches(0.6), Inches(0.3), Inches(1.4), Inches(0.4), PRIMARY)
    btf = badge.text_frame; bp = btf.paragraphs[0]; bp.text = label
    bp.font.size = Pt(12); bp.font.color.rgb = WHITE; bp.font.bold = True; bp.alignment = PP_ALIGN.CENTER
    add_text(slide, Inches(2.3), Inches(0.2), Inches(10), Inches(0.55), title, size=30, color=WHITE, bold=True)
    if subtitle:
        add_text(slide, Inches(2.3), Inches(0.85), Inches(10), Inches(0.45), subtitle, size=15, color=RGBColor(0x9c,0xa3,0xaf))

def add_footer(slide):
    add_shape(slide, Inches(0), Inches(7.2), Inches(13.333), Inches(0.3), DARK_BG)
    add_text(slide, Inches(0.6), Inches(7.2), Inches(12), Inches(0.3),
             'GICA Internship — Data Pipeline Deep Dive', size=9, color=RGBColor(0x9c,0xa3,0xaf))

def add_card(slide, left, top, width, height, title, body, color=PRIMARY, title_color=None):
    card = add_round(slide, left, top, width, height, CARD_BG)
    add_shape(slide, left + Inches(0.15), top, width - Inches(0.3), Inches(0.05), color)
    add_text(slide, left + Inches(0.2), top + Inches(0.2), width - Inches(0.4), Inches(0.3),
             title, size=14, color=BLACK if title_color is None else title_color, bold=True)
    add_text(slide, left + Inches(0.2), top + Inches(0.6), width - Inches(0.4), height - Inches(0.8),
             body, size=10, color=GRAY)


print('Building slides...')

# ===========================
# SLIDE 1: TITLE
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, DARK_BG)
add_shape(slide, Inches(0), Inches(0), Inches(6), Inches(7.5), RGBColor(0x14, 0x2d, 0x4a))
for cx, cy, sz, clr in [(11*914400, 5.5*914400, 3.5*914400, RGBColor(0x1a,0x40,0x6e)),
                          (12.5*914400, 1.5*914400, 2.5*914400, RGBColor(0x0e,0x6f,0x4e))]:
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx, cy, sz, sz)
    c.fill.solid(); c.fill.fore_color.rgb = clr; c.line.fill.background()

add_shape(slide, Inches(0.8), Inches(2.5), Inches(0.08), Inches(2.8), PRIMARY)
add_text(slide, Inches(1.3), Inches(1.8), Inches(9), Inches(0.8),
         'FROM DATA TO FEATURES', size=48, color=WHITE, bold=True)
add_text(slide, Inches(1.3), Inches(2.7), Inches(9), Inches(0.5),
         'Data Collection  |  Cleaning  |  Feature Engineering  |  Feature Store', size=18, color=RGBColor(0x9c,0xa3,0xaf))
add_shape(slide, Inches(1.3), Inches(3.5), Inches(3), Inches(0.04), PRIMARY)
add_text(slide, Inches(1.3), Inches(3.8), Inches(9), Inches(0.5),
         'GICA Group Internship — Deep Dive into the Data Pipeline', size=26, color=ACCENT1, bold=True)
add_text(slide, Inches(1.3), Inches(4.5), Inches(9), Inches(0.4),
         'Oracle SQL extraction -> CSV -> python-pptx -> pandas cleaning -> feature engineering -> Parquet files', size=13, color=RGBColor(0x6b,0x72,0x80))

icon = os.path.join(ICONS, 'ml_pipeline_icon.png')
if os.path.exists(icon):
    add_img(slide, icon, Inches(9.5), Inches(2.5), width=Inches(2.5), height=Inches(2.5))

add_shape(slide, Inches(0), Inches(6.8), Inches(13.333), Inches(0.7), RGBColor(0x0d,0x1b,0x2e))
add_text(slide, Inches(0.8), Inches(6.9), Inches(5), Inches(0.4),
         'July 2026  |  Total Records Processed: ~780K+', size=11, color=RGBColor(0x6b,0x72,0x80))
add_text(slide, Inches(8), Inches(6.9), Inches(5), Inches(0.4),
         'GICA - Groupe des Ciments d\'Algerie', size=11, color=RGBColor(0x6b,0x72,0x80), align=PP_ALIGN.RIGHT)


# ===========================
# SLIDE 2: AGENDA / OVERVIEW
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'AGENDA', 'Pipeline Overview', 'What happens from raw database tables to ready-to-use ML features')

# Pipeline flow boxes
steps = [
    ('1', 'Data Collection', 'Oracle SQL extraction\nfrom VENTEPROD schema\n20+ source tables', PRIMARY),
    ('2', 'CSV Loading', 'Semicolon-delimited\nfiles read by pandas\nColumn renaming + dates', SECONDARY),
    ('3', 'Data Cleaning', 'Null filling, type\ncorrection, outlier\ncapping, reporting', ACCENT1),
    ('4', 'Feature Eng.', 'Client RFM metrics\nTime-series lags\nProject features', ACCENT3),
    ('5', 'Feature Store', 'Parquet files with\nengineered features\nready for 3 ML models', ACCENT4),
]

for i, (num, title, desc, color) in enumerate(steps):
    x = Inches(0.5 + i * 2.5)
    y = Inches(2.2)

    if i > 0:
        arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x - Inches(0.5), y + Inches(1.0), Inches(0.5), Inches(0.3))
        arr.fill.solid(); arr.fill.fore_color.rgb = GRAY; arr.line.fill.background()

    card = add_round(slide, x, y, Inches(2.1), Inches(3.0), CARD_BG)
    add_shape(slide, x, y, Inches(2.1), Inches(0.05), color)
    badge = add_round(slide, x + Inches(0.75), y + Inches(0.15), Inches(0.6), Inches(0.4), color)
    btf = badge.text_frame; bp = btf.paragraphs[0]; bp.text = num
    bp.font.size = Pt(16); bp.font.color.rgb = WHITE; bp.font.bold = True; bp.alignment = PP_ALIGN.CENTER
    add_text(slide, x + Inches(0.1), y + Inches(0.7), Inches(1.9), Inches(0.3),
             title, size=13, color=BLACK, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, x + Inches(0.1), y + Inches(1.15), Inches(1.9), Inches(1.5),
             desc, size=10, color=GRAY, align=PP_ALIGN.CENTER)

# Bottom summary boxes
for i, (label, val) in enumerate([('Source Tables', '20+'), ('CSV Files', '17'), ('Rows Processed', '780K+'),
                                    ('Feature Files', '4 Parquets'), ('ML Models', '3')]):
    x = Inches(0.8 + i * 2.5)
    y = Inches(5.6)
    card = add_round(slide, x, y, Inches(2.0), Inches(1.0), CARD_BG)
    add_shape(slide, x, y, Inches(2.0), Inches(0.04), PRIMARY)
    add_text(slide, x + Inches(0.1), y + Inches(0.1), Inches(1.8), Inches(0.3),
             val, size=20, color=PRIMARY, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, x + Inches(0.1), y + Inches(0.5), Inches(1.8), Inches(0.3),
             label, size=10, color=GRAY, align=PP_ALIGN.CENTER)

add_footer(slide)


# ===========================
# SLIDE 3: DATA SOURCES - ORACLE VENTEPROD
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'SOURCE', 'Data Sources — Oracle VENTEPROD Schema', 'Extraction from the commercial ERP system of GICA cement group')

# Main content: Two columns
# LEFT: Description
add_text(slide, Inches(0.8), Inches(1.8), Inches(5.5), Inches(0.3),
         'Extraction Strategy', size=20, color=BLACK, bold=True)

desc_text = ('The pipeline draws data from GICA\'s Oracle production database (VENTEPROD schema).\n'
             'A read-only SQL extraction script queries 24+ tables with these patterns:\n\n'
             'Tables with direct date columns:\n'
             '  CLIENT, PROJET, COMMANDE, FACTURE, PROGRAMME, REMISES\n'
             '  -> Filtered by DATE_CREATION >= 2020-01-01\n\n'
             'Tables linked to a date-bearing parent:\n'
             '  RIST_CLIENT_CALCULE, RIST_CLIENT_CALCULE_DETAIL, BONUS_CLIENT_CALCULE\n'
             '  -> Filtered via JOIN to parent table\'s date column\n\n'
             'Pure reference tables (no date filtering):\n'
             '  BANQUE, DEPOT, NATURE_CLIENT, PRODUIT, SECTEUR_ACTIVITE,\n'
             '  SEGMENT_ACTIVITE, RIST_BAREM, RIST_LIGNE_BAREM, ROLE_MODULES\n'
             '  -> Full extract (small, stable reference data)')

add_text(slide, Inches(0.8), Inches(2.2), Inches(5.8), Inches(4.8),
         desc_text, size=11, color=GRAY)

# RIGHT: Table classifications
add_text(slide, Inches(7.2), Inches(1.8), Inches(5.5), Inches(0.3),
         '17 Exported CSV Files', size=20, color=BLACK, bold=True)

tables_col1 = ['clients.csv', 'commandes.csv', 'factures.csv', 'produits.csv',
               'projets.csv', 'programmes.csv', 'remises.csv']
tables_col2 = ['ristournes.csv', 'ristournes_bar.csv', 'ristournes_bar_ligne.csv',
               'ristournes_client_calc.csv', 'ristournes_client_calc_det.csv',
               'bonus.csv', 'bonus_client_calc.csv',
               'nature_client.csv', 'secterus.csv', 'segments.csv']

add_text(slide, Inches(7.2), Inches(2.3), Inches(2.6), Inches(3.5),
         '\n'.join(f'  {t}' for t in tables_col1), size=10, color=PRIMARY)
add_text(slide, Inches(10.0), Inches(2.3), Inches(2.6), Inches(3.5),
         '\n'.join(f'  {t}' for t in tables_col2), size=10, color=ACCENT3)

# Export format card
add_shape(slide, Inches(7.2), Inches(5.5), Inches(5.3), Inches(1.2), CARD_BG)
add_shape(slide, Inches(7.2), Inches(5.5), Inches(5.3), Inches(0.04), ACCENT1)
add_text(slide, Inches(7.5), Inches(5.6), Inches(5), Inches(0.25),
         'Export Format Specifications', size=13, color=BLACK, bold=True)
add_text(slide, Inches(7.5), Inches(5.9), Inches(5), Inches(0.7),
         'Delimiter: Semicolon (;)\nEncoding: UTF-8\nDate Format: %Y-%m-%d %H:%M:%S.%f\nSafety: All SELECT statements, no DML/DDL, no table locks',
         size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 4: DATA VOLUME & SCHEMA
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'SCHEMA', 'Data Volume & Schema Structure', 'Understanding the shape and scale of raw data')

# Volume chart
chart1 = os.path.join(ASSETS, 'chart_data_volume.png')
if os.path.exists(chart1):
    add_img(slide, chart1, Inches(0.5), Inches(1.8), width=Inches(7.5), height=Inches(3.2))

# Key stats on the right
stats_data = [
    ('12,842', 'Clients', PRIMARY),
    ('546,409', 'Invoices (Factures)', ACCENT3),
    ('211,940', 'Orders (Commandes)', ACCENT1),
    ('10,199', 'Projects (Projets)', SECONDARY),
    ('135', 'Discount Rules', ACCENT4),
    ('255', 'Production Plans', ACCENT2),
]
for i, (val, label, color) in enumerate(stats_data):
    y = Inches(1.9 + i * 0.7)
    add_text(slide, Inches(8.5), y, Inches(1.5), Inches(0.3),
             val, size=18, color=color, bold=True)
    add_text(slide, Inches(10.0), y + Inches(0.05), Inches(3), Inches(0.25),
             label, size=11, color=BLACK, bold=True)

# Relationship diagram at bottom
add_shape(slide, Inches(0.5), Inches(5.3), Inches(12.3), Inches(1.5), CARD_BG)
add_shape(slide, Inches(0.5), Inches(5.3), Inches(12.3), Inches(0.04), ACCENT3)
add_text(slide, Inches(0.8), Inches(5.4), Inches(12), Inches(0.25),
         'Entity Relationship Summary', size=14, color=BLACK, bold=True)

er_text = ('clients  ->  projects (1:N)  ->  orders (1:N)  ->  invoices (1:1)\n'
           'orders  ->  products (N:1)  ->  reference: programmes, remises, secteurs, segments, nature_client\n'
           'key columns: CLIENT_ID, PROJET_ID, COMMANDE_ID, FACTURE_ID, PRODUIT_ID, PROGRAMME_ID')
add_text(slide, Inches(0.8), Inches(5.75), Inches(11.5), Inches(0.8),
         er_text, size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 5: DATA LOADING
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'LOAD', 'CSV Loading — From Files to DataFrames', 'How 17 CSV files are loaded, mapped, and typed into a unified dictionary')

# Main loading flow
steps = [
    ('Read CSV\nsep=";"', 'pd.read_csv with\nstring dtype first\nfor consistency', PRIMARY),
    ('Strip Columns', 'Remove whitespace\nfrom all column\nnames', SECONDARY),
    ('Rename\nColumns', 'Apply rename maps\nUPPER -> snake_case\nSelect mapped cols only', ACCENT1),
    ('Parse\nDates', 'Format: %Y-%m-%d\n%H:%M:%S.%f\nErrors -> NaT', ACCENT4),
    ('Type\nConversion', 'Non-date cols -> numeric\nerrors=ignore keeps\nstring/text columns', SECONDARY),
]

for i, (title, desc, color) in enumerate(steps):
    x = Inches(0.4 + i * 2.55)
    y = Inches(1.9)

    if i > 0:
        arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x - Inches(0.5), y + Inches(0.6), Inches(0.45), Inches(0.2))
        arr.fill.solid(); arr.fill.fore_color.rgb = GRAY; arr.line.fill.background()

    card = add_round(slide, x, y, Inches(2.15), Inches(2.5), CARD_BG)
    add_shape(slide, x, y, Inches(2.15), Inches(0.05), color)
    add_text(slide, x + Inches(0.1), y + Inches(0.25), Inches(1.95), Inches(0.5),
             title, size=11, color=BLACK, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, x + Inches(0.1), y + Inches(1.0), Inches(1.95), Inches(1.2),
             desc, size=9, color=GRAY, align=PP_ALIGN.CENTER)

# Column rename examples
add_shape(slide, Inches(0.5), Inches(4.7), Inches(12.3), Inches(2.2), CARD_BG)
add_shape(slide, Inches(0.5), Inches(4.7), Inches(12.3), Inches(0.04), ACCENT3)
add_text(slide, Inches(0.8), Inches(4.85), Inches(12), Inches(0.25),
         'Column Rename Maps (UPPER_SNAKE_CASE -> snake_case)', size=13, color=BLACK, bold=True)

col_maps = [
    ('  CLIENTS:', 'CLIENT_ID->client_id, CODE->code, NATURE->nature, SECTEUR_ACTIVITE->secteur_activite,\n'
                   '  DATE_CREATION->date_creation, SOLDE_TERME->solde_terme, SOLDE_AVANCE->solde_avance'),
    ('  FACTURES:', 'FACTURE_ID->facture_id, CLIENT_ID->client_id, MONTANT_TTC->montant_ttc,\n'
                    '  MONTANT_REMISE->montant_remise, QT_SAC->qt_sac, QT_VRAC->qt_vrac, QT_CLINKER->qt_clinker'),
    ('  COMMANDES:', 'COMMANDE_ID->commande_id, PROJET_ID->projet_id, QT_SAC->qt_sac,\n'
                     '  MODE_PAIEMENT->mode_paiement (C=Cash, blank=Credit)'),
]

for i, (title, body) in enumerate(col_maps):
    y = Inches(5.25 + i * 0.45)
    add_text(slide, Inches(0.8), y, Inches(8), Inches(0.4),
             body, size=8.5, color=GRAY)

# Missing file handling note
add_text(slide, Inches(9.5), Inches(5.0), Inches(3.5), Inches(0.8),
         'Safety: if a CSV is missing, the loader creates an empty DataFrame and warns.\nThe pipeline can still run on partial data.',
         size=9, color=ACCENT2, bold=True)

add_footer(slide)


# ===========================
# SLIDE 6: DATA CLEANING - STRATEGIES
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'CLEAN', 'Data Cleaning Strategies', 'Systematic, logged handling of missing values, outliers, and type corrections')

# Cleaning flow diagram on left
flow = os.path.join(ASSETS, 'diagram_cleaning_flow.png')
if os.path.exists(flow):
    add_img(slide, flow, Inches(0.5), Inches(1.8), width=Inches(7.5), height=Inches(1.5))

# Cleaning strategies chart
strategies_chart = os.path.join(ASSETS, 'chart_cleaning_strategies.png')
if os.path.exists(strategies_chart):
    add_img(slide, strategies_chart, Inches(0.5), Inches(3.4), width=Inches(6.0), height=Inches(3.2))

# Cleaning rules per table on right
add_text(slide, Inches(7.0), Inches(1.8), Inches(5.8), Inches(0.3),
         'Cleaning Rules Per Table', size=16, color=BLACK, bold=True)

rules = [
    ('FACTURES', 'qt_sac, qt_vrac, qt_clinker  -> fillna(0)\nmontant, montant_ttc, montant_remise -> fillna(0)\npu (unit price) -> fillna(median)\nmontant_timbre, nature_paiement -> DROP column'),
    ('COMMANDES', 'qt_sac, qt_vrac, qt_clinker -> fillna(0)\nproduit_id -> DROP column (unused FK)'),
    ('CLIENTS',   'solde_terme, solde_avance -> fillna(0)\nblocked, exonhored -> fillna(0)\nnature -> DROP ROW if missing (no activity)'),
    ('PROJETS',   'montant, besoin_accorde -> fillna(0)\ndelaid (delay) -> fillna(median)\nristourne, bloqued, valide -> fillna(0)\ndate_debut, *_clinker cols -> DROP column'),
    ('REMISES',   'pourcent (discount %) -> fillna(median)\nordre, valide -> fillna(0)'),
]

for i, (table, rule) in enumerate(rules):
    y = Inches(2.2 + i * 1.0)
    color = [PRIMARY, SECONDARY, ACCENT1, ACCENT3, ACCENT4][i]
    add_shape(slide, Inches(7.0), y, Inches(5.8), Inches(0.85), CARD_BG)
    add_shape(slide, Inches(7.0), y, Inches(0.04), Inches(0.85), color)
    add_text(slide, Inches(7.25), y + Inches(0.03), Inches(5.4), Inches(0.2),
             f'{table}', size=11, color=color, bold=True)
    add_text(slide, Inches(7.25), y + Inches(0.25), Inches(5.4), Inches(0.55),
             rule, size=8, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 7: DATA CLEANING - DEEP DIVE
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'CLEAN', 'Cleaning Deep Dive — Outliers & Reporting', 'Automated outlier capping and comprehensive cleaning audit trail')

# Outlier capping
add_shape(slide, Inches(0.5), Inches(1.8), Inches(6.0), Inches(2.8), CARD_BG)
add_shape(slide, Inches(0.5), Inches(1.8), Inches(6.0), Inches(0.05), ACCENT2)
add_text(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
         'Outlier Capping', size=17, color=BLACK, bold=True)

outlier_info = ('Numeric outliers can skew model training. The pipeline caps\n'
                'extreme values at the 99th percentile per column.\n\n'
                'Columns capped:\n'
                '  FACTURES:  montant_ttc, montant_remise, pu\n'
                '  PROJETS:    montant, besoin_accorde\n\n'
                'Method: df[col].clip(upper=df[col].quantile(0.99))\n\n'
                'Only numeric columns with valid quantiles are capped.\n'
                'Each capping is counted and logged in the report.')
add_text(slide, Inches(0.8), Inches(2.4), Inches(5.5), Inches(2.0),
         outlier_info, size=11, color=GRAY)

# Cleaning report
add_shape(slide, Inches(6.8), Inches(1.8), Inches(6.0), Inches(2.8), CARD_BG)
add_shape(slide, Inches(6.8), Inches(1.8), Inches(6.0), Inches(0.05), PRIMARY)
add_text(slide, Inches(7.1), Inches(2.0), Inches(5.5), Inches(0.3),
         'Cleaning Audit Report', size=17, color=BLACK, bold=True)

report_info = ('Every cleaning pass produces a JSON report comparing before/after:\n\n'
               '{\n'
               '  "run_timestamp": "2026-07-22T10:30:00",\n'
               '  "tables": {\n'
               '    "factures": {\n'
               '      "rows_before": 546409,\n'
               '      "rows_after": 546409,\n'
               '      "columns": {\n'
               '        "montant": {\n'
               '          "missing_before": 1250,\n'
               '          "missing_after": 0,\n'
               '          "filled": 1250\n'
               '        },\n'
               '        "montant_timbre": {"note": "dropped"}\n'
               '      },\n'
               '      "rows_dropped": 0\n'
               '    }\n'
               '  }\n'
               '}\n\n'
               'This gives the commercial team full transparency\n'
               'into what changed in their data.')
add_text(slide, Inches(7.1), Inches(2.4), Inches(5.5), Inches(2.0),
         report_info, size=8, color=GRAY)

# Clean data stats at bottom
add_shape(slide, Inches(0.5), Inches(4.9), Inches(12.3), Inches(2.0), CARD_BG)
add_shape(slide, Inches(0.5), Inches(4.9), Inches(12.3), Inches(0.04), SECONDARY)
add_text(slide, Inches(0.8), Inches(5.05), Inches(12), Inches(0.3),
         'Cleaning Philosophy', size=16, color=BLACK, bold=True)

philosophy = ('- Keep ALL records: Blocked clients and cancelled invoices are retained for segmentation (flagged).\n'
              '  Only the revenue model filters out cancelled invoices to avoid distorting forecasts.\n'
              '- Default to 0 for null quantities: In this domain, null means "no delivery" — not "unknown".\n'
              '- Use median for unit prices: PU is genuinely unknown when missing; median avoids outlier bias.\n'
              '- Drop columns, not data: Columns that don\'t add signal (timbre, fact_bonus) are dropped '
              'rather than forcing the team to maintain them.\n'
              '- Log everything: The cleaning report is an auditable artifact showing exactly what changed.')
add_text(slide, Inches(0.8), Inches(5.4), Inches(11.5), Inches(1.3),
         philosophy, size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 8: CLIENT FEATURE ENGINEERING
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'FEATURES', 'Client-Level Feature Engineering', 'Building one-row-per-client features from invoices, projects, and demographics')

# Feature categories chart
feat_chart = os.path.join(ASSETS, 'chart_features_categories.png')
if os.path.exists(feat_chart):
    add_img(slide, feat_chart, Inches(0.3), Inches(1.8), width=Inches(7.0), height=Inches(3.0))

# RFM breakdown on right
add_shape(slide, Inches(7.5), Inches(1.8), Inches(5.3), Inches(3.0), CARD_BG)
add_shape(slide, Inches(7.5), Inches(1.8), Inches(5.3), Inches(0.05), PRIMARY)
add_text(slide, Inches(7.8), Inches(2.0), Inches(4.8), Inches(0.3),
         'RFM Score Components', size=16, color=BLACK, bold=True)

rfm_details = ('R — Recency\n'
               '  Months since last invoice date\n'
               '  Calculated: (now - max(date_facture)) / 30\n\n'
               'F — Frequency\n'
               '  Invoice count / active period (months)\n'
               '  Active period: last_invoice - first_invoice\n\n'
               'M — Monetary\n'
               '  Total revenue (sum of montant_ttc)\n'
               '  Average invoice amount\n'
               '  Total remise (discounts given)\n\n'
               'Plus: Volume by form (SAC/VRAC/CLINKER)\n'
               '  Payment behavior (% cash vs credit)\n'
               '  Project metrics (count, budget, delivery_ratio)')
add_text(slide, Inches(7.8), Inches(2.4), Inches(4.8), Inches(2.2),
         rfm_details, size=9, color=GRAY)

# Value Tiers at bottom
add_shape(slide, Inches(0.5), Inches(5.0), Inches(12.3), Inches(1.9), CARD_BG)
add_shape(slide, Inches(0.5), Inches(5.0), Inches(12.3), Inches(0.04), ACCENT1)
add_text(slide, Inches(0.8), Inches(5.15), Inches(12), Inches(0.25),
         'Value Tier Assignment', size=15, color=BLACK, bold=True)

tiers = [
    ('Platinum', 'Top 10%', 'Highest lifetime\nrevenue clients', PRIMARY),
    ('Gold', 'Next 20%', 'Strong consistent\nrevenue stream', ACCENT4),
    ('Silver', 'Next 30%', 'Moderate value\nwith growth potential', ACCENT1),
    ('Bronze', 'Bottom 40%', 'Lowest revenue\nor new/inactive', GRAY),
]
for i, (tier, pct, desc, color) in enumerate(tiers):
    x = Inches(0.6 + i * 3.15)
    add_shape(slide, x, Inches(5.55), Inches(2.8), Inches(0.04), color)
    add_text(slide, x, Inches(5.65), Inches(2.8), Inches(0.25),
             f'{tier}  ({pct})', size=12, color=color, bold=True)
    add_text(slide, x, Inches(5.95), Inches(2.8), Inches(0.5),
             desc, size=10, color=GRAY)

# Tier assignment method
add_text(slide, Inches(0.8), Inches(6.3), Inches(11.5), Inches(0.5),
         'Method: Clients sorted by total_revenue descending. Percentile rank determines tier.\n'
         'Tier stored as feature column in client_features.parquet for segmentation and discount models.',
         size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 9: TIME-SERIES FEATURE ENGINEERING
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'FEATURES', 'Time-Series Feature Engineering', 'Monthly aggregation, revenue allocation by form, lag features, and rolling statistics')

# Process flow
add_text(slide, Inches(0.8), Inches(1.8), Inches(5.5), Inches(0.3),
         'Monthly Aggregation Pipeline', size=18, color=BLACK, bold=True)

ts_steps = [
    ('Filter\nInvoices', 'Keep only non-cancelled\n(annulle != 1)\n~500K invoices', PRIMARY),
    ('Monthly\nGroupBy', 'Aggregate by month\nRevenue, volume,\nclient count, invoices', SECONDARY),
    ('Revenue by\nForm', 'Proportional allocation\nSAC/VRAC/CLINKER\nbased on volume ratio', ACCENT1),
    ('Lag\nFeatures', 't-1, t-3, t-6, t-12\nFor total + each form\nrevenue_lag_{n}m', ACCENT3),
    ('Rolling\nStats', '3M & 6M moving avg\nRevenue std dev\nCalendar: month/quarter/year', ACCENT4),
]

for i, (title, desc, color) in enumerate(ts_steps):
    x = Inches(0.4 + i * 2.55)
    y = Inches(2.3)

    if i > 0:
        arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x - Inches(0.5), y + Inches(0.5), Inches(0.45), Inches(0.2))
        arr.fill.solid(); arr.fill.fore_color.rgb = GRAY; arr.line.fill.background()

    card = add_round(slide, x, y, Inches(2.15), Inches(2.3), CARD_BG)
    add_shape(slide, x, y, Inches(2.15), Inches(0.05), color)
    add_text(slide, x + Inches(0.1), y + Inches(0.15), Inches(1.95), Inches(0.4),
             title, size=10, color=BLACK, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, x + Inches(0.1), y + Inches(0.7), Inches(1.95), Inches(1.3),
             desc, size=8.5, color=GRAY, align=PP_ALIGN.CENTER)

# Revenue allocation formula
add_shape(slide, Inches(0.5), Inches(4.9), Inches(6.0), Inches(1.8), CARD_BG)
add_shape(slide, Inches(0.5), Inches(4.9), Inches(6.0), Inches(0.04), SECONDARY)
add_text(slide, Inches(0.8), Inches(5.0), Inches(5.5), Inches(0.25),
         'Revenue Allocation Logic', size=13, color=BLACK, bold=True)
allocation_text = ('Each invoice has a MONTANT_TTC (total amount) and\n'
                   'quantity columns for each delivery form.\n\n'
                   'Form revenue = MONTANT_TTC x (form_volume / total_volume)\n\n'
                   'Example:\n'
                   '  qt_sac=100, qt_vrac=50, MONTANT_TTC=15,000\n'
                   '  sac_revenue = 15,000 x (100/150) = 10,000\n'
                   '  vrac_revenue = 15,000 x (50/150) = 5,000\n\n'
                   'If total_volume == 0: revenue split evenly (33% each)')
add_text(slide, Inches(0.8), Inches(5.3), Inches(5.5), Inches(1.3),
         allocation_text, size=9, color=GRAY)

# Lag features detail
add_shape(slide, Inches(6.8), Inches(4.9), Inches(6.0), Inches(1.8), CARD_BG)
add_shape(slide, Inches(6.8), Inches(4.9), Inches(6.0), Inches(0.04), ACCENT3)
add_text(slide, Inches(7.1), Inches(5.0), Inches(5.5), Inches(0.25),
         'Lag & Rolling Features Generated', size=13, color=BLACK, bold=True)
lag_text = ('For each lag window (1, 3, 6, 12 months):\n'
            '  revenue_lag_{n}m\n'
            '  sac_lag_{n}m\n'
            '  vrac_lag_{n}m\n'
            '  clinker_lag_{n}m\n\n'
            'Rolling statistics (3 and 6 months):\n'
            '  revenue_ma_{n}m  (moving average)\n'
            '  revenue_std_{n}m (moving std dev)\n\n'
            'Calendar features:\n'
            '  month_num (1-12), quarter (1-4), year')
add_text(slide, Inches(7.1), Inches(5.3), Inches(5.5), Inches(1.3),
         lag_text, size=9, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 10: THE FEATURE STORE
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'STORE', 'The Feature Store — Parquet Files', 'Engineered features saved as columnar Parquet files, ready for ML model consumption')

# Feature store diagram
store_diagram = os.path.join(ASSETS, 'diagram_feature_store.png')
if os.path.exists(store_diagram):
    add_img(slide, store_diagram, Inches(0.5), Inches(1.8), width=Inches(7.5), height=Inches(2.0))

# Feature store location
add_shape(slide, Inches(0.5), Inches(4.0), Inches(12.3), Inches(3.0), CARD_BG)
add_shape(slide, Inches(0.5), Inches(4.0), Inches(12.3), Inches(0.04), PRIMARY)
add_text(slide, Inches(0.8), Inches(4.15), Inches(5.5), Inches(0.3),
         'Feature Store Schema', size=16, color=BLACK, bold=True)

store_details = [
    ('client_features.parquet', '~81 features', '1 row per client',
     'RFM scores, volume metrics, payment behavior,\ndemographics, value tier, project summaries',
     PRIMARY),
    ('monthly_totals.parquet', '~45 features', '1 row per month',
     'Total + per-form revenues, volume counts,\nlag features (t-1,3,6,12), rolling MA/STD,\nmonth/quarter/year, active clients count',
     SECONDARY),
    ('discount_history.parquet', '~8 features', '1 row per discount event',
     'Client ID, date, base amount, remise amount,\ndiscount rate (%), inferred delivery form',
     ACCENT1),
    ('project_features.parquet', '~15 features', '1 row per project',
     'Budget vs actual, completion ratio, duration,\ndelay status, segment, wilaya',
     ACCENT3),
]

for i, (name, feat_count, gran, desc, color) in enumerate(store_details):
    y = Inches(4.5 + i * 0.6)
    add_shape(slide, Inches(0.8), y, Inches(0.03), Inches(0.5), color)
    add_text(slide, Inches(1.0), y - Inches(0.02), Inches(2.5), Inches(0.25),
             name, size=10, color=color, bold=True)
    add_text(slide, Inches(3.5), y - Inches(0.02), Inches(1.5), Inches(0.25),
             f'{feat_count} | {gran}', size=8, color=GRAY)
    add_text(slide, Inches(1.0), y + Inches(0.22), Inches(11), Inches(0.3),
             desc, size=9, color=GRAY)

# Why Parquet note on right
add_shape(slide, Inches(6.8), Inches(4.0), Inches(5.5), Inches(3.0), CARD_BG)
add_shape(slide, Inches(6.8), Inches(4.0), Inches(5.5), Inches(0.04), ACCENT4)
add_text(slide, Inches(7.1), Inches(4.15), Inches(5), Inches(0.3),
         'Why Parquet?', size=16, color=BLACK, bold=True)

parquet_reasons = ('1. Columnar Storage\n'
                   '   Reads only the columns needed —\n'
                   '   much faster than row-based CSV\n\n'
                   '2. Compression\n'
                   '   Snappy compression by default.\n'
                   '   70-80% smaller than equivalent CSV\n\n'
                   '3. Schema Preservation\n'
                   '   Column types, nullability, and\n'
                   '   metadata travel with the file\n\n'
                   '4. pandas Native\n'
                   '   df.to_parquet() / pd.read_parquet()\n'
                   '   Zero-config integration\n\n'
                   '5. ML-Ready\n'
                   '   Directly consumed by XGBoost,\n'
                   '   scikit-learn, and Prophet\n'
                   '   without any further processing')
add_text(slide, Inches(7.1), Inches(4.5), Inches(5), Inches(2.3),
         parquet_reasons, size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 11: FEATURE USAGE BY MODELS
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'USAGE', 'How Models Consume the Feature Store', 'Which models read which feature files, and how they use them')

# Model consumption diagram
models_usage = [
    ('Revenue Prediction\nProphet + XGBoost', 'monthly_totals.parquet', 'all features',
     'Time-series features, lags,\nrolling stats, calendar\nfor 3-month forecast', PRIMARY),
    ('Client Segmentation\nRFM + K-Means', 'client_features.parquet', 'all features',
     'RFM scores, demographics,\npayment behavior for\nvalue tiers + clusters', ACCENT3),
    ('Discount Recommendation\nXGBoost + Optimization', 'client_features.parquet\ndiscount_history.parquet\n+ revenue forecast output', 'selected features',
     'Client tier, behavioral cluster,\nhistorical discount rates,\nrevenue forecast as input', SECONDARY),
]

for i, (model, source, scope, usage, color) in enumerate(models_usage):
    y = Inches(1.8 + i * 1.7)
    add_shape(slide, Inches(0.5), y, Inches(12.3), Inches(1.5), CARD_BG)
    add_shape(slide, Inches(0.5), y, Inches(0.06), Inches(1.5), color)

    # Model name
    add_text(slide, Inches(0.8), y + Inches(0.1), Inches(3.0), Inches(0.5),
             model, size=13, color=color, bold=True)

    # Source files
    add_text(slide, Inches(0.8), y + Inches(0.7), Inches(3.0), Inches(0.3),
             'Source: ' + source, size=9, color=GRAY)

    # Scope badge
    scope_badge = add_round(slide, Inches(4.2), y + Inches(0.15), Inches(1.2), Inches(0.3), color)
    stf = scope_badge.text_frame; sp = stf.paragraphs[0]; sp.text = scope
    sp.font.size = Pt(8); sp.font.color.rgb = WHITE; sp.font.bold = True; sp.alignment = PP_ALIGN.CENTER

    # Usage detail
    add_text(slide, Inches(4.2), y + Inches(0.55), Inches(4.0), Inches(0.8),
             usage, size=10, color=GRAY)

    # Visual: arrow showing dependency
    if i == 2:  # Discount model depends on others
        add_text(slide, Inches(8.5), y + Inches(0.2), Inches(4.0), Inches(1.0),
                 '⤷ Receives revenue forecast\n   from Model 1 as a feature\n'
                 '⤷ Receives client tier/cluster\n   from Model 2 for bounds',
                 size=9, color=ACCENT2)

# Feature count summary
add_shape(slide, Inches(0.5), Inches(6.7), Inches(12.3), Inches(0.35), RGBColor(0xef,0xf0,0xf3))
add_text(slide, Inches(0.8), Inches(6.7), Inches(12), Inches(0.35),
         'Total: ~150+ engineered features across 4 Parquet files  |  Feature store location: ml_pipeline/feature_store/  |  Regenerated on each full pipeline run',
         size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 12: END-TO-END DATA FLOW
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_header(slide, 'FLOW', 'End-to-End Data Flow', 'How data moves from Oracle DB to ML models with full traceability')

# Full flow
levels = [
    ('ORACLE\nVENTEPROD DB', '24 tables:\nCLIENT, FACTURE,\nCOMMANDE, PROJET,\nPROGRAMME, REMISES,\nSECTEUR, SEGMENT...', PRIMARY),
    ('CSV\nEXPORT', '17 semicolon\ndelimited files\nDate-filtered\n(>= 2020-01-01)', ACCENT1),
    ('CLEANING\n& PARSING', 'load_csv() ->\nrename -> parse\n-> clean_all() ->\ncap outliers ->\nclean report', SECONDARY),
    ('CLIENT\nFEATURES', 'build_client_features()\nRFM, volume, payment,\ntiers, demographics\n-> client_features.parquet', ACCENT3),
    ('TIME-SERIES\nFEATURES', 'build_monthly_totals()\nAggregate, lags,\nrolling stats\n-> monthly_totals.parquet', ACCENT4),
    ('ML\nMODELS', 'Revenue forecast\nClient segmentation\nDiscount recs\n(features consumed\nas Parquet)', ACCENT2),
]

for i, (level, desc, color) in enumerate(levels):
    x = Inches(0.3 + i * 2.2)
    y = Inches(2.0)

    if i > 0:
        arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x - Inches(0.5), y + Inches(1.2), Inches(0.45), Inches(0.25))
        arr.fill.solid(); arr.fill.fore_color.rgb = GRAY; arr.line.fill.background()

    card = add_round(slide, x, y, Inches(1.85), Inches(3.0), CARD_BG)
    add_shape(slide, x, y, Inches(1.85), Inches(0.05), color)

    # Level name
    lvl_badge = add_round(slide, x + Inches(0.15), y + Inches(0.15), Inches(1.55), Inches(0.6), color)
    ltf = lvl_badge.text_frame; lp = ltf.paragraphs[0]; lp.text = level
    lp.font.size = Pt(9); lp.font.color.rgb = WHITE; lp.font.bold = True; lp.alignment = PP_ALIGN.CENTER

    add_text(slide, x + Inches(0.1), y + Inches(0.9), Inches(1.65), Inches(1.8),
             desc, size=8, color=GRAY, align=PP_ALIGN.CENTER)

# Bottom reference
add_shape(slide, Inches(0.5), Inches(5.3), Inches(12.3), Inches(1.6), CARD_BG)
add_shape(slide, Inches(0.5), Inches(5.3), Inches(12.3), Inches(0.04), PRIMARY)
add_text(slide, Inches(0.8), Inches(5.45), Inches(12), Inches(0.3),
         'Data Flow Through the Pipeline (as implemented in code)', size=15, color=BLACK, bold=True)

code_flow = ("run_full_pipeline():\n"
             "  1. load_all_csvs(DATA_DIR)       # returns dict of 17 DataFrames\n"
             "  2. clean_and_report(tables)       # returns (cleaned_dict, report_json)\n"
             "  3. build_client_features(tables)   # -> feature_store/client_features.parquet\n"
             "  4. build_monthly_totals(tables)    # -> feature_store/monthly_totals.parquet\n"
             "  5. build_discount_history(tables)  # -> feature_store/discount_history.parquet\n"
             "  6. run_revenue_pipeline(monthly)   # consumes monthly_totals\n"
             "  7. run_segmentation(client_feats)  # consumes client_features\n"
             "  8. run_discount_pipeline(...)      # consumes client + history + revenue forecast")

add_text(slide, Inches(0.8), Inches(5.75), Inches(7.5), Inches(1.0),
         code_flow, size=9, color=BLACK)

# Key files path
add_text(slide, Inches(9.0), Inches(5.75), Inches(3.5), Inches(0.9),
         'Output locations:\nml_pipeline/feature_store/\nml_pipeline/outputs/\nml_pipeline/models_saved/',
         size=9, color=SECONDARY, bold=True)

add_footer(slide)


# ===========================
# SLIDE 13: SUMMARY
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, DARK_BG)

add_text(slide, Inches(1.5), Inches(1.5), Inches(10), Inches(0.8),
         'KEY TAKEAWAYS', size=40, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
add_shape(slide, Inches(5.5), Inches(2.5), Inches(2.3), Inches(0.04), PRIMARY)

takeaways = [
    ('Data Collection', '20+ Oracle tables extracted via\nsafe read-only SQL queries\ninto 17 semicolon CSV files', PRIMARY),
    ('Data Loading', 'Standardized pipeline: sep=";"\n-> column rename -> date parse\n-> numeric conversion', ACCENT1),
    ('Data Cleaning', 'Rule-based null filling + median\nimputation + outlier capping\nwith full audit report', SECONDARY),
    ('Feature Engineering', '~81 client features (RFM + tiers)\n~45 time-series features (lags)\n150+ features total', ACCENT3),
    ('Feature Store', '4 Parquet files compressed\nwith schema preservation,\ndirectly ML-ready', ACCENT4),
    ('Model Ready', 'Features consumed by Prophet,\nXGBoost, K-Means, scikit-learn\nwithout further processing', ACCENT2),
]

for i, (title, desc, color) in enumerate(takeaways):
    col = i % 3
    row = i // 3
    x = Inches(0.8 + col * 4.1)
    y = Inches(3.0 + row * 1.9)

    card = add_round(slide, x, y, Inches(3.7), Inches(1.6), RGBColor(0x1a, 0x2d, 0x4a))
    add_shape(slide, x, y, Inches(3.7), Inches(0.04), color)
    add_text(slide, x + Inches(0.2), y + Inches(0.15), Inches(3.3), Inches(0.3),
             title, size=14, color=color, bold=True)
    add_text(slide, x + Inches(0.2), y + Inches(0.55), Inches(3.3), Inches(0.8),
             desc, size=10, color=RGBColor(0x9c, 0xa3, 0xaf))

add_shape(slide, Inches(0), Inches(6.8), Inches(13.333), Inches(0.7), RGBColor(0x0d, 0x1b, 0x2e))
add_text(slide, Inches(0.8), Inches(6.9), Inches(12), Inches(0.4),
         'Data pipeline powering 3 ML models: Revenue Prediction | Client Segmentation | Discount Recommendation',
         size=11, color=RGBColor(0x6b, 0x72, 0x80), align=PP_ALIGN.CENTER)


# ===========================
# SLIDE 14: THANK YOU
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, DARK_BG)
add_shape(slide, Inches(0), Inches(0), Inches(13.333), Inches(7.5), DARK_BG)

add_text(slide, Inches(1.5), Inches(2.2), Inches(10), Inches(1.0),
         'Thank You', size=60, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
add_shape(slide, Inches(5.5), Inches(3.4), Inches(2.3), Inches(0.04), PRIMARY)

add_text(slide, Inches(1.5), Inches(3.7), Inches(10), Inches(0.6),
         'GICA Internship — Data Pipeline Deep Dive', size=22, color=RGBColor(0x9c, 0xa3, 0xaf), align=PP_ALIGN.CENTER)

tags = ['Python', 'pandas', 'NumPy', 'Oracle SQL', 'Parquet', 'Feature Store', 'ETL', 'Data Pipeline']
for i, tag in enumerate(tags):
    x = Inches(1.5 + i * 1.35)
    y = Inches(4.6)
    ts = add_round(slide, x, y, Inches(1.2), Inches(0.4), RGBColor(0x1a, 0x40, 0x6e))
    tf = ts.text_frame; tp = tf.paragraphs[0]; tp.text = tag
    tp.font.size = Pt(10); tp.font.color.rgb = RGBColor(0x9c, 0xa3, 0xaf); tp.alignment = PP_ALIGN.CENTER

add_text(slide, Inches(1.5), Inches(5.4), Inches(10), Inches(0.4),
         'Questions & Discussion', size=16, color=GRAY, align=PP_ALIGN.CENTER)

add_shape(slide, Inches(0), Inches(6.8), Inches(13.333), Inches(0.7), RGBColor(0x0d, 0x1b, 0x2e))
add_text(slide, Inches(0.8), Inches(6.9), Inches(5), Inches(0.4),
         'July 2026', size=11, color=RGBColor(0x6b, 0x72, 0x80))
add_text(slide, Inches(8), Inches(6.9), Inches(5), Inches(0.4),
         'GICA - Groupe des Ciments d\'Algerie', size=11, color=RGBColor(0x6b, 0x72, 0x80), align=PP_ALIGN.RIGHT)


# ===== SAVE =====
output_path = 'GICA_Data_Pipeline_Deep_Dive.pptx'
prs.save(output_path)
import os as _os
fsize = _os.path.getsize(output_path)
print(f'Saved: {output_path}')
print(f'Slides: {len(prs.slides)}')
print(f'Size: {fsize / 1024:.1f} KB')
