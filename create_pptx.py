from pptx import Presentation
from pptx.util import Inches, Pt, Emu, Cm
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR_TYPE
import os

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

# === Color Palette ===
BLACK = RGBColor(0x1f, 0x29, 0x37)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PRIMARY = RGBColor(0x1a, 0x56, 0xdb)
SECONDARY = RGBColor(0x0e, 0x9f, 0x6e)
ACCENT1 = RGBColor(0xf5, 0x9e, 0x0b)
ACCENT2 = RGBColor(0xe0, 0x24, 0x5c)
ACCENT3 = RGBColor(0x8b, 0x5c, 0xf6)
ACCENT4 = RGBColor(0x06, 0xb6, 0xd4)
LIGHT_BG = RGBColor(0xfa, 0xfa, 0xfa)
GRAY = RGBColor(0x6b, 0x72, 0x80)
LIGHT_GRAY = RGBColor(0xe5, 0xe7, 0xeb)
DARK_BG = RGBColor(0x11, 0x1f, 0x33)

ASSETS = 'presentation_assets'

# === Helper Functions ===
def add_bg(slide, color=DARK_BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_shape(slide, left, top, width, height, color, opacity=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    if opacity is not None:
        from lxml import etree
        solidFill = shape.fill._fill
        # shape.fill.fore_color doesn't support alpha in pptx directly, skip for now
    return shape

def add_rounded_rect(slide, left, top, width, height, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape

def add_text_box(slide, left, top, width, height, text, font_size=14, color=WHITE, bold=False, alignment=PP_ALIGN.LEFT, font_name='Calibri'):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def add_para(text_frame, text, font_size=14, color=WHITE, bold=False, alignment=PP_ALIGN.LEFT, space_before=Pt(4)):
    p = text_frame.add_paragraph()
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = 'Calibri'
    p.alignment = alignment
    p.space_before = space_before
    return p

def add_image(slide, path, left, top, width=None, height=None):
    if os.path.exists(path):
        if width and height:
            slide.shapes.add_picture(path, left, top, width, height)
        elif width:
            slide.shapes.add_picture(path, left, top, width=width)
        elif height:
            slide.shapes.add_picture(path, left, top, height=height)
        else:
            slide.shapes.add_picture(path, left, top)

def add_accent_bar(slide, left, top, width, height, color=PRIMARY):
    return add_shape(slide, left, top, width, height, color)

def add_phase_header(slide, phase_num, title, subtitle=''):
    # Top bar
    add_shape(slide, Inches(0), Inches(0), Inches(13.333), Inches(1.6), DARK_BG)
    # Accent line
    add_shape(slide, Inches(0), Inches(1.6), Inches(13.333), Inches(0.06), PRIMARY)

    # Phase badge
    badge = add_rounded_rect(slide, Inches(0.6), Inches(0.3), Inches(1.2), Inches(0.45), PRIMARY)
    tf = badge.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.text = f'PHASE {phase_num}'
    p.font.size = Pt(13)
    p.font.color.rgb = WHITE
    p.font.bold = True
    p.font.name = 'Calibri'
    p.alignment = PP_ALIGN.CENTER
    tf.paragraphs[0].space_before = Pt(0)
    tf.paragraphs[0].space_after = Pt(0)
    badge.text_frame.margin_top = Pt(2)
    badge.text_frame.margin_bottom = Pt(2)

    # Title
    add_text_box(slide, Inches(2.0), Inches(0.2), Inches(10), Inches(0.6), title, font_size=32, color=WHITE, bold=True)

    if subtitle:
        add_text_box(slide, Inches(2.0), Inches(0.85), Inches(10), Inches(0.5), subtitle, font_size=16, color=RGBColor(0x9c, 0xa3, 0xaf))

def add_footer(slide, text='GICA Internship - Commercial AI Pipeline'):
    add_shape(slide, Inches(0), Inches(7.2), Inches(13.333), Inches(0.3), DARK_BG)
    add_text_box(slide, Inches(0.6), Inches(7.2), Inches(12), Inches(0.3), text, font_size=9, color=RGBColor(0x9c, 0xa3, 0xaf))

def add_card(slide, left, top, width, height, title, body, icon_path=None, card_color=PRIMARY, title_color=None):
    # Card background
    card = add_rounded_rect(slide, left, top, width, height, RGBColor(0xFF, 0xFF, 0xFF))
    card.shadow.inherit = False

    # Colored top border
    add_shape(slide, left + Inches(0.15), top, width - Inches(0.3), Inches(0.06), card_color)

    # Icon
    if icon_path and os.path.exists(icon_path):
        add_image(slide, icon_path, left + Inches(0.25), top + Inches(0.25), width=Inches(0.5), height=Inches(0.5))

    # Title
    title_top = top + Inches(0.25) if not icon_path else top + Inches(0.85)
    add_text_box(slide, left + Inches(0.25), title_top, width - Inches(0.5), Inches(0.4),
                 title, font_size=15, color=DARK_BG if title_color is None else title_color, bold=True)

    # Body
    add_text_box(slide, left + Inches(0.25), title_top + Inches(0.45), width - Inches(0.5), height - Inches(1.0),
                 body, font_size=11, color=GRAY)


# ===========================
# SLIDE 1: TITLE SLIDE
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank
add_bg(slide, DARK_BG)

# Large decorative gradient-like overlay shapes
add_shape(slide, Inches(0), Inches(0), Inches(13.333), Inches(7.5), DARK_BG)
add_shape(slide, Inches(0), Inches(0), Inches(6), Inches(7.5), RGBColor(0x14, 0x2d, 0x4a))

# Decorative circles
for cx, cy, sz, clr in [(Inches(11), Inches(5.5), Inches(3.5), RGBColor(0x1a, 0x40, 0x6e)),
                          (Inches(12.5), Inches(1.5), Inches(2.5), RGBColor(0x0e, 0x6f, 0x4e))]:
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx, cy, sz, sz)
    c.fill.solid()
    c.fill.fore_color.rgb = clr
    c.line.fill.background()

# Accent bar on left
add_shape(slide, Inches(0.8), Inches(2.8), Inches(0.08), Inches(2.5), PRIMARY)

# Main title
add_text_box(slide, Inches(1.3), Inches(2.0), Inches(8), Inches(0.8),
             'COMMERCIAL AI PIPELINE', font_size=48, color=WHITE, bold=True)
add_text_box(slide, Inches(1.3), Inches(2.8), Inches(8), Inches(0.6),
             'Revenue Forecasting  |  Client Segmentation  |  Discount Optimization', font_size=18, color=RGBColor(0x9c, 0xa3, 0xaf))

# Divider
add_shape(slide, Inches(1.3), Inches(3.7), Inches(3), Inches(0.04), PRIMARY)

# Subtitle info
add_text_box(slide, Inches(1.3), Inches(4.0), Inches(6), Inches(0.5),
             'GICA Group Internship Project', font_size=28, color=ACCENT1, bold=True)
add_text_box(slide, Inches(1.3), Inches(4.6), Inches(6), Inches(0.4),
             'End-to-end Machine Learning Pipeline for Commercial Decision Support', font_size=14, color=RGBColor(0x9c, 0xa3, 0xaf))
add_text_box(slide, Inches(1.3), Inches(5.0), Inches(6), Inches(0.4),
             'Python  |  scikit-learn  |  XGBoost  |  Prophet  |  Streamlit  |  Docker', font_size=13, color=RGBColor(0x6b, 0x72, 0x80))

# Show project icon if available
icon = os.path.join(ASSETS, 'ml_pipeline_icon.png')
if os.path.exists(icon):
    add_image(slide, icon, Inches(9.5), Inches(2.5), width=Inches(2.5), height=Inches(2.5))

# Bottom bar
add_shape(slide, Inches(0), Inches(6.8), Inches(13.333), Inches(0.7), RGBColor(0x0d, 0x1b, 0x2e))
add_text_box(slide, Inches(0.8), Inches(6.9), Inches(5), Inches(0.4),
             'July 2026', font_size=12, color=RGBColor(0x6b, 0x72, 0x80))
add_text_box(slide, Inches(8), Inches(6.9), Inches(5), Inches(0.4),
             'GICA - Groupe des Ciments d Algerie', font_size=12, color=RGBColor(0x6b, 0x72, 0x80), alignment=PP_ALIGN.RIGHT)


# ===========================
# SLIDE 2: PROJECT OVERVIEW
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'INTRO', 'Project Overview', 'A modular ML pipeline powering three commercial AI models')

# Architecture diagram
arch = os.path.join(ASSETS, 'diagram_architecture.png')
if os.path.exists(arch):
    add_image(slide, arch, Inches(0.8), Inches(2.0), width=Inches(11.7), height=Inches(4.8))

# Three model labels at bottom
models = [
    ('Revenue Prediction', 'Time-series forecast\nProphet + XGBoost Ensemble\n3-month horizon', PRIMARY),
    ('Client Segmentation', 'RFM Scoring + K-Means\nValue tiers & behavioral\nclusters (4-6 clusters)', ACCENT3),
    ('Discount Recommendation', 'XGBoost + Optimization\nPer-client discount range\nwith confidence', SECONDARY),
]

for i, (title, desc, color) in enumerate(models):
    x = Inches(0.8 + i * 4.1)
    card = add_rounded_rect(slide, x, Inches(5.8), Inches(3.8), Inches(1.2), WHITE)
    add_shape(slide, x, Inches(5.8), Inches(3.8), Inches(0.05), color)
    add_text_box(slide, x + Inches(0.2), Inches(5.9), Inches(3.4), Inches(0.3), title, font_size=13, color=DARK_BG, bold=True)
    add_text_box(slide, x + Inches(0.2), Inches(6.25), Inches(3.4), Inches(0.6), desc, font_size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 3: PHASE 1 - DATA COLLECTION
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 1, 'Data Collection', 'Sourcing commercial data from the cement industry')

# Source data description
data_items = [
    ('Clients', 'Client master data with demographics:\nsector, nature, wilaya, status', 'data_icon'),
    ('Projects', 'Construction projects per client:\nbudgets, timelines, quantities', 'data_icon'),
    ('Orders', 'Commercial orders with delivery forms:\nSAC (bagged), VRAC (bulk), CLINKER', 'data_icon'),
    ('Invoices', 'Financial records with MONTANT_TTC:\nthe revenue target variable', 'chart_icon'),
    ('Products & Plans', 'Production plans (programmes)\nand product reference data', 'data_icon'),
    ('Discounts', 'Historical discount rules (remises)\nand rebate calculations (ristournes)', 'discount_icon'),
]

for i, (title, desc, icon_name) in enumerate(data_items):
    col = i % 3
    row = i // 3
    x = Inches(0.6 + col * 4.1)
    y = Inches(2.0 + row * 2.4)

    card = add_rounded_rect(slide, x, y, Inches(3.7), Inches(2.0), WHITE)
    add_shape(slide, x, y, Inches(3.7), Inches(0.05), PRIMARY if i < 3 else ACCENT3)

    icon_path = os.path.join(ASSETS, f'{icon_name}.png')
    if os.path.exists(icon_path):
        add_image(slide, icon_path, x + Inches(0.2), y + Inches(0.2), width=Inches(0.5), height=Inches(0.5))

    add_text_box(slide, x + Inches(0.2), y + Inches(0.8), Inches(3.3), Inches(0.3),
                 title, font_size=14, color=DARK_BG, bold=True)
    add_text_box(slide, x + Inches(0.2), y + Inches(1.15), Inches(3.3), Inches(0.7),
                 desc, font_size=10, color=GRAY)

# Data source summary at bottom
add_shape(slide, Inches(0.6), Inches(6.6), Inches(12.1), Inches(0.5), RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(6.65), Inches(12), Inches(0.4),
             'Data Format: Semi-colon delimited CSV  |  Encoding: UTF-8  |  Date Format: %Y-%m-%d %H:%M:%S.%f  |  10+ source tables',
             font_size=10, color=GRAY)
add_footer(slide)


# ===========================
# SLIDE 4: PHASE 2 - DATA PREPROCESSING
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,2, 'Data Preprocessing & Cleaning', 'Transforming raw CSV data into a clean, analysis-ready feature store')

# Flow diagram - preprocessing steps
steps = [
    ('Load CSVs', 'Read 10+ semicolon-\ndelimited files with\nstandardized schema', PRIMARY),
    ('Clean & Validate', 'Handle nulls, invalid\nrecords, type casting.\nKeep blocked clients.', SECONDARY),
    ('Feature Engineering', 'Client-level, time-series,\nand project-level\nfeature creation', ACCENT3),
    ('Feature Store', 'Parquet files + scalers\nready for model\nconsumption', ACCENT4),
]

for i, (title, desc, color) in enumerate(steps):
    x = Inches(0.8 + i * 3.15)
    y = Inches(2.2)

    # Arrow between steps
    if i > 0:
        ax = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x - Inches(0.6), y + Inches(0.7), Inches(0.5), Inches(0.3))
        ax.fill.solid()
        ax.fill.fore_color.rgb = RGBColor(0x9c, 0xa3, 0xaf)
        ax.line.fill.background()

    # Step box
    card = add_rounded_rect(slide, x, y, Inches(2.6), Inches(2.8), WHITE)
    add_shape(slide, x + Inches(0.3), y + Inches(0.3), Inches(2.0), Inches(0.06), color)

    # Step number
    num = add_rounded_rect(slide, x + Inches(0.9), y + Inches(0.5), Inches(0.7), Inches(0.5), color)
    tf = num.text_frame
    p = tf.paragraphs[0]
    p.text = str(i + 1)
    p.font.size = Pt(18)
    p.font.color.rgb = WHITE
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER
    num.text_frame.margin_top = Pt(2)

    add_text_box(slide, x + Inches(0.2), y + Inches(1.2), Inches(2.2), Inches(0.3),
                 title, font_size=14, color=DARK_BG, bold=True)
    add_text_box(slide, x + Inches(0.2), y + Inches(1.6), Inches(2.2), Inches(1.0),
                 desc, font_size=11, color=GRAY)

# Bottom details in cards
details = [
    ('Cleaning Rules', 'Quantity null -> 0\nAmount null -> 0\nIncorrect dates -> NaT'),
    ('Client Features', 'Recency, Frequency, Monetary\nVolume by form, Payment behavior\nStatus flags, Demographics'),
    ('Time-Series Features', 'Lags (t-1, t-3, t-6, t-12)\nRolling stats (3M, 6M)\nCalendar features, Trend slopes'),
]

for i, (title, body) in enumerate(details):
    x = Inches(0.8 + i * 4.1)
    add_text_box(slide, x, Inches(5.3), Inches(3.7), Inches(0.3),
                 title, font_size=12, color=DARK_BG, bold=True)
    add_text_box(slide, x, Inches(5.6), Inches(3.7), Inches(1.0),
                 body, font_size=10, color=GRAY)

# Footer status
add_shape(slide, Inches(0.6), Inches(6.6), Inches(12.1), Inches(0.5), RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(6.65), Inches(12), Inches(0.4),
             'Feature Store Output: client_features.parquet | monthly_totals.parquet | project_features.parquet | discount_history.parquet | scalers/',
             font_size=9, color=GRAY)
add_footer(slide)


# ===========================
# SLIDE 5: PHASE 3 - REVENUE PREDICTION (MODEL 1)
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,3, 'Revenue Prediction Model', 'Prophet + XGBoost Ensemble — 3-month revenue forecast by delivery form')

# Left: Description
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'How It Works', font_size=20, color=DARK_BG, bold=True)

desc_items = [
    ('Prophet (per delivery form)', 'Captures trend, weekly/monthly/quarterly\nseasonality with confidence intervals for\nSAC, VRAC, and CLINKER separately.'),
    ('XGBoost (shared regressor)', 'Feature-driven prediction using lag values,\nrolling statistics, client counts, active\nprojects, month indicators.'),
    ('Ensemble Layer', 'Learns optimal blend weights on holdout\nvalidation to combine Prophet + XGBoost\nfor maximum accuracy.'),
]

for i, (title, body) in enumerate(desc_items):
    y = Inches(2.5 + i * 1.4)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(1.0), PRIMARY if i == 0 else SECONDARY if i == 1 else ACCENT1)
    add_text_box(slide, Inches(1.1), y, Inches(5), Inches(0.3),
                 title, font_size=14, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.35), Inches(5), Inches(0.6),
                 body, font_size=11, color=GRAY)

# Right: Chart
chart = os.path.join(ASSETS, 'chart_revenue_forecast.png')
if os.path.exists(chart):
    add_image(slide, chart, Inches(6.5), Inches(1.8), width=Inches(6.2), height=Inches(3.2))

# Right-bottom: Feature importance
fi_chart = os.path.join(ASSETS, 'chart_feature_importance.png')
if os.path.exists(fi_chart):
    add_image(slide, fi_chart, Inches(7.0), Inches(5.0), width=Inches(5.5), height=Inches(2.0))

# Metrics stats
stats = [
    ('4 Targets', 'Total + SAC,\nVRAC, CLINKER'),
    ('3-Month', 'Forecasting\nHorizon'),
    ('Prophet', 'Trend +\nSeasonality'),
    ('XGBoost', 'Feature-Driven\nPrediction'),
]

for i, (val, label) in enumerate(stats):
    x = Inches(0.8 + i * 1.5)
    add_text_box(slide, x, Inches(5.8), Inches(1.3), Inches(0.3),
                 val, font_size=14, color=PRIMARY, bold=True)
    add_text_box(slide, x, Inches(6.1), Inches(1.3), Inches(0.4),
                 label, font_size=9, color=GRAY)

# Revenue by form chart
form_chart = os.path.join(ASSETS, 'chart_revenue_by_form.png')
if os.path.exists(form_chart):
    add_image(slide, form_chart, Inches(6.5), Inches(5.0), width=Inches(6.2), height=Inches(2.0))

add_footer(slide)


# ===========================
# SLIDE 6: PHASE 4 - CLIENT SEGMENTATION (MODEL 2)
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,4, 'Client Segmentation Model', 'Hybrid approach: RFM value tiers + K-Means behavioral clustering')

# Left approach
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'Segmentation Approach', font_size=20, color=DARK_BG, bold=True)

seg_items = [
    ('Layer 1: Value Tiers (Deterministic)', 'Platinum (top 10%) / Gold (next 20%) / Silver (next 30%) / Bronze (bottom 40%)\nBased on lifetime revenue, volume score, profitability, and growth trend'),
    ('Layer 2: Behavioral Clusters (Unsupervised)', 'K-Means clustering on frequency, avg invoice value, payment behavior,\ndelivery form preference, recency trend, revenue stability'),
    ('Hybrid Output', 'Each client gets BOTH a value tier and a behavioral cluster label\nfor richer targeting and more granular commercial actions'),
]

for i, (title, body) in enumerate(seg_items):
    y = Inches(2.5 + i * 1.3)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(1.0), ACCENT3 if i == 1 else PRIMARY)
    add_text_box(slide, Inches(1.1), y, Inches(5.5), Inches(0.3),
                 title, font_size=13, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.35), Inches(5.5), Inches(0.6),
                 body, font_size=10, color=GRAY)

# Right: Segmentation chart
seg_chart = os.path.join(ASSETS, 'chart_segmentation.png')
if os.path.exists(seg_chart):
    add_image(slide, seg_chart, Inches(6.2), Inches(1.8), width=Inches(6.5), height=Inches(3.2))

# Bottom: Cluster descriptions
clusters = [
    ('Platinum / High-Volume\nRegulars', '45% of clients', 'Stable, high-value\nlong-term partners', PRIMARY),
    ('Gold / Occasional\nBuyers', '28% of clients', 'Periodic large\nproject purchases', ACCENT4),
    ('Silver / At-Risk\nDeclining', '17% of clients', 'Volume dropping,\nneeds attention', ACCENT2),
    ('Bronze / New Low\nActivity', '10% of clients', 'New or infrequent\nbuyers', ACCENT1),
]

for i, (name, pct, desc, color) in enumerate(clusters):
    x = Inches(0.6 + i * 3.2)
    card = add_rounded_rect(slide, x, Inches(5.5), Inches(2.9), Inches(1.4), WHITE)
    add_shape(slide, x, Inches(5.5), Inches(2.9), Inches(0.05), color)
    add_text_box(slide, x + Inches(0.15), Inches(5.6), Inches(2.6), Inches(0.4),
                 name, font_size=11, color=DARK_BG, bold=True)
    add_text_box(slide, x + Inches(0.15), Inches(6.0), Inches(2.6), Inches(0.3),
                 pct, font_size=10, color=color, bold=True)
    add_text_box(slide, x + Inches(0.15), Inches(6.3), Inches(2.6), Inches(0.4),
                 desc, font_size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 7: PHASE 5 - DISCOUNT RECOMMENDATION (MODEL 3)
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,5, 'Discount Recommendation Model', 'XGBoost regressor + decision optimization layer — per-client discount suggestions')

# Left: Two-stage approach
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'Two-Stage Architecture', font_size=20, color=DARK_BG, bold=True)

# Stage 1
add_shape(slide, Inches(0.8), Inches(2.5), Inches(5.3), Inches(1.6), WHITE)
add_shape(slide, Inches(0.8), Inches(2.5), Inches(0.06), Inches(1.6), PRIMARY)
add_text_box(slide, Inches(1.1), Inches(2.55), Inches(5), Inches(0.25),
             'Stage 1: Expected Discount (XGBoost Regressor)', font_size=14, color=DARK_BG, bold=True)
add_text_box(slide, Inches(1.1), Inches(2.9), Inches(5), Inches(1.1),
             'Learns from historical discount patterns using:\n'
             '- Client value tier & behavioral cluster\n'
             '- Sector, nature, payment history\n'
             '- Project budget & completion ratio\n'
             '- Revenue forecast from Model 1 (feedback)\n'
             '- Target: Historical discount rate (MONTANT_REMISE / base)',
             font_size=10, color=GRAY)

# Stage 2
add_shape(slide, Inches(0.8), Inches(4.3), Inches(5.3), Inches(1.8), WHITE)
add_shape(slide, Inches(0.8), Inches(4.3), Inches(0.06), Inches(1.8), SECONDARY)
add_text_box(slide, Inches(1.1), Inches(4.35), Inches(5), Inches(0.25),
             'Stage 2: Optimization Layer', font_size=14, color=DARK_BG, bold=True)
add_text_box(slide, Inches(1.1), Inches(4.7), Inches(5), Inches(1.3),
             'Adjusts XGBoost prediction using learned bounds:\n'
             '- Min discount: 0% (no negative discounts)\n'
             '- Max discount: p95 of historical discounts per client tier\n'
             '- Volume incentive: +0.5% if revenue forecast below target\n'
             '- Retention boost: +1% if client trend is declining\n'
             '- All bounds emerge from data — no hardcoded business rules',
             font_size=10, color=GRAY)

# Right: Discount chart
discount_chart = os.path.join(ASSETS, 'chart_discount.png')
if os.path.exists(discount_chart):
    add_image(slide, discount_chart, Inches(6.2), Inches(1.8), width=Inches(6.5), height=Inches(3.5))

# Bottom: Key metrics
metrics = [
    ('Data-Driven', 'No hardcoded rules\nAll from historical data', PRIMARY),
    ('Per-Client', 'Individual discount rate\nwith range + confidence', SECONDARY),
    ('Profit-Aware', 'Balances volume vs\nmargin optimization', ACCENT1),
    ('Confidence Bounds', 'P95 upper bound\nprevents over-discounting', ACCENT2),
]

for i, (title, desc, color) in enumerate(metrics):
    x = Inches(0.8 + i * 3.15)
    add_text_box(slide, x, Inches(6.3), Inches(2.8), Inches(0.3),
                 title, font_size=13, color=color, bold=True)
    add_text_box(slide, x, Inches(6.6), Inches(2.8), Inches(0.4),
                 desc, font_size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 8: PHASE 6 - PIPELINE ORCHESTRATION & DEPLOYMENT
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,6, 'Pipeline Orchestration & Deployment', 'Docker containerization with automated execution flow')

# Left: Docker architecture
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'Docker Architecture', font_size=20, color=DARK_BG, bold=True)

# Service boxes
services = [
    ('ml-pipeline', 'Python 3.11 + dependencies\nPreprocessing → Feature Engineering\n→ All 3 models in sequence\nMounts: data/, outputs/, models_saved/', PRIMARY),
    ('streamlit-dashboard', 'Interactive web dashboard\nPort 8501\nReads latest outputs/\nReal-time visualizations', ACCENT4),
]

for i, (name, desc, color) in enumerate(services):
    y = Inches(2.5 + i * 1.5)
    card = add_rounded_rect(slide, Inches(0.8), y, Inches(5.3), Inches(1.3), WHITE)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(1.3), color)
    add_text_box(slide, Inches(1.1), y + Inches(0.1), Inches(2), Inches(0.3),
                 f'Service: {name}', font_size=14, color=color, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.45), Inches(4.8), Inches(0.7),
                 desc, font_size=10, color=GRAY)

# Execution flow
add_text_box(slide, Inches(0.8), Inches(5.6), Inches(5.5), Inches(0.3),
             'Execution Flow', font_size=14, color=DARK_BG, bold=True)

flow_steps = [
    ('Trigger', 'Docker run\nor Task Scheduler'),
    ('Preprocess', 'Load → Clean\n→ Features'),
    ('Segment', 'Client segmentation\n(parallel)'),
    ('Forecast', 'Revenue forecast\n(parallel)'),
    ('Discount', 'Discount recs\n(depends on 2a+2b)'),
    ('Export', 'CSV results\n→ outputs/'),
]

for i, (step, desc) in enumerate(flow_steps):
    x = Inches(0.6 + i * 2.05)
    y = Inches(5.95)

    # Arrow
    if i > 0:
        arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x - Inches(0.5), y + Inches(0.25), Inches(0.35), Inches(0.2))
        arr.fill.solid()
        arr.fill.fore_color.rgb = GRAY
        arr.line.fill.background()

    box = add_rounded_rect(slide, x, y, Inches(1.6), Inches(1.0), PRIMARY if i < 2 else ACCENT3 if i < 4 else SECONDARY)
    add_text_box(slide, x + Inches(0.05), y + Inches(0.1), Inches(1.5), Inches(0.25),
                 step, font_size=10, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, x + Inches(0.05), y + Inches(0.4), Inches(1.5), Inches(0.5),
                 desc, font_size=8, color=RGBColor(0xcf, 0xd8, 0xe6), alignment=PP_ALIGN.CENTER)

# Right: Volume mounts
mounts_text = 'Bind Mounts (Volumes)\n\n'
mounts_text += './data/:/app/data\nCompany drops CSV files here\n\n'
mounts_text += './outputs/:/app/outputs\nModel results land here\n\n'
mounts_text += './models_saved/:/app/models_saved\nPersisted model artifacts'

add_text_box(slide, Inches(7.2), Inches(2.0), Inches(5.5), Inches(0.3),
             'Deployment Schedule', font_size=20, color=DARK_BG, bold=True)

# Schedule card
add_shape(slide, Inches(7.2), Inches(2.5), Inches(5.5), Inches(3.8), WHITE)
add_shape(slide, Inches(7.2), Inches(2.5), Inches(0.06), Inches(3.8), SECONDARY)
add_text_box(slide, Inches(7.5), Inches(2.6), Inches(5), Inches(0.3),
             'Run Schedule', font_size=14, color=DARK_BG, bold=True)

schedule_items = [
    ('Full Pipeline', 'Monthly (or weekly if data refreshes frequently)', PRIMARY, 'All 3 models train + predict'),
    ('Quick Inference', 'On-demand (predict only, no retrain)', ACCENT4, 'Uses saved models for fast inference'),
    ('Dashboard', 'Always running', SECONDARY, 'Reads latest results from outputs/ volume'),
]

for i, (name, freq, color, detail) in enumerate(schedule_items):
    y = Inches(3.0 + i * 1.1)
    add_shape(slide, Inches(7.5), y, Inches(0.04), Inches(0.7), color)
    add_text_box(slide, Inches(7.8), y, Inches(4.5), Inches(0.25),
                 name, font_size=12, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(7.8), y + Inches(0.28), Inches(4.5), Inches(0.2),
                 freq, font_size=10, color=color, bold=True)
    add_text_box(slide, Inches(7.8), y + Inches(0.5), Inches(4.5), Inches(0.2),
                 detail, font_size=9, color=GRAY)

# Tech stack at bottom
tech_text = 'Tech Stack: Python 3.11 | pandas | numpy | scikit-learn | XGBoost | Prophet | Streamlit | Matplotlib | Plotly | joblib | Docker + docker-compose'
add_shape(slide, Inches(0.6), Inches(7.0), Inches(12.1), Inches(0.3), RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(7.0), Inches(11.5), Inches(0.3),
             tech_text, font_size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 9: PHASE 7 - DASHBOARD & OUTPUTS
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,7, 'Dashboard & Business Impact', 'Interactive Streamlit app for the commercial team')

# Dashboard pages
dashboard_pages = [
    ('Revenue Forecast', 'Time-series chart with\nconfidence bands\nBy-form breakdown\n(SAC/VRAC/CLINKER)', 'chart_icon'),
    ('Client Segmentation', 'Filterable client table\nCluster scatter/PCA plot\nTier distribution\npie chart', 'segmentation_icon'),
    ('Discount Recs', 'Per-client recommendations\nFilter by tier/cluster\nPDF export option\nRange + confidence', 'discount_icon'),
    ('Model Health', 'Recent metrics summary\nData staleness alerts\nRun history log\nFeature drift monitor', 'dashboard_icon'),
]

for i, (title, desc, icon_name) in enumerate(dashboard_pages):
    x = Inches(0.6 + i * 3.15)
    y = Inches(2.0)

    card = add_rounded_rect(slide, x, y, Inches(2.85), Inches(3.0), WHITE)
    add_shape(slide, x, y, Inches(2.85), Inches(0.06), PRIMARY if i == 0 else ACCENT3 if i == 1 else SECONDARY if i == 2 else ACCENT1)

    icon_path = os.path.join(ASSETS, f'{icon_name}.png')
    if os.path.exists(icon_path):
        add_image(slide, icon_path, x + Inches(0.15), y + Inches(0.3), width=Inches(0.55), height=Inches(0.55))

    add_text_box(slide, x + Inches(0.15), y + Inches(1.0), Inches(2.5), Inches(0.3),
                 title, font_size=15, color=DARK_BG, bold=True)
    add_text_box(slide, x + Inches(0.15), y + Inches(1.4), Inches(2.5), Inches(1.3),
                 desc, font_size=11, color=GRAY)

# Bottom: Business Impact
add_text_box(slide, Inches(0.8), Inches(5.3), Inches(12), Inches(0.4),
             'Business Impact & Commercial Team Usage', font_size=20, color=DARK_BG, bold=True)

impacts = [
    ('Strategic Planning', 'Quarterly revenue forecasts\nenable proactive budgeting\nand resource allocation', PRIMARY),
    ('Client Portfolio', 'Segment-based strategies\nfor retention, growth,\nand risk mitigation', SECONDARY),
    ('Pricing Optimization', 'Data-driven discount recs\nmaximize margin while\nmaintaining volume', ACCENT1),
    ('Operational Efficiency', 'Automated pipeline replaces\nmanual Excel-based\nreporting workflows', ACCENT3),
]

for i, (title, desc, color) in enumerate(impacts):
    x = Inches(0.6 + i * 3.15)
    y = Inches(5.8)
    add_shape(slide, x, y, Inches(0.06), Inches(1.0), color)
    add_text_box(slide, x + Inches(0.2), y, Inches(2.7), Inches(0.3),
                 title, font_size=13, color=color, bold=True)
    add_text_box(slide, x + Inches(0.2), y + Inches(0.35), Inches(2.7), Inches(0.6),
                 desc, font_size=10, color=GRAY)

add_footer(slide)


# ===========================
# SLIDE 10: DATA FLOW & MODEL FEEDBACK
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,'DATA', 'Data Flow & Model Dependencies', 'How the three models connect and share information')

# Flow description
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(12), Inches(0.3),
             'End-to-End Data Flow', font_size=20, color=DARK_BG, bold=True)

# Flow steps
flow = [
    ('Raw CSV\nData', '10 source tables\nfrom commercial\nERP system', ACCENT1),
    ('Feature\nStore', 'Parquet files\nwith engineered\nfeatures', PRIMARY),
    ('Revenue\nForecast', 'Future demand\nby delivery form\n+ total', SECONDARY),
    ('Client\nSegments', 'Value tiers +\nbehavioral\nclusters', ACCENT3),
    ('Discount\nRecs', 'Optimized per-\nclient discount\nrates', ACCENT2),
]

for i, (title, desc, color) in enumerate(flow):
    x = Inches(0.6 + i * 2.5)

    # Arrow between steps
    if i > 0:
        arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x - Inches(1.0), y_offset + Inches(0.5), Inches(0.6), Inches(0.3))
        arr.fill.solid()
        arr.fill.fore_color.rgb = GRAY
        arr.line.fill.background()

    y_offset = Inches(2.6)
    card = add_rounded_rect(slide, x, y_offset, Inches(2.0), Inches(2.5), WHITE)
    add_shape(slide, x, y_offset, Inches(2.0), Inches(0.06), color)

    num_badge = add_rounded_rect(slide, x + Inches(0.65), y_offset + Inches(0.2), Inches(0.6), Inches(0.45), color)
    tf = num_badge.text_frame
    p = tf.paragraphs[0]
    p.text = str(i + 1)
    p.font.size = Pt(16)
    p.font.color.rgb = WHITE
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER
    num_badge.text_frame.margin_top = Pt(2)

    add_text_box(slide, x + Inches(0.15), y_offset + Inches(0.8), Inches(1.7), Inches(0.4),
                 title, font_size=13, color=DARK_BG, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, x + Inches(0.15), y_offset + Inches(1.3), Inches(1.7), Inches(1.0),
                 desc, font_size=10, color=GRAY, alignment=PP_ALIGN.CENTER)

# Feedback loop description
add_shape(slide, Inches(0.6), Inches(5.4), Inches(12.1), Inches(1.5), WHITE)
add_shape(slide, Inches(0.6), Inches(5.4), Inches(12.1), Inches(0.05), ACCENT2)
add_text_box(slide, Inches(0.9), Inches(5.5), Inches(11.5), Inches(0.3),
             'Key Feedback Loop', font_size=16, color=DARK_BG, bold=True)
add_text_box(slide, Inches(0.9), Inches(5.9), Inches(11.5), Inches(0.8),
             'Revenue Forecast (Model 1) feeds into Discount Recommendation (Model 3) as a key input feature. '
             'When the revenue forecast predicts lower demand, the discount model can lean toward volume incentives. '
             'Client Segmentation (Model 2) provides the client value tier and behavioral cluster, '
             'which define the discount range bounds per client. This creates a fully integrated decision support system.',
             font_size=11, color=GRAY)

add_text_box(slide, Inches(0.9), Inches(6.4), Inches(11.5), Inches(0.4),
             'Dependency: Discount Model depends on both Revenue Forecast and Client Segmentation outputs.',
             font_size=10, color=ACCENT2, bold=True)

add_footer(slide)


# ===========================
# SLIDE 11: SUMMARY & TIMELINE
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide,'FINAL', 'Project Summary & Development Timeline', 'From data collection to production deployment')

# Project timeline
phases_timeline = [
    ('Phase 1', 'Data Collection', 'Source CSV data\nfrom ERP system', ACCENT1, 'Week 1'),
    ('Phase 2', 'Data Processing', 'Clean, validate\nand engineer features', PRIMARY, 'Week 2-3'),
    ('Phase 3', 'Revenue Model', 'Prophet + XGBoost\n3-month forecast', SECONDARY, 'Week 4-5'),
    ('Phase 4', 'Segmentation', 'RFM tiers + K-Means\nbehavioral clusters', ACCENT3, 'Week 5-6'),
    ('Phase 5', 'Discount Model', 'XGBoost + optimization\nper-client recs', ACCENT2, 'Week 6-7'),
    ('Phase 6', 'Deployment', 'Docker + Streamlit\nDashboard + CI', ACCENT4, 'Week 7-8'),
]

for i, (phase, title, desc, color, timing) in enumerate(phases_timeline):
    x = Inches(0.5 + i * 2.1)
    y = Inches(2.0)

    # Vertical connector
    if i > 0:
        add_shape(slide, x - Inches(0.1), Inches(3.1), Inches(0.3), Inches(0.04), GRAY)

    # Phase box
    card = add_rounded_rect(slide, x, y, Inches(1.9), Inches(2.5), WHITE)
    add_shape(slide, x, y, Inches(1.9), Inches(0.06), color)

    # Phase number
    phase_badge = add_rounded_rect(slide, x + Inches(0.5), y + Inches(0.15), Inches(0.9), Inches(0.35), color)
    tf = phase_badge.text_frame
    p = tf.paragraphs[0]
    p.text = phase
    p.font.size = Pt(10)
    p.font.color.rgb = WHITE
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER
    phase_badge.text_frame.margin_top = Pt(2)

    add_text_box(slide, x + Inches(0.1), y + Inches(0.6), Inches(1.7), Inches(0.3),
                 title, font_size=12, color=DARK_BG, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, x + Inches(0.1), y + Inches(1.0), Inches(1.7), Inches(0.7),
                 desc, font_size=9, color=GRAY, alignment=PP_ALIGN.CENTER)

    # Timing badge at bottom of card
    timing_badge = add_rounded_rect(slide, x + Inches(0.35), y + Inches(1.9), Inches(1.2), Inches(0.35), RGBColor(0xef, 0xf0, 0xf3))
    tf2 = timing_badge.text_frame
    p2 = tf2.paragraphs[0]
    p2.text = timing
    p2.font.size = Pt(9)
    p2.font.color.rgb = color
    p2.font.bold = True
    p2.alignment = PP_ALIGN.CENTER
    timing_badge.text_frame.margin_top = Pt(2)

# Bottom: Key achievements
add_shape(slide, Inches(0.6), Inches(4.8), Inches(12.1), Inches(2.2), WHITE)
add_shape(slide, Inches(0.6), Inches(4.8), Inches(12.1), Inches(0.05), PRIMARY)
add_text_box(slide, Inches(0.9), Inches(4.95), Inches(11.5), Inches(0.3),
             'Key Achievements', font_size=16, color=DARK_BG, bold=True)

achievements = [
    ('16+ Python modules', 'Modular, testable\npipeline architecture', PRIMARY),
    ('3 Production Models', 'Revenue forecast, client\nsegments, discount recs', SECONDARY),
    ('Docker Ready', 'Fully containerized\nwith docker-compose', ACCENT4),
    ('Streamlit Dashboard', 'Interactive commercial\nteam decision tool', ACCENT1),
]

for i, (title, desc, color) in enumerate(achievements):
    x = Inches(0.8 + i * 3.15)
    y = Inches(5.5)
    add_shape(slide, x, y, Inches(0.04), Inches(0.8), color)
    add_text_box(slide, x + Inches(0.2), y, Inches(2.7), Inches(0.3),
                 title, font_size=14, color=color, bold=True)
    add_text_box(slide, x + Inches(0.2), y + Inches(0.35), Inches(2.7), Inches(0.4),
                 desc, font_size=10, color=GRAY)

# Future considerations
add_text_box(slide, Inches(0.8), Inches(6.9), Inches(12), Inches(0.3),
             'Future: Live DB connection | Auto-retraining on drift | A/B testing framework | API endpoint | Macroeconomic indicators',
             font_size=10, color=GRAY, alignment=PP_ALIGN.CENTER)

add_footer(slide)


# ===========================
# SLIDE 12: THANK YOU
# ===========================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, DARK_BG)

# Large text
add_text_box(slide, Inches(1.5), Inches(2.0), Inches(10), Inches(1.0),
             'Thank You', font_size=60, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

# Accent
add_shape(slide, Inches(5.5), Inches(3.2), Inches(2.3), Inches(0.04), PRIMARY)

# Subtitle
add_text_box(slide, Inches(1.5), Inches(3.5), Inches(10), Inches(0.6),
             'GICA Internship - Commercial AI Pipeline', font_size=24, color=RGBColor(0x9c, 0xa3, 0xaf), alignment=PP_ALIGN.CENTER)

# Tech tags
tags = ['Python', 'scikit-learn', 'XGBoost', 'Prophet', 'Streamlit', 'Docker', 'pandas', 'NumPy']
for i, tag in enumerate(tags):
    x = Inches(2.0 + i * 1.15)
    y = Inches(4.4)
    tag_shape = add_rounded_rect(slide, x, y, Inches(1.0), Inches(0.4), RGBColor(0x1a, 0x40, 0x6e))
    tf = tag_shape.text_frame
    p = tf.paragraphs[0]
    p.text = tag
    p.font.size = Pt(10)
    p.font.color.rgb = RGBColor(0x9c, 0xa3, 0xaf)
    p.font.name = 'Calibri'
    p.alignment = PP_ALIGN.CENTER
    tag_shape.text_frame.margin_top = Pt(4)

# Contact / bottom info
add_text_box(slide, Inches(1.5), Inches(5.2), Inches(10), Inches(0.4),
             'Questions & Discussion', font_size=16, color=GRAY, alignment=PP_ALIGN.CENTER)

add_shape(slide, Inches(0), Inches(6.8), Inches(13.333), Inches(0.7), RGBColor(0x0d, 0x1b, 0x2e))
add_text_box(slide, Inches(0.8), Inches(6.9), Inches(5), Inches(0.4),
             'July 2026', font_size=12, color=RGBColor(0x6b, 0x72, 0x80))
add_text_box(slide, Inches(8), Inches(6.9), Inches(5), Inches(0.4),
             'GICA - Groupe des Ciments d Algerie', font_size=12, color=RGBColor(0x6b, 0x72, 0x80), alignment=PP_ALIGN.RIGHT)


# ===== SAVE =====
output_path = 'GICA_Internship_AI_Pipeline.pptx'
prs.save(output_path)
print(f'Presentation saved: {output_path}')
print(f'Total slides: {len(prs.slides)}')
print(f'File size: {os.path.getsize(output_path) / 1024:.1f} KB')
