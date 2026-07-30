"""
Feature Store → AI Models: Deep-Dive Presentation
Focus: Feature engineering, model internals, metrics, and DS/ML concepts
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu, Cm
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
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
CHART_BG = RGBColor(0xfa, 0xfa, 0xfa)

ASSETS = 'pres_assets_data'

# === Helpers (same pattern as existing code) ===

def add_bg(slide, color=LIGHT_BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_shape(slide, left, top, width, height, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape

def add_rounded_rect(slide, left, top, width, height, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape

def add_text_box(slide, left, top, width, height, text, font_size=14, color=WHITE,
                 bold=False, alignment=PP_ALIGN.LEFT, font_name='Calibri', margins=None):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    if margins is not None:
        tf.margin_left = margins[0]
        tf.margin_right = margins[1]
        tf.margin_top = margins[2]
        tf.margin_bottom = margins[3]
    else:
        tf.margin_left = Inches(0.05)
        tf.margin_right = Inches(0.05)
        tf.margin_top = Inches(0.02)
        tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def add_para(text_frame, text, font_size=14, color=WHITE, bold=False,
             alignment=PP_ALIGN.LEFT, space_before=Pt(4)):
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

def add_phase_header(slide, badge_text, title, subtitle=''):
    add_shape(slide, Inches(0), Inches(0), Inches(13.333), Inches(1.6), DARK_BG)
    add_shape(slide, Inches(0), Inches(1.6), Inches(13.333), Inches(0.06), PRIMARY)
    # Badge
    badge = add_rounded_rect(slide, Inches(0.6), Inches(0.3), Inches(1.4), Inches(0.45), PRIMARY)
    tf = badge.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.text = badge_text
    p.font.size = Pt(13)
    p.font.color.rgb = WHITE
    p.font.bold = True
    p.font.name = 'Calibri'
    p.alignment = PP_ALIGN.CENTER
    badge.text_frame.margin_top = Pt(2)
    badge.text_frame.margin_bottom = Pt(2)
    add_text_box(slide, Inches(2.2), Inches(0.2), Inches(10), Inches(0.6),
                 title, font_size=30, color=WHITE, bold=True)
    if subtitle:
        add_text_box(slide, Inches(2.2), Inches(0.85), Inches(10), Inches(0.5),
                     subtitle, font_size=15, color=RGBColor(0x9c, 0xa3, 0xaf))

def add_footer(slide, text='GICA Internship - Feature Store to AI Models Deep Dive'):
    add_shape(slide, Inches(0), Inches(7.2), Inches(13.333), Inches(0.3), DARK_BG)
    add_text_box(slide, Inches(0.6), Inches(7.2), Inches(12), Inches(0.3),
                 text, font_size=9, color=RGBColor(0x9c, 0xa3, 0xaf))

def add_card(slide, left, top, width, height, title, body, card_color=PRIMARY):
    card = add_rounded_rect(slide, left, top, width, height, WHITE)
    add_shape(slide, left + Inches(0.15), top, width - Inches(0.3), Inches(0.06), card_color)
    add_text_box(slide, left + Inches(0.25), top + Inches(0.2), width - Inches(0.5), Inches(0.35),
                 title, font_size=15, color=DARK_BG, bold=True)
    add_text_box(slide, left + Inches(0.25), top + Inches(0.6), width - Inches(0.5), height - Inches(0.9),
                 body, font_size=11, color=GRAY)

def add_stat_badge(slide, left, top, width, height, value, label, color=PRIMARY):
    """Small stat card with big number and label."""
    card = add_rounded_rect(slide, left, top, width, height, WHITE)
    add_shape(slide, left, top, width, Inches(0.04), color)
    add_text_box(slide, left + Inches(0.1), top + Inches(0.15), width - Inches(0.2), Inches(0.35),
                 value, font_size=18, color=color, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, left + Inches(0.1), top + Inches(0.5), width - Inches(0.2), Inches(0.4),
                 label, font_size=9, color=GRAY, alignment=PP_ALIGN.CENTER)


# =====================================================================
# SLIDE 1: TITLE
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, DARK_BG)

# Decorative shapes
add_shape(slide, Inches(0), Inches(0), Inches(6), Inches(7.5), RGBColor(0x14, 0x2d, 0x4a))
for cx, cy, sz, clr in [
    (Inches(11), Inches(5.5), Inches(3.5), RGBColor(0x1a, 0x40, 0x6e)),
    (Inches(12.5), Inches(1.5), Inches(2.5), RGBColor(0x0e, 0x6f, 0x4e)),
]:
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx, cy, sz, sz)
    c.fill.solid()
    c.fill.fore_color.rgb = clr
    c.line.fill.background()

add_shape(slide, Inches(0.8), Inches(2.5), Inches(0.08), Inches(2.8), PRIMARY)

add_text_box(slide, Inches(1.3), Inches(1.8), Inches(10), Inches(0.7),
             'FEATURE STORE TO AI MODELS', font_size=44, color=WHITE, bold=True)
add_text_box(slide, Inches(1.3), Inches(2.6), Inches(10), Inches(0.5),
             'GICA Commercial ML Pipeline — Deep Dive', font_size=20,
             color=RGBColor(0x9c, 0xa3, 0xaf))

add_shape(slide, Inches(1.3), Inches(3.5), Inches(3), Inches(0.04), PRIMARY)

add_text_box(slide, Inches(1.3), Inches(3.8), Inches(8), Inches(0.5),
             'Feature Engineering  •  Model Architecture  •  Metrics  •  DS & ML Concepts',
             font_size=18, color=ACCENT1, bold=True)
add_text_box(slide, Inches(1.3), Inches(4.4), Inches(8), Inches(0.4),
             'Revenue Forecasting  •  Client Segmentation  •  Discount Optimization',
             font_size=15, color=RGBColor(0x9c, 0xa3, 0xaf))
add_text_box(slide, Inches(1.3), Inches(4.9), Inches(8), Inches(0.4),
             'Prophet  |  XGBoost  |  K-Means  |  scikit-learn  |  Streamlit',
             font_size=13, color=RGBColor(0x6b, 0x72, 0x80))

add_shape(slide, Inches(0), Inches(6.8), Inches(13.333), Inches(0.7), RGBColor(0x0d, 0x1b, 0x2e))
add_text_box(slide, Inches(0.8), Inches(6.9), Inches(5), Inches(0.4),
             'July 2026', font_size=12, color=RGBColor(0x6b, 0x72, 0x80))
add_text_box(slide, Inches(8), Inches(6.9), Inches(5), Inches(0.4),
             'GICA - Groupe des Ciments d\'Algérie', font_size=12,
             color=RGBColor(0x6b, 0x72, 0x80), alignment=PP_ALIGN.RIGHT)


# =====================================================================
# SLIDE 2: AGENDA
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'AGENDA', 'Presentation Roadmap', 'From feature engineering through model inference')

agenda_items = [
    ('01', 'Feature Store', 'The foundation: what, why, and how features are stored and served', PRIMARY),
    ('02', 'Feature Engineering', 'Client-level RFM features & time-series lag/rolling features', ACCENT4),
    ('03', 'Revenue Forecast Model', 'Prophet + XGBoost ensemble with adaptive weighting', PRIMARY),
    ('04', 'Client Segmentation', 'Hybrid deterministic RFM + unsupervised K-Means clustering', ACCENT3),
    ('05', 'Discount Recommendation', 'XGBoost regressor with optimization layer & feedback loop', SECONDARY),
    ('06', 'Model Metrics & Evaluation', 'MAPE, MAE, RMSE — how models perform on real data', ACCENT2),
    ('07', 'Data Science Concepts', 'Ensemble learning, unsupervised clustering, gradient boosting', ACCENT1),
    ('08', 'Summary & Key Takeaways', 'Architecture decisions, results, and future work', DARK_BG),
]

for i, (num, title, desc, color) in enumerate(agenda_items):
    col = i % 4
    row = i // 4
    x = Inches(0.6 + col * 3.15)
    y = Inches(2.0 + row * 2.5)

    card = add_rounded_rect(slide, x, y, Inches(2.85), Inches(2.1), WHITE)
    add_shape(slide, x, y, Inches(2.85), Inches(0.06), color)

    # Number circle
    num_shape = add_rounded_rect(slide, x + Inches(0.2), y + Inches(0.2), Inches(0.5), Inches(0.4), color)
    tf = num_shape.text_frame
    p = tf.paragraphs[0]
    p.text = num
    p.font.size = Pt(16)
    p.font.color.rgb = WHITE
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER
    num_shape.text_frame.margin_top = Pt(2)

    add_text_box(slide, x + Inches(0.85), y + Inches(0.2), Inches(1.8), Inches(0.35),
                 title, font_size=15, color=DARK_BG, bold=True)
    add_text_box(slide, x + Inches(0.2), y + Inches(0.75), Inches(2.45), Inches(1.2),
                 desc, font_size=10, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 3: PIPELINE OVERVIEW — Feature Store to Models
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'OVERVIEW', 'Feature Store → AI Models Architecture',
                 'How engineered features flow into three production ML models')

# Flow diagram
flow_chart = os.path.join(ASSETS, 'diagram_model_flow.png')
if os.path.exists(flow_chart):
    add_image(slide, flow_chart, Inches(0.5), Inches(1.9), width=Inches(12.3), height=Inches(5.0))

add_footer(slide)


# =====================================================================
# SLIDE 4: FEATURE STORE — FOUNDATION
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'FEATURE STORE', 'The Feature Store: Foundation for ML',
                 'Centralized feature repository enabling consistent model training and inference')

# Left: What is a Feature Store
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.8), Inches(0.3),
             'What Is a Feature Store?', font_size=20, color=DARK_BG, bold=True)

fs_points = [
    ('Single Source of Truth', 'All models consume features from the same parquet\nfiles — consistent across training and inference'),
    ('Feature Reuse', 'Client features power both segmentation AND\ndiscount models; time-series features\npower the revenue forecast'),
    ('Separation of Concerns', 'Feature engineering runs once, then each model\nreads what it needs. No duplicated logic\nacross model code'),
    ('Reproducibility', 'Parquet + serialized scalers (joblib) mean\nyou can exactly reconstruct the feature\nstate at any point in time'),
]

for i, (title, body) in enumerate(fs_points):
    y = Inches(2.5 + i * 1.15)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(0.85),
              [PRIMARY, ACCENT4, ACCENT3, SECONDARY][i])
    add_text_box(slide, Inches(1.1), y, Inches(5), Inches(0.25),
                 title, font_size=13, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.28), Inches(5), Inches(0.6),
                 body, font_size=10, color=GRAY)

# Right: Feature store contents chart (extended height)
fs_chart = os.path.join(ASSETS, 'chart_feature_store_contents.png')
if os.path.exists(fs_chart):
    add_image(slide, fs_chart, Inches(6.5), Inches(1.9), width=Inches(6.3), height=Inches(4.5))

add_footer(slide)


# =====================================================================
# SLIDE 5: FEATURE ENGINEERING DEEP DIVE
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'FEATURES', 'Feature Engineering Deep Dive',
                 'Transforming raw commercial data into ML-ready features')

# Two columns: Client Features + Time-Series Features
# LEFT: Client Features
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'Client-Level Features', font_size=18, color=DARK_BG, bold=True)

# Table-like card
add_shape(slide, Inches(0.8), Inches(2.5), Inches(5.8), Inches(4.3), WHITE)
add_shape(slide, Inches(0.8), Inches(2.5), Inches(5.8), Inches(0.05), PRIMARY)

client_feats = [
    ('RFM Core', 'recency_months, frequency,\ntotal_revenue, invoice_count', 'build_client_features()\nfrom factures + projets'),
    ('Payment Behavior', 'pct_cash_payment,\nmode_paiement distribution', 'Grouped from\nfactures table'),
    ('Volume Metrics', 'total_volume, total_qt_sac,\ntotal_qt_vrac, total_qt_clinker', 'Summed from\nfactures rows'),
    ('Project Activity', 'project_count, total_budget,\ndelivery_ratio', 'Aggregated from\nprojets table'),
    ('Status Flags', 'nature, secteur_activite,\nblocked, exonhored', 'From clients\nmaster data'),
    ('Derived', 'value_tier (P/G/S/B),\nrevenue_level (H/M/L)', 'Percentile rank &\ncross-sectional comparison'),
]

for i, (name, cols, source) in enumerate(client_feats):
    y = Inches(2.7 + i * 0.68)
    add_shape(slide, Inches(1.0), y, Inches(0.04), Inches(0.55), PRIMARY)
    add_text_box(slide, Inches(1.2), y, Inches(1.4), Inches(0.25),
                 name, font_size=10, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(2.7), y, Inches(2.0), Inches(0.45),
                 cols, font_size=9, color=GRAY)
    add_text_box(slide, Inches(4.8), y, Inches(1.6), Inches(0.45),
                 source, font_size=8, color=ACCENT4)

# RIGHT: Time-Series Features
add_text_box(slide, Inches(7.0), Inches(2.0), Inches(5.5), Inches(0.3),
             'Time-Series Features', font_size=18, color=DARK_BG, bold=True)

add_shape(slide, Inches(7.0), Inches(2.5), Inches(5.8), Inches(4.3), WHITE)
add_shape(slide, Inches(7.0), Inches(2.5), Inches(5.8), Inches(0.05), ACCENT4)

ts_feats = [
    ('Revenue by Form', 'total_revenue, sac_revenue,\nvrac_revenue, clinker_revenue', 'Proportional allocation\nby volume'),
    ('Lag Features', 'revenue_lag_{1,3,6,12}m\nsac_lag_{1,3,6,12}m', 'Shifted by N months\nto capture seasonality'),
    ('Rolling Statistics', 'revenue_ma_{3,6}m\nrevenue_std_{3,6}m', 'Moving average/std\nto smooth noise'),
    ('Calendar Features', 'month_num, quarter,\nyear', 'Cyclical encoding\nfor time patterns'),
    ('Aggregate Metrics', 'active_clients, invoice_count,\navg_discount_rate', 'Monthly aggregations\nfrom factures'),
    ('Delivery Form Mix', 'SAC / VRAC / CLINKER\nrevenue proportions', 'Revenue allocation\nby quantity ratio'),
]

for i, (name, cols, method) in enumerate(ts_feats):
    y = Inches(2.7 + i * 0.68)
    add_shape(slide, Inches(7.2), y, Inches(0.04), Inches(0.55), ACCENT4)
    add_text_box(slide, Inches(7.4), y, Inches(1.4), Inches(0.25),
                 name, font_size=10, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(8.9), y, Inches(2.0), Inches(0.45),
                 cols, font_size=9, color=GRAY)
    add_text_box(slide, Inches(11.0), y, Inches(1.6), Inches(0.45),
                 method, font_size=8, color=PRIMARY)

# Bottom: DS concept highlight
add_shape(slide, Inches(0.6), Inches(6.75), Inches(12.1), Inches(0.35),
          RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(6.77), Inches(11.5), Inches(0.3),
             'DS Concept: Feature engineering is the most impactful step — better features beat better algorithms. '
             'Lags encode temporal dependencies; rolling stats reduce noise; RFM captures customer value.',
             font_size=10, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 6: REVENUE FORECAST — PROPHET MODEL
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'MODEL 1A', 'Revenue Forecast: Prophet Model',
                 'Facebook Prophet — Decomposing time series into trend + seasonality components')

# Left: How Prophet works
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'How Prophet Works', font_size=20, color=DARK_BG, bold=True)

prophet_items = [
    ('Additive Decomposition', 'y(t) = g(t) + s(t) + h(t) + ε(t)  —  Trend + Seasonality + Holidays + Error\nProphet decomposes revenue into interpretable components,\nunlike black-box forecasting methods'),
    ('Flexible Trend (g(t))', 'Automatic changepoint detection with changepoint_prior_scale=0.05\nCaptures trend shifts without manual intervention.\nLinear piecewise trend adapts to market changes'),
    ('Multiplicative Seasonality', 'seasonality_mode="multiplicative" — the seasonal amplitude\ngrows with the trend, which matches cement demand patterns\nwhere fluctuations scale with market size'),
    ('Confidence Intervals', 'Uncertainty estimated via Monte Carlo simulation\nof future trend changes — provides 95% prediction\nintervals that widen over the forecast horizon'),
]

for i, (title, body) in enumerate(prophet_items):
    y = Inches(2.5 + i * 1.15)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(0.9), PRIMARY if i == 0 else ACCENT1)
    add_text_box(slide, Inches(1.1), y, Inches(5.2), Inches(0.25),
                 title, font_size=12, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.28), Inches(5.2), Inches(0.7),
                 body, font_size=9, color=GRAY)

# Right: Prophet components chart
prophet_chart = os.path.join(ASSETS, 'chart_prophet_components.png')
if os.path.exists(prophet_chart):
    add_image(slide, prophet_chart, Inches(6.5), Inches(1.8), width=Inches(6.3), height=Inches(3.5))

# Bottom: Prophet decomposition formulas
add_shape(slide, Inches(0.6), Inches(5.5), Inches(12.1), Inches(1.5), WHITE)
add_shape(slide, Inches(0.6), Inches(5.5), Inches(12.1), Inches(0.05), PRIMARY)

add_text_box(slide, Inches(0.9), Inches(5.55), Inches(11.5), Inches(0.25),
             'Prophet Decomposition Formulas', font_size=14, color=DARK_BG, bold=True)

formulas_text = (
    'y(t) = g(t) + s(t) + h(t) + ε(t)\n'
    '  Trend (piecewise linear):  g(t) = (k + Σ δⱼ·I(t≥tⱼ)) · t + (m + Σ γⱼ·I(t≥tⱼ))\n'
    '  Seasonality (Fourier):     s(t) = Σ [aₙ·cos(2πnt/P) + bₙ·sin(2πnt/P)]\n'
    '  Changepoint: δⱼ ~ Laplace(0, τ)  with τ controlled by changepoint_prior_scale=0.05'
)
add_text_box(slide, Inches(0.9), Inches(5.85), Inches(11.5), Inches(1.0),
             formulas_text, font_size=10, color=DARK_BG)

add_text_box(slide, Inches(0.9), Inches(6.3), Inches(11.5), Inches(0.3),
             'Trend g(t) adapts via automatic changepoint detection.  '
             'Seasonality s(t) uses Fourier series (order=10 yearly, order=5 quarterly).  '
             'ε(t) is the irreducible error term.',
             font_size=9, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 7: DECISION TREES — FOUNDATION
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'DS CONCEPT', 'Decision Trees: The Building Block',
                 'Recursive binary partitioning — the foundation of Random Forests and XGBoost')

# Left: How Decision Trees work
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.8), Inches(0.3),
             'How Decision Trees Work', font_size=20, color=DARK_BG, bold=True)

tree_items = [
    ('Structure', 'Root → Internal Nodes (splits) → Leaf Nodes (predictions)\n'
     'Each internal node tests one feature against a threshold.\n'
     'Each leaf holds the average target value of training samples that reach it.'),
    ('Recursive Binary Splitting', 'Start with all data at root. At each node, find the best\n'
     'feature and threshold that minimize the splitting criterion:\n'
     'min [ Σ(yᵢ - ŷ_left)² + Σ(yᵢ - ŷ_right)² ]\n'
     'Split the data, recurse on each child node.'),
    ('Stopping Criteria', 'max_depth=4 prevents the tree from growing too deep.\n'
     'min_samples_split requires at least N samples to split.\n'
     'Without stopping, trees can grow until pure leaves (overfitting).'),
]

for i, (title, body) in enumerate(tree_items):
    y = Inches(2.5 + i * 1.3)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(1.0), [PRIMARY, ACCENT3, ACCENT1][i])
    add_text_box(slide, Inches(1.1), y, Inches(5.2), Inches(0.25),
                 title, font_size=13, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.3), Inches(5.2), Inches(0.85),
                 body, font_size=10, color=GRAY)

# Right: Decision tree diagram
tree_chart = os.path.join(ASSETS, 'chart_decision_tree.png')
if os.path.exists(tree_chart):
    add_image(slide, tree_chart, Inches(6.2), Inches(1.8), width=Inches(6.6), height=Inches(4.2))

# Bottom concept note
add_shape(slide, Inches(0.6), Inches(6.7), Inches(12.1), Inches(0.4), RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(6.72), Inches(11.5), Inches(0.3),
             'Key idea: Decision trees are interpretable (you can trace any prediction back through the splits) '
             'but prone to overfitting. Ensemble methods fix this.',
             font_size=10, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 8: RANDOM FORESTS
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'DS CONCEPT', 'Random Forests: Bagging Decision Trees',
                 'Bootstrap Aggregating — reducing variance by averaging many trees')

# Left: How Random Forests work
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.8), Inches(0.3),
             'How Random Forests Work', font_size=20, color=DARK_BG, bold=True)

rf_items = [
    ('Bootstrap Sampling', 'From the original training data (N samples),\n'
     'draw K random samples WITH replacement, each of size N.\n'
     'About 63% of unique samples appear in each bootstrap.\n'
     'The remaining 37% (out-of-bag) serve as built-in validation.'),
    ('Random Feature Selection', 'At each split, only √m randomly chosen features\n'
     'are considered (where m = total number of features).\n'
     'This decorrelates the trees — they learn different patterns\n'
     'and collectively cover the full feature space.'),
    ('Averaging Predictions', 'ŷ_final = (1/K) · Σ ŷₖ   (average of all K tree predictions)\n\n'
     'Each individual tree may overfit, but averaging across K trees\n'
     'reduces variance without increasing bias (law of large numbers).\n'
     'More trees = more stable predictions (diminishing returns after ~100).'),
]

for i, (title, body) in enumerate(rf_items):
    y = Inches(2.5 + i * 1.3)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(1.0), [SECONDARY, ACCENT4, ACCENT3][i])
    add_text_box(slide, Inches(1.1), y, Inches(5.2), Inches(0.25),
                 title, font_size=13, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.3), Inches(5.2), Inches(0.85),
                 body, font_size=10, color=GRAY)

# Right: Random Forest diagram
rf_chart = os.path.join(ASSETS, 'chart_random_forest.png')
if os.path.exists(rf_chart):
    add_image(slide, rf_chart, Inches(6.2), Inches(1.8), width=Inches(6.6), height=Inches(4.2))

# Bottom comparison
add_shape(slide, Inches(0.6), Inches(6.7), Inches(12.1), Inches(0.4), RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(6.72), Inches(11.5), Inches(0.3),
             'Decision Tree vs Random Forest: Single tree = high variance, low bias.  '
             'RF = K trees averaged = low variance, same bias.  XGBoost goes further — sequential correction.',
             font_size=10, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 9: REVENUE FORECAST — XGBoost + ADAPTIVE ENSEMBLE
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'MODEL 1B', 'Revenue Forecast: XGBoost + Adaptive Ensemble',
                 'Gradient-boosted regression trees combined with Prophet via learned weights')

# Left: XGBoost
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'XGBoost Regressor', font_size=18, color=DARK_BG, bold=True)

xgb_items = [
    ('Gradient Boosting', 'Sequential ensemble of decision trees, each correcting\nthe errors of all previous trees. n_estimators=200,\nmax_depth=4 prevents overfitting.'),
    ('Feature Set', 'Uses lag features (t-1, t-3, t-6, t-12), rolling means/std\n(3M, 6M), calendar indicators (month, quarter),\nand aggregate stats (active_clients, invoice_count).'),
    ('Training Split', 'Time-ordered 80/20 split — no random shuffling\nsince time-series requires sequential integrity.\nMinimum 10 training rows required.'),
]

for i, (title, body) in enumerate(xgb_items):
    y = Inches(2.5 + i * 1.2)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(0.9), ACCENT3)
    add_text_box(slide, Inches(1.1), y, Inches(5.2), Inches(0.25),
                 title, font_size=12, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.28), Inches(5.2), Inches(0.6),
                 body, font_size=9, color=GRAY)

# Top-right: ensemble chart
ensemble_chart = os.path.join(ASSETS, 'chart_revenue_ensemble.png')
if os.path.exists(ensemble_chart):
    add_image(slide, ensemble_chart, Inches(6.2), Inches(1.8), width=Inches(6.6), height=Inches(3.0))

# Right-bottom: Adaptive weights chart
weights_chart = os.path.join(ASSETS, 'chart_adaptive_weights.png')
if os.path.exists(weights_chart):
    add_image(slide, weights_chart, Inches(6.5), Inches(4.8), width=Inches(6.3), height=Inches(2.2))

# DS Concept callout
add_shape(slide, Inches(0.6), Inches(6.75), Inches(5.5), Inches(0.35),
          RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(6.77), Inches(5.2), Inches(0.3),
             'DS Concept: Ensemble learning combines complementary models — Prophet captures macro trends,\nXGBoost exploits feature relationships. Adaptive weighting selects the better model per form.',
             font_size=9, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 10: REVENUE FORECAST METRICS
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'METRICS', 'Revenue Forecast: Model Performance',
                 'Validation metrics on last 6-12 months of actual data')

# Metrics table
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(6), Inches(0.3),
             'Prediction Error by Model & Delivery Form', font_size=18, color=DARK_BG, bold=True)

# Table-like display
table_data = [
    ('Target', 'Prophet MAPE', 'XGBoost MAPE', 'Ensemble MAPE', 'Best Model', 'Prophet Weight'),
    ('Total Revenue', '19.1%', '5.2%', '7.96%', 'XGBoost', '0.004'),
    ('SAC (Bagged)', '44.1%', '14.2%', '22.96%', 'XGBoost', '0.107'),
    ('VRAC (Bulk)', '47.0%', '18.3%', '34.52%', 'XGBoost', '0.095'),
    ('CLINKER', '50.9%', 'N/A', '50.93%', 'Prophet', '0.922'),
]

# Header row
add_shape(slide, Inches(0.4), Inches(2.5), Inches(12.5), Inches(0.4), PRIMARY)
header_cols = [Inches(0.6), Inches(2.9), Inches(4.9), Inches(6.9), Inches(8.9), Inches(10.9)]
col_widths = [2.3, 2.0, 2.0, 2.0, 2.0, 1.7]

for j, (header, cx) in enumerate(zip(table_data[0], header_cols)):
    add_text_box(slide, cx, Inches(2.52), col_widths[j], Inches(0.36),
                 header, font_size=9, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

# Data rows
for i, row in enumerate(table_data[1:]):
    y = Inches(2.95 + i * 0.42)
    bg_color = WHITE if i % 2 == 0 else RGBColor(0xf8, 0xf9, 0xfb)
    add_shape(slide, Inches(0.4), y, Inches(12.5), Inches(0.38), bg_color)
    highlight = SECONDARY if 'XGBoost' in str(row[4]) else ACCENT1 if 'Prophet' in str(row[4]) else ACCENT2
    for j, (val, cx) in enumerate(zip(row, header_cols)):
        clr = DARK_BG if j == 0 else highlight if j == 4 else GRAY
        bld = True if j == 0 else False
        add_text_box(slide, cx, y + Inches(0.01), col_widths[j], Inches(0.34),
                     str(val), font_size=9, color=clr, bold=bld, alignment=PP_ALIGN.CENTER)

# Bottom: Adaptive weighting explanation
add_shape(slide, Inches(0.4), Inches(5.2), Inches(12.5), Inches(1.8), WHITE)
add_shape(slide, Inches(0.4), Inches(5.2), Inches(12.5), Inches(0.05), ACCENT2)
add_text_box(slide, Inches(0.7), Inches(5.3), Inches(11.9), Inches(0.3),
             'Adaptive Weighting Logic', font_size=16, color=DARK_BG, bold=True)
add_text_box(slide, Inches(0.7), Inches(5.7), Inches(11.9), Inches(1.1),
             'The compute_adaptive_weight() function compares Prophet vs XGBoost MAPE on shared evaluation periods '
             '(last 12 months). Weights are the inverse-MAPE ratio raised to power=3.0:\n\n'
             '  w_prophet = (1/MAPE_prophet)³ / [(1/MAPE_prophet)³ + (1/MAPE_xgb)³]\n\n'
             'This creates a near-hard selection: the better model gets ~90%+ weight. For total_revenue, XGBoost (5.2% MAPE) '
             'dominates Prophet (19.1% MAPE) with weight=0.004. For CLINKER, only Prophet has enough data, so weight=0.922.',
             font_size=10, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 11: CLIENT SEGMENTATION — HYBRID APPROACH
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'MODEL 2', 'Client Segmentation: RFM + K-Means',
                 'Hybrid approach combining deterministic value tiers with unsupervised behavioral clustering')

# Left: Three layers
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.8), Inches(0.3),
             'Three-Layer Segmentation Architecture', font_size=18, color=DARK_BG, bold=True)

layers = [
    ('Layer 1: RFM Scoring', 'Weighted composite: Recency×0.25 + Frequency×0.25 + Monetary×0.5\n'
     'Each sub-score is 0-100, capped at the 95th percentile to protect against outliers.\n'
     'Monetary gets double weight because revenue is the strongest behavioral signal.',
     Inches(2.5), PRIMARY),
    ('Layer 2: Value Tiers', 'Percentile-based: Platinum (top 10%), Gold (next 20%),\n'
     'Silver (next 30%), Bronze (bottom 40%). Based on total_revenue sorted descending.\n'
     'Simple, interpretable, stable — the commercial team can act on these immediately.',
     Inches(2.5 + 1.3), ACCENT1),
    ('Layer 3: Behavioral Clusters (K-Means)', 'Unsupervised: K-Means with k=5 on PCA-reduced features:\n'
     'invoice_count, avg_invoice_amount, total_volume, pct_cash_payment, delivery_ratio, recency_months.\n'
     'Reveals natural groupings the commercial team didn\'t know existed.',
     Inches(2.5 + 2.6), ACCENT3),
]

for i, (title, body, y_pos, color) in enumerate(layers):
    add_shape(slide, Inches(0.8), y_pos, Inches(5.5), Inches(1.1), WHITE)
    add_shape(slide, Inches(0.8), y_pos, Inches(0.06), Inches(1.1), color)
    add_text_box(slide, Inches(1.1), y_pos + Inches(0.08), Inches(5.0), Inches(0.25),
                 title, font_size=13, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y_pos + Inches(0.35), Inches(5.0), Inches(0.65),
                 body, font_size=9, color=GRAY)

# Right: RFM distributions chart
rfm_chart = os.path.join(ASSETS, 'chart_rfm_distributions.png')
if os.path.exists(rfm_chart):
    add_image(slide, rfm_chart, Inches(6.5), Inches(2.0), width=Inches(6.3), height=Inches(3.2))

# Right-bottom: K-Means chart
kmeans_chart = os.path.join(ASSETS, 'chart_kmeans_clusters.png')
if os.path.exists(kmeans_chart):
    add_image(slide, kmeans_chart, Inches(6.5), Inches(5.0), width=Inches(6.3), height=Inches(1.9))

add_footer(slide)


# =====================================================================
# SLIDE 12: CLIENT SEGMENTATION RESULTS
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'RESULTS', 'Client Segmentation: Population Distribution',
                 '3,633 clients segmented into value tiers and behavioral clusters')

# Two main charts side by side
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.5), Inches(0.3),
             'Value Tier Distribution', font_size=18, color=DARK_BG, bold=True)

# Tier pie chart description
tier_data = [
    ('Platinum (363)', 'Top 10% — highest lifetime revenue\nHigh-value, long-term partners', PRIMARY),
    ('Gold (726)', 'Next 20% — strong revenue contributors\nRegular clients with growth potential', ACCENT4),
    ('Silver (1,090)', 'Next 30% — medium revenue\nOccasional buyers, needs engagement', ACCENT1),
    ('Bronze (1,454)', 'Bottom 40% — low revenue\nNew or infrequent buyers', RGBColor(0x9c, 0xa3, 0xaf)),
]

for i, (label, desc, color) in enumerate(tier_data):
    x = Inches(0.8 + (i % 2) * 2.9)
    y = Inches(2.5 + (i // 2) * 1.2)
    add_shape(slide, x, y, Inches(0.04), Inches(0.85), color)
    add_text_box(slide, x + Inches(0.15), y, Inches(2.3), Inches(0.25),
                 label, font_size=12, color=color, bold=True)
    add_text_box(slide, x + Inches(0.15), y + Inches(0.28), Inches(2.3), Inches(0.5),
                 desc, font_size=9, color=GRAY)

# Right: Behavioral clusters
add_text_box(slide, Inches(7.0), Inches(2.0), Inches(5.5), Inches(0.3),
             'Behavioral Cluster Distribution', font_size=18, color=DARK_BG, bold=True)

cluster_data_res = [
    ('Occasional buyers', '2,348 (64.6%)', 'The majority — purchase periodically\nfor specific projects', ACCENT4),
    ('Low-activity', '970 (26.7%)', 'Infrequent buyers with low\nengagement and revenue', RGBColor(0x9c, 0xa3, 0xaf)),
    ('Regular clients', '290 (8.0%)', 'Steady purchasers with\nconsistent order patterns', PRIMARY),
    ('High-value clients', '24 (0.7%)', 'Major accounts with high\ninvoice frequency & volume', SECONDARY),
    ('Top clients', '1 (<0.1%)', 'Single largest client —\nunique purchasing behavior', ACCENT1),
]

for i, (name, pct, desc, color) in enumerate(cluster_data_res):
    y = Inches(2.5 + i * 0.85)
    add_shape(slide, Inches(7.0), y, Inches(0.04), Inches(0.7), color)
    add_text_box(slide, Inches(7.2), y, Inches(1.3), Inches(0.25),
                 name, font_size=10, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(8.6), y, Inches(1.0), Inches(0.25),
                 pct, font_size=10, color=color, bold=True)
    add_text_box(slide, Inches(9.7), y, Inches(3.0), Inches(0.5),
                 desc, font_size=9, color=GRAY)

# Bottom: DS concept
add_shape(slide, Inches(0.6), Inches(6.75), Inches(12.1), Inches(0.35),
          RGBColor(0xef, 0xf0, 0xf3))
add_text_box(slide, Inches(0.8), Inches(6.77), Inches(11.5), Inches(0.3),
             'DS Concept: K-Means minimizes within-cluster variance (inertia). PCA reduces 6D feature space to 5 components '
             'before clustering — removes correlated noise and speeds convergence. k=5 was chosen for actionability.',
             font_size=10, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 13: DISCOUNT RECOMMENDATION MODEL
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'MODEL 3', 'Discount Recommendation: XGBoost + Optimization',
                 'Two-stage architecture: predictive model followed by bound-constrained optimization')

# Left: Architecture
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.8), Inches(0.3),
             'Two-Stage Architecture', font_size=18, color=DARK_BG, bold=True)

# Stage 1
add_shape(slide, Inches(0.8), Inches(2.5), Inches(5.8), Inches(1.8), WHITE)
add_shape(slide, Inches(0.8), Inches(2.5), Inches(0.06), Inches(1.8), PRIMARY)
add_text_box(slide, Inches(1.1), Inches(2.55), Inches(5.3), Inches(0.25),
             'Stage 1: XGBoost Regressor', font_size=14, color=DARK_BG, bold=True)
add_text_box(slide, Inches(1.1), Inches(2.9), Inches(5.3), Inches(1.2),
             'Learns historical discount patterns from ~12,000 invoice records.\n\n'
             'Features:\n'
             '  • month (1-12), quarter (1-4) — seasonal timing\n'
             '  • tier_encoded (Platinum=4 → Bronze=1) — client value\n'
             '  • log_revenue, log_volume — client size (log-transformed)\n\n'
             'Hyperparameters: n_estimators=150, max_depth=3, lr=0.1\n'
             'Minimum 50 samples required — otherwise falls back to historical averages.',
             font_size=10, color=GRAY)

# Stage 2
add_shape(slide, Inches(0.8), Inches(4.5), Inches(5.8), Inches(2.0), WHITE)
add_shape(slide, Inches(0.8), Inches(4.5), Inches(0.06), Inches(2.0), SECONDARY)
add_text_box(slide, Inches(1.1), Inches(4.55), Inches(5.3), Inches(0.25),
             'Stage 2: Bound-Constrained Optimization', font_size=14, color=DARK_BG, bold=True)
add_text_box(slide, Inches(1.1), Inches(4.9), Inches(5.3), Inches(1.4),
             'Refines XGBoost predictions using data-driven bounds:\n\n'
             '  1. Learn bounds: Per-tier min/max from historical p95\n'
             '  2. Clip: recommended = clip(prediction, tier_min, tier_max)\n'
             '  3. Revenue feedback: If forecast ↓10% below historical, add +0.5%\n'
             '  4. Fallback: No model? Use historical average per client\n\n'
             'All constraints emerge from historical data — zero hardcoded business rules.\n'
             'This keeps recommendations both personalized and operationally safe.',
             font_size=10, color=GRAY)

# Right: Discount chart
disc_chart = os.path.join(ASSETS, 'chart_discount_by_tier.png')
if os.path.exists(disc_chart):
    add_image(slide, disc_chart, Inches(7.0), Inches(1.8), width=Inches(5.8), height=Inches(3.0))

# Right-bottom: Key stats
disc_stats = [
    ('3,633', 'Clients with\nrecommendations', PRIMARY),
    ('3.73%', 'Average\nrecommended rate', ACCENT1),
    ('3.71%', 'Median\nrecommended rate', SECONDARY),
    ('0-12%', 'Discount\nrange (clipped)', ACCENT3),
    ('Feedback', 'Revenue forecast\nfeeds discount model', ACCENT2),
]

for i, (val, label, color) in enumerate(disc_stats):
    x = Inches(7.0 + i * 1.25)
    add_shape(slide, x, Inches(5.2), Inches(1.1), Inches(1.2), WHITE)
    add_shape(slide, x, Inches(5.2), Inches(1.1), Inches(0.04), color)
    add_text_box(slide, x + Inches(0.05), Inches(5.25), Inches(1.0), Inches(0.3),
                 val, font_size=14, color=color, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, x + Inches(0.05), Inches(5.55), Inches(1.0), Inches(0.5),
                 label, font_size=8, color=GRAY, alignment=PP_ALIGN.CENTER)

add_footer(slide)


# =====================================================================
# SLIDE 14: MODEL INTERDEPENDENCIES
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'FLOW', 'Model Interdependencies & Feedback Loops',
                 'How the three models share data and influence each other')

# Flow diagram chart
flow = os.path.join(ASSETS, 'diagram_model_flow.png')
if os.path.exists(flow):
    add_image(slide, flow, Inches(0.3), Inches(1.8), width=Inches(12.7), height=Inches(5.5))

add_footer(slide)


# =====================================================================
# SLIDE 15: MODEL EVALUATION & METRICS
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'EVAL', 'Model Evaluation: Metrics & Methodology',
                 'How we measure model performance and what the numbers mean')

# Left: Metric definitions
add_text_box(slide, Inches(0.8), Inches(2.0), Inches(5.8), Inches(0.3),
             'Evaluation Metrics Used', font_size=18, color=DARK_BG, bold=True)

metrics_defs = [
    ('MAE — Mean Absolute Error', 'MAE = (1/n) * Σ|y_true - y_pred|\n\n'
     'Average absolute difference between predicted and actual revenue.\n'
     'In the same units as the target (DZD). Robust to outliers.\n'
     'Total Revenue MAE: 20.3M DZD (~8% of monthly average).', PRIMARY),
    ('MAPE — Mean Absolute Percentage Error', 'MAPE = (100%/n) * Σ|(y_true - y_pred) / y_true|\n\n'
     'Percentage error — scale-independent, interpretable across forms.\n'
     'Total Revenue MAPE: 7.96% (good). CLINKER MAPE: 50.9% (data sparse).\n'
     'Note: MAPE is undefined when actual=0; filtered in our implementation.', ACCENT1),
    ('RMSE — Root Mean Squared Error', 'RMSE = √[(1/n) * Σ(y_true - y_pred)²]\n\n'
     'Penalizes large errors more heavily than MAE (squared term).\n'
     'Total Revenue RMSE: 25.4M DZD. Used to detect high-variance predictions.\n'
     'RMSE ≥ MAE always — the gap indicates error variance.', ACCENT2),
]

for i, (title, body, _color) in enumerate(metrics_defs):
    y = Inches(2.5 + i * 1.55)
    add_shape(slide, Inches(0.8), y, Inches(5.8), Inches(1.35), WHITE)
    add_shape(slide, Inches(0.8), y, Inches(0.06), Inches(1.35),
              _color)
    add_text_box(slide, Inches(1.1), y + Inches(0.1), Inches(5.3), Inches(0.25),
                 title, font_size=13, color=DARK_BG, bold=True)
    add_text_box(slide, Inches(1.1), y + Inches(0.4), Inches(5.3), Inches(0.85),
                 body, font_size=9, color=GRAY)

# Right: Metrics chart
metrics_chart = os.path.join(ASSETS, 'chart_models_metrics.png')
if os.path.exists(metrics_chart):
    add_image(slide, metrics_chart, Inches(7.0), Inches(1.8), width=Inches(5.8), height=Inches(3.5))

# Right-bottom: Validation methodology
add_shape(slide, Inches(7.0), Inches(5.5), Inches(5.8), Inches(1.4), WHITE)
add_shape(slide, Inches(7.0), Inches(5.5), Inches(0.06), Inches(1.4), ACCENT3)
add_text_box(slide, Inches(7.3), Inches(5.55), Inches(5.3), Inches(0.25),
             'Validation Strategy', font_size=13, color=DARK_BG, bold=True)
add_text_box(slide, Inches(7.3), Inches(5.9), Inches(5.3), Inches(0.85),
             'Revenue Forecast: Time-ordered 80/20 split (no shuffle) + last 6 months\n'
             'holdout. Segmentation: No train/test split (unsupervised + deterministic).\n'
             'Discount: Full historical training + bound validation against p95 per tier.\n'
             'All metrics computed on periods with actuals available.',
             font_size=9, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 16: DATA SCIENCE CONCEPTS SUMMARY
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'DS CONCEPTS', 'Data Science & Machine Learning Concepts Applied',
                 'Key ML techniques used across the three models')

# Grid of concepts
concepts = [
    ('Ensemble Learning', 'Combining multiple models (Prophet + XGBoost)\nto get better predictions than any single model.\nAdaptive weighting learns which model to trust.', PRIMARY, 'Revenue'),
    ('Gradient Boosting', 'Sequential tree-building: each new tree corrects\nerrors of the previous ensemble. XGBoost uses\nregularization to prevent overfitting.', ACCENT3, 'Revenue, Discount'),
    ('Time-Series\nForecasting', 'Predicting future values based on historical patterns.\nRequires sequential train/test splits, lag features,\nand trend/seasonality decomposition.', ACCENT4, 'Revenue'),
    ('Unsupervised\nLearning', 'Finding hidden patterns without labeled data.\nK-Means groups clients by behavioral similarity.\nPCA reduces noise before clustering.', ACCENT1, 'Segmentation'),
    ('RFM Analysis', 'Industry standard for customer value assessment.\nRecency + Frequency + Monetary weighted composite.\n95th percentile capping protects against outliers.', SECONDARY, 'Segmentation'),
    ('Cross-Validation\nfor Time-Series', 'Unlike random CV, time-series CV respects\ntemporal order. Walk-forward validation or\ntime-ordered split with lookahead prevention.', ACCENT2, 'Revenue'),
    ('Feature\nEngineering', 'Most impactful step in the ML pipeline. Lag features\nencode history, rolling stats smooth noise, log transforms\nnormalize skewed distributions like revenue.', PRIMARY, 'All'),
    ('Data-Driven\nOptimization', 'Bounds learned from historical data rather than\nbusiness rules. Min/max per tier from p95.\nRevenue forecast as contextual feedback.', SECONDARY, 'Discount'),
]

for i, (title, desc, color, models_used) in enumerate(concepts):
    col = i % 4
    row = i // 4
    x = Inches(0.5 + col * 3.15)
    y = Inches(1.9 + row * 2.6)

    card = add_rounded_rect(slide, x, y, Inches(2.9), Inches(2.3), WHITE)
    add_shape(slide, x, y, Inches(2.9), Inches(0.05), color)

    add_text_box(slide, x + Inches(0.15), y + Inches(0.15), Inches(2.6), Inches(0.4),
                 title, font_size=11, color=DARK_BG, bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, x + Inches(0.15), y + Inches(0.55), Inches(2.6), Inches(1.1),
                 desc, font_size=9, color=GRAY, alignment=PP_ALIGN.CENTER)

    # Used in badge
    used_badge = add_rounded_rect(slide, x + Inches(0.5), y + Inches(1.8),
                                   Inches(1.9), Inches(0.3), RGBColor(0xef, 0xf0, 0xf3))
    tf = used_badge.text_frame
    p = tf.paragraphs[0]
    p.text = f'Used in: {models_used}'
    p.font.size = Pt(8)
    p.font.color.rgb = color
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER

add_footer(slide)


# =====================================================================
# SLIDE 17: SUMMARY & KEY TAKEAWAYS
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, LIGHT_BG)
add_phase_header(slide, 'SUMMARY', 'Key Takeaways & Architecture Decisions',
                 'What was built, why it matters, and where it goes next')

# Three columns for three models
model_summaries = [
    ('Revenue Forecast', 'Prophet + XGBoost Ensemble',
     ['Best model per form via adaptive weight',
      'Total Revenue MAPE: 7.96%',
      'CLINKER uses Prophet (data sparse)',
      'SAC/VRAC favor XGBoost (feature-rich)',
      '3-month horizon with 95% CI',
      'Per-form breakdown (4 targets)'],
     PRIMARY),
    ('Client Segmentation', 'RFM + K-Means Hybrid',
     ['3,633 clients segmented',
      '4 value tiers (P/G/S/B)',
      '5 behavioral clusters',
      'RFM score [0-100] per client',
      'Revenue level (H/M/L)',
      'Deterministic + unsupervised'],
     ACCENT3),
    ('Discount Rec.', 'XGBoost + Optimization',
     ['Per-client discount rate',
      'Data-driven bounds (no hardcoded rules)',
      'Revenue forecast feedback loop',
      '3.73% avg. recommended rate',
      'Range: 0-12% after clipping',
      'Fallback: historical averages'],
     SECONDARY),
]

for i, (title, subtitle, points, color) in enumerate(model_summaries):
    x = Inches(0.6 + i * 4.1)
    card = add_rounded_rect(slide, x, Inches(2.0), Inches(3.8), Inches(3.5), WHITE)
    add_shape(slide, x, Inches(2.0), Inches(3.8), Inches(0.06), color)

    add_text_box(slide, x + Inches(0.2), Inches(2.1), Inches(3.4), Inches(0.3),
                 title, font_size=16, color=color, bold=True)
    add_text_box(slide, x + Inches(0.2), Inches(2.4), Inches(3.4), Inches(0.25),
                 subtitle, font_size=11, color=DARK_BG)

    for j, point in enumerate(points):
        py = Inches(2.8 + j * 0.4)
        add_shape(slide, x + Inches(0.25), py + Inches(0.08), Inches(0.12), Inches(0.12), color)
        add_text_box(slide, x + Inches(0.45), py, Inches(3.1), Inches(0.35),
                     point, font_size=9, color=GRAY)

# Bottom: Architecture decisions & future work
add_shape(slide, Inches(0.6), Inches(5.8), Inches(5.8), Inches(1.1), WHITE)
add_shape(slide, Inches(0.6), Inches(5.8), Inches(0.06), Inches(1.1), ACCENT1)
add_text_box(slide, Inches(0.9), Inches(5.85), Inches(5.3), Inches(0.25),
             'Why This Architecture?', font_size=13, color=DARK_BG, bold=True)
add_text_box(slide, Inches(0.9), Inches(6.15), Inches(5.3), Inches(0.65),
             '• Feature Store separates engineering from modeling\n'
             '• Ensemble captures both trend (Prophet) and features (XGBoost)\n'
             '• Adaptive weights eliminate manual model selection per form\n'
             '• Modular: each model can improve independently',
             font_size=9, color=GRAY)

add_shape(slide, Inches(6.8), Inches(5.8), Inches(5.8), Inches(1.1), WHITE)
add_shape(slide, Inches(6.8), Inches(5.8), Inches(0.06), Inches(1.1), ACCENT2)
add_text_box(slide, Inches(7.1), Inches(5.85), Inches(5.3), Inches(0.25),
             'Future Directions', font_size=13, color=DARK_BG, bold=True)
add_text_box(slide, Inches(7.1), Inches(6.15), Inches(5.3), Inches(0.65),
             '• Live DB connection (replace CSV drops)\n'
             '• Auto-retraining on drift detection\n'
             '• A/B testing framework for discount recs\n'
             '• Macroeconomic indicators as external features',
             font_size=9, color=GRAY)

add_footer(slide)


# =====================================================================
# SLIDE 18: THANK YOU
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, DARK_BG)

add_text_box(slide, Inches(1.5), Inches(2.0), Inches(10), Inches(1.0),
             'Thank You', font_size=60, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

add_shape(slide, Inches(5.5), Inches(3.2), Inches(2.3), Inches(0.04), PRIMARY)

add_text_box(slide, Inches(1.5), Inches(3.5), Inches(10), Inches(0.6),
             'Feature Store to AI Models — GICA Commercial ML Pipeline',
             font_size=22, color=RGBColor(0x9c, 0xa3, 0xaf), alignment=PP_ALIGN.CENTER)

# Tech stack tags
tags = ['Feature Store', 'Prophet', 'XGBoost', 'K-Means', 'scikit-learn', 'Streamlit', 'Docker']
for i, tag in enumerate(tags):
    x = Inches(1.8 + i * 1.5)
    y = Inches(4.4)
    tag_shape = add_rounded_rect(slide, x, y, Inches(1.3), Inches(0.4),
                                  RGBColor(0x1a, 0x40, 0x6e))
    tf = tag_shape.text_frame
    p = tf.paragraphs[0]
    p.text = tag
    p.font.size = Pt(10)
    p.font.color.rgb = RGBColor(0x9c, 0xa3, 0xaf)
    p.font.name = 'Calibri'
    p.alignment = PP_ALIGN.CENTER
    tag_shape.text_frame.margin_top = Pt(4)

add_text_box(slide, Inches(1.5), Inches(5.2), Inches(10), Inches(0.4),
             'Questions & Discussion', font_size=16, color=GRAY, alignment=PP_ALIGN.CENTER)

add_shape(slide, Inches(0), Inches(6.8), Inches(13.333), Inches(0.7),
          RGBColor(0x0d, 0x1b, 0x2e))
add_text_box(slide, Inches(0.8), Inches(6.9), Inches(5), Inches(0.4),
             'July 2026', font_size=12, color=RGBColor(0x6b, 0x72, 0x80))
add_text_box(slide, Inches(8), Inches(6.9), Inches(5), Inches(0.4),
             'GICA - Groupe des Ciments d\'Algérie', font_size=12,
             color=RGBColor(0x6b, 0x72, 0x80), alignment=PP_ALIGN.RIGHT)


# ===== SAVE =====
output_path = 'GICA_FS_to_AI_Models.pptx'
prs.save(output_path)
print(f'Presentation saved: {output_path}')
print(f'Total slides: {len(prs.slides)}')
print(f'File size: {os.path.getsize(output_path) / 1024:.1f} KB')
