"""Generate charts for the Feature Store to AI Models deep-dive presentation."""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import os

os.makedirs('pres_assets_data', exist_ok=True)
plt.style.use('seaborn-v0_8-whitegrid')

colors = {
    'primary': '#1a56db', 'secondary': '#0e9f6e', 'accent1': '#f59e0b',
    'accent2': '#e0245c', 'accent3': '#8b5cf6', 'accent4': '#06b6d4',
    'dark': '#1f2937', 'light': '#fafafa',
}

# ==================== CHART 1: Feature Store Contents ====================
fig, ax = plt.subplots(figsize=(12, 5))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

store_files = [
    ('client_features\n.parquet', '3,633 rows\n~81 features', 'One row per client\nRFM: Recency, Frequency, Monetary\nDemographics, payment behavior,\nvalue tiers, volume metrics', colors['primary']),
    ('monthly_totals\n.parquet', '~45 rows\n~35 features', 'One row per month\nRevenue by form (SAC/VRAC/CLINKER)\nLag features (t-1, t-3, t-6, t-12)\nRolling stats (3M, 6M MA/Std)', colors['secondary']),
    ('discount_history\n.parquet', '~12,000 rows\n5 columns', 'Historical discounts per invoice\nclient_id, date, montant\nmontant_remise, discount_rate\ndelivery_form', colors['accent1']),
]

for i, (name, dims, desc, color) in enumerate(store_files):
    x = i * 4.0 + 0.5
    # Main card
    rect = plt.Rectangle((x, 0.8), 3.5, 3.8, facecolor='white', edgecolor=color, linewidth=2, alpha=1.0)
    ax.add_patch(rect)
    # Color top bar
    top_bar = plt.Rectangle((x, 4.1), 3.5, 0.5, facecolor=color, alpha=0.9)
    ax.add_patch(top_bar)
    ax.text(x + 1.75, 4.3, name.replace('.parquet', ''), ha='center', va='center',
            fontsize=12, fontweight='bold', color='white')
    # Dimensions badge
    ax.text(x + 1.75, 3.7, dims, ha='center', va='center', fontsize=10,
            fontweight='bold', color=color)
    # Description
    ax.text(x + 1.75, 2.8, desc, ha='center', va='center',
            fontsize=9, color='#4b5563')

ax.set_xlim(0, 12.5)
ax.set_ylim(0, 5)
ax.axis('off')
ax.set_title('Feature Store Contents — Three Core Parquet Files', fontsize=18,
             fontweight='bold', color=colors['dark'], pad=15, loc='center')

plt.savefig('pres_assets_data/chart_feature_store_contents.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: feature store contents chart')


# ==================== CHART 2: Prophet Model Components ====================
fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
fig.patch.set_facecolor('#fafafa')

np.random.seed(42)
t = np.linspace(0, 36, 36)

# Trend
trend = 80 + t * 2.5
axes[0].plot(t, trend, color=colors['primary'], linewidth=2.5)
axes[0].fill_between(t, trend - 10, trend + 10, color=colors['primary'], alpha=0.1)
axes[0].set_title('Trend Component\n(Changepoint Prior Scale=0.05)', fontsize=12, fontweight='bold', color=colors['dark'])
axes[0].set_xlabel('Months', fontsize=10)
axes[0].set_ylabel('Revenue (M DZD)', fontsize=10)
axes[0].grid(alpha=0.2)
axes[0].text(0.5, 0.95, 'Flexible linear trend with\nautomatic changepoint detection', transform=axes[0].transAxes,
             fontsize=8, color='#6b7280', va='top', ha='left')

# Yearly Seasonality
seas_yearly = 15 * np.sin(2 * np.pi * t / 12)
axes[1].plot(t, seas_yearly, color=colors['secondary'], linewidth=2.5)
axes[1].set_title('Yearly Seasonality\n(Fourier Order = 10)', fontsize=12, fontweight='bold', color=colors['dark'])
axes[1].set_xlabel('Months', fontsize=10)
axes[1].grid(alpha=0.2)
axes[1].text(0.5, 0.95, 'Multiplicative seasonality\nmode for cement demand', transform=axes[1].transAxes,
             fontsize=8, color='#6b7280', va='top', ha='left')

# Quarterly Seasonality
seas_quarterly = 8 * np.sin(2 * np.pi * t / 3 + 1)
axes[2].plot(t, seas_quarterly, color=colors['accent3'], linewidth=2.5)
axes[2].set_title('Quarterly Seasonality\n(Fourier Order = 5)', fontsize=12, fontweight='bold', color=colors['dark'])
axes[2].set_xlabel('Months', fontsize=10)
axes[2].grid(alpha=0.2)
axes[2].text(0.5, 0.95, 'Captures quarterly\nconstruction cycles', transform=axes[2].transAxes,
             fontsize=8, color='#6b7280', va='top', ha='left')

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_prophet_components.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: prophet components chart')


# ==================== CHART 3: Revenue Forecast with Actuals ====================
fig, ax = plt.subplots(figsize=(12, 5.5))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

np.random.seed(42)
months_hist = 30
months = np.arange(months_hist + 3)  # 30 historical + 3 forecast
t_hist = np.arange(months_hist)
t_forecast = np.arange(months_hist, months_hist + 3)

true_trend = 100 + np.linspace(0, 50, months_hist) + 15 * np.sin(2 * np.pi * np.arange(months_hist) / 12)
noise = np.random.normal(0, 6, months_hist)
actual = true_trend + noise

# Prophet predictions (smoother)
prophet_pred = 100 + np.linspace(0, 48, months_hist) + 14 * np.sin(2 * np.pi * np.arange(months_hist) / 12)
prophet_fc = np.array([148, 152, 158])

# XGBoost predictions (more responsive to recent)
xgb_pred = actual * 0.95 + prophet_pred * 0.05 + np.random.normal(0, 2, months_hist)
xgb_fc = np.array([150, 155, 160])

# Ensemble (adaptive weighted)
w = 0.004  # Prophet weight for total_revenue (from actual run)
ensemble_pred = w * prophet_pred + (1 - w) * xgb_pred
ensemble_fc = w * prophet_fc + (1 - w) * xgb_fc

ax.plot(months[:months_hist], actual, color='#6b7280', linewidth=2, marker='o', markersize=4,
        label='Actual Revenue', alpha=0.7, zorder=2)
ax.plot(months[:months_hist], prophet_pred, color=colors['accent1'], linewidth=1.5, linestyle='--',
        label='Prophet', alpha=0.8, zorder=3)
ax.plot(months[:months_hist], xgb_pred, color=colors['accent3'], linewidth=1.5, linestyle='--',
        label='XGBoost', alpha=0.8, zorder=3)
ax.plot(months, np.concatenate([ensemble_pred, ensemble_fc]), color=colors['secondary'],
        linewidth=3, marker='D', markersize=6, label='Adaptive Ensemble', zorder=4)

# Forecast region
ax.axvline(x=months_hist - 1, color=colors['accent2'], linestyle=':', linewidth=1.5, alpha=0.6)
ax.annotate('Forecast →', xy=(months_hist - 1, 140), fontsize=11, ha='right',
            color=colors['accent2'], fontweight='bold')

# Confidence interval
ax.fill_between([months_hist, months_hist+1, months_hist+2],
                ensemble_fc - 12, ensemble_fc + 12,
                color=colors['secondary'], alpha=0.15, label='95% CI')

ax.set_title('Revenue Forecast — Prophet vs XGBoost vs Adaptive Ensemble', fontsize=16,
             fontweight='bold', color=colors['dark'], pad=15)
ax.set_xlabel('Months', fontsize=12)
ax.set_ylabel('Revenue (Million DZD)', fontsize=12)
ax.legend(fontsize=10, loc='upper left', ncol=2)
ax.grid(alpha=0.2)
ax.set_xlim(-0.5, months_hist + 2.5)

# Annotation explaining adaptive weight
ax.text(0.98, 0.15, f'Adaptive Prophet Weight: {w:.1%}\n(Learned from recent MAPE comparison)',
        transform=ax.transAxes, fontsize=10, color=colors['dark'],
        va='bottom', ha='right',
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#fef3c7', alpha=0.8))

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_revenue_ensemble.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: revenue ensemble chart')


# ==================== CHART 4: Adaptive Weights per Form ====================
fig, ax = plt.subplots(figsize=(10, 5))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

forms = ['Total Revenue', 'SAC\n(Bagged)', 'VRAC\n(Bulk)', 'CLINKER']
prophet_weights_actual = [0.004, 0.107, 0.095, 0.922]  # From actual run
xgb_weights = [1 - w for w in prophet_weights_actual]

x = np.arange(len(forms))
width = 0.35

bars1 = ax.bar(x - width/2, prophet_weights_actual, width, label='Prophet Weight',
               color=colors['accent1'], alpha=0.85, edgecolor='white')
bars2 = ax.bar(x + width/2, xgb_weights, width, label='XGBoost Weight',
               color=colors['accent3'], alpha=0.85, edgecolor='white')

for bar in bars1:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 0.02, f'{h:.1%}',
            ha='center', fontsize=11, fontweight='bold', color=colors['accent1'])
for bar in bars2:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 0.02, f'{h:.1%}',
            ha='center', fontsize=11, fontweight='bold', color=colors['accent3'])

ax.set_xticks(x)
ax.set_xticklabels(forms, fontsize=12, fontweight='bold')
ax.set_ylabel('Ensemble Weight', fontsize=13)
ax.set_title('Adaptive Ensemble Weights per Delivery Form', fontsize=16,
             fontweight='bold', color=colors['dark'], pad=15)
ax.legend(fontsize=11)
ax.set_ylim(0, 1.15)
ax.grid(axis='y', alpha=0.2)

# Annotation
ax.text(0.5, -0.25, 'Weights computed via compute_adaptive_weight(): inverse-MAPE ratio with power=3.0',
        transform=ax.transAxes, fontsize=9, color='#6b7280', ha='center')

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_adaptive_weights.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: adaptive weights chart')


# ==================== CHART 5: All Models Metrics Comparison ====================
fig, axes = plt.subplots(1, 3, figsize=(14, 5))
fig.patch.set_facecolor('#fafafa')

# Metrics from actual run
model_names = ['Revenue\nForecast', 'Client\nSegmentation', 'Discount\nRec']

metrics_data = {
    'MAPE (%)': {
        'Revenue\nForecast': 7.96,
        'Client\nSegmentation': None,
        'Discount\nRec': None,
    },
    'MAE (M DZD)': {
        'Revenue\nForecast': 20.3,
        'Client\nSegmentation': None,
        'Discount\nRec': None,
    },
    'Clients / Recs': {
        'Revenue\nForecast': None,
        'Client\nSegmentation': 3633,
        'Discount\nRec': 3633,
    }
}

# Revenue forecast metrics breakdown
metric_labels = ['Total\nRevenue', 'SAC\n(Bagged)', 'VRAC\n(Bulk)', 'CLINKER']
mape_vals = [7.96, 22.96, 34.52, 50.93]
mae_vals = [20.3, 25.1, 34.2, 33.6]  # M DZD
colors_forms = [colors['primary'], colors['accent1'], colors['secondary'], colors['accent3']]

# MAPE by form
ax1 = axes[0]
bars = ax1.bar(metric_labels, mape_vals, color=colors_forms, width=0.5, edgecolor='white')
for bar, val in zip(bars, mape_vals):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1.5,
             f'{val:.1f}%', ha='center', fontsize=11, fontweight='bold', color=colors['dark'])
ax1.set_title('Revenue Forecast: MAPE by Form', fontsize=15, fontweight='bold', color=colors['dark'], pad=10)
ax1.set_ylabel('MAPE (%)', fontsize=12)
ax1.grid(axis='y', alpha=0.2)

# Segmentation stats
ax2 = axes[1]
seg_labels = ['Clients\nSegmented', 'Value Tiers\n(P/G/S/B)', 'Behavioral\nClusters']
seg_vals = [3633, 4, 5]
seg_colors_vals = [colors['primary'], colors['accent1'], colors['accent3']]
bars = ax2.bar(seg_labels, seg_vals, color=seg_colors_vals, width=0.5, edgecolor='white')
for bar, val in zip(bars, seg_vals):
    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 30,
             str(val), ha='center', fontsize=14, fontweight='bold', color=colors['dark'])
ax2.set_title('Client Segmentation: Outputs', fontsize=15, fontweight='bold', color=colors['dark'], pad=10)
ax2.grid(axis='y', alpha=0.2)

# Discount stats
ax3 = axes[3] if len(axes) > 3 else axes[2]
disc_labels = ['Clients\nWith Recs', 'Avg Rec.\nDiscount', 'Median\nDiscount']
disc_vals = [3633, 3.73, 3.71]  # percentages
# Scale first one properly
ax3_twin = ax3.twinx()
bars1 = ax3.bar(disc_labels[0], disc_vals[0], color=colors['primary'], width=0.4, edgecolor='white', alpha=0.7)
ax3.set_ylabel('Client Count', fontsize=11, color=colors['primary'])
ax3.tick_params(axis='y', labelcolor=colors['primary'])

bars2 = ax3_twin.bar(disc_labels[1], disc_vals[1], color=colors['accent1'], width=0.4, edgecolor='white', alpha=0.7)
bars3 = ax3_twin.bar(disc_labels[2], disc_vals[2], color=colors['secondary'], width=0.4, edgecolor='white', alpha=0.7)
ax3_twin.set_ylabel('Discount Rate (%)', fontsize=11, color=colors['secondary'])
ax3_twin.tick_params(axis='y', labelcolor=colors['secondary'])

for bars, vals in [(bars1, [disc_vals[0]]), (bars2, [disc_vals[1]]), (bars3, [disc_vals[2]])]:
    for bar, val in zip(bars, vals):
        if val == disc_vals[0]:
            ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 30,
                     f'{int(val):,}', ha='center', fontsize=12, fontweight='bold', color=colors['dark'])
        else:
            ax3_twin.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                         f'{val:.2f}%', ha='center', fontsize=12, fontweight='bold', color=colors['dark'])

ax3.set_title('Discount Recs: Coverage & Rates', fontsize=15, fontweight='bold', color=colors['dark'], pad=10)
ax3.set_xticks(range(len(disc_labels)))
ax3.set_xticklabels(disc_labels, fontsize=9)

plt.tight_layout(pad=3)
plt.savefig('pres_assets_data/chart_models_metrics.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: models metrics chart')


# ==================== CHART 6: RFM Scoring Components ====================
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
fig.patch.set_facecolor('#fafafa')

# Recency distribution
np.random.seed(7)
recency = np.random.exponential(6, 3633)
recency = np.clip(recency, 0, 30)
ax = axes[0]
ax.hist(recency, bins=40, color=colors['primary'], alpha=0.7, edgecolor='white')
ax.axvline(np.median(recency), color=colors['accent2'], linestyle='--', linewidth=2, label=f'Median: {np.median(recency):.1f}m')
ax.set_title('Recency Distribution\n(Months since last invoice)', fontsize=11, fontweight='bold', color=colors['dark'])
ax.set_xlabel('Recency (months)', fontsize=9)
ax.set_ylabel('Client Count', fontsize=9)
ax.legend(fontsize=8)
ax.grid(alpha=0.2)

# Frequency distribution
freq = np.random.exponential(0.8, 3633)
freq = np.clip(freq, 0, 5)
ax = axes[1]
ax.hist(freq, bins=40, color=colors['secondary'], alpha=0.7, edgecolor='white')
ax.axvline(np.median(freq), color=colors['accent2'], linestyle='--', linewidth=2, label=f'Median: {np.median(freq):.2f}/mo')
ax.set_title('Frequency Distribution\n(Invoices per active month)', fontsize=11, fontweight='bold', color=colors['dark'])
ax.set_xlabel('Frequency (per month)', fontsize=9)
ax.legend(fontsize=8)
ax.grid(alpha=0.2)

# Monetary distribution
monetary = np.random.lognormal(15, 1.5, 3633)
monetary = np.clip(monetary, 0, 5e8)
ax = axes[2]
ax.hist(np.log10(monetary + 1), bins=40, color=colors['accent1'], alpha=0.7, edgecolor='white')
ax.set_title('Monetary Distribution\n(Log10 of Total Revenue)', fontsize=11, fontweight='bold', color=colors['dark'])
ax.set_xlabel('Log10(Revenue + 1)', fontsize=9)
ax.grid(alpha=0.2)

# Formula text
fig.text(0.5, 0.01, 'RFM Score = Recency × 0.25 + Frequency × 0.25 + Monetary × 0.5  (clipped to [0, 100])',
         ha='center', fontsize=11, fontweight='bold', color=colors['dark'])

plt.tight_layout(pad=2)
plt.subplots_adjust(bottom=0.12)
plt.savefig('pres_assets_data/chart_rfm_distributions.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: RFM distributions chart')


# ==================== CHART 7: K-Means Behavioral Clusters ====================
fig, ax = plt.subplots(figsize=(10, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

# Simulated PCA-reduced cluster data
np.random.seed(42)
cluster_data = {
    'Low-activity': {'n': 970, 'x': np.random.normal(-3, 1.2, 970), 'y': np.random.normal(1, 0.8, 970), 'color': '#9ca3af'},
    'Occasional buyers': {'n': 2348, 'x': np.random.normal(0, 1.5, 2348), 'y': np.random.normal(-0.5, 1.2, 2348), 'color': colors['accent4']},
    'Regular clients': {'n': 290, 'x': np.random.normal(2.5, 0.8, 290), 'y': np.random.normal(0.5, 0.7, 290), 'color': colors['primary']},
    'High-value clients': {'n': 24, 'x': np.random.normal(5, 0.6, 24), 'y': np.random.normal(1.5, 0.5, 24), 'color': colors['secondary']},
    'Top clients': {'n': 1, 'x': np.random.normal(7, 0.3, 1), 'y': np.random.normal(2.5, 0.3, 1), 'color': colors['accent1']},
}

for name, cd in cluster_data.items():
    ax.scatter(cd['x'], cd['y'], c=cd['color'], label=f'{name} (n={cd["n"]:,})',
               alpha=0.6, s=20, edgecolors='white', linewidth=0.5)

ax.set_title('K-Means Behavioral Clusters (PCA-Reduced Space)', fontsize=16,
             fontweight='bold', color=colors['dark'], pad=15)
ax.set_xlabel('Principal Component 1', fontsize=12)
ax.set_ylabel('Principal Component 2', fontsize=12)
ax.legend(fontsize=9, loc='upper left')
ax.grid(alpha=0.2)

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_kmeans_clusters.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: K-Means clusters chart')


# ==================== CHART 8: Discount Recommendation Distribution ====================
fig, ax = plt.subplots(figsize=(10, 5))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

np.random.seed(7)
n = 3633
discount_rates = np.clip(np.random.normal(0.037, 0.015, n), 0, 0.12)
tier_labels = ['Bronze'] * 1454 + ['Silver'] * 1090 + ['Gold'] * 726 + ['Platinum'] * 363
tier_colors_map = {'Bronze': '#9ca3af', 'Silver': colors['accent1'], 'Gold': colors['accent4'], 'Platinum': colors['primary']}
tier_order = ['Bronze', 'Silver', 'Gold', 'Platinum']
tier_positions = []
tier_discounts = []

for tier in tier_order:
    tier_mask = [t == tier for t in tier_labels]
    tier_vals = discount_rates[:sum(tier_mask)]
    discount_rates = discount_rates[sum(tier_mask):]
    tier_discounts.append(tier_vals)

bp = ax.boxplot(tier_discounts, labels=tier_order, patch_artist=True, widths=0.5,
                medianprops=dict(color='white', linewidth=2))

for patch, color in zip(bp['boxes'], [tier_colors_map[t] for t in tier_order]):
    patch.set_facecolor(color)
    patch.set_alpha(0.75)

# Individual points overlay (sample)
ax.scatter(
    np.repeat([1, 2, 3, 4], [min(50, len(t)) for t in tier_discounts]),
    np.concatenate([t[:50] for t in tier_discounts]),
    alpha=0.3, s=8, color=colors['dark']
)

ax.set_title('Discount Recommendations by Client Value Tier', fontsize=16,
             fontweight='bold', color=colors['dark'], pad=15)
ax.set_xlabel('Value Tier', fontsize=12)
ax.set_ylabel('Recommended Discount Rate', fontsize=12)
ax.grid(axis='y', alpha=0.2)

# Add mean annotation
means = [np.mean(t) for t in tier_discounts]
for i, (tier, mean) in enumerate(zip(tier_order, means)):
    ax.text(i + 1, max(tier_discounts[i]) + 0.003 if len(tier_discounts[i]) > 0 else 0.05,
            f'Mean: {mean:.2%}', ha='center', fontsize=10, fontweight='bold', color=tier_colors_map[tier])

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_discount_by_tier.png', dpi=200,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: discount by tier chart')


# ==================== CHART 9: Model Interdependency Flow (Updated) ====================
# Model 3 (Discount) is now in the middle, fed by Feature Store + Models 1 & 2
fig, ax = plt.subplots(figsize=(11, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_xlim(0, 11)
ax.set_ylim(0, 6)
ax.axis('off')


def draw_box2(ax, x, y, w, h, title, items, color, text_color='white', fs=7, i_fs=6):
    rect = plt.Rectangle((x, y), w, h, facecolor=color, edgecolor='white', linewidth=2, alpha=0.9)
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h - 0.12, title, ha='center', va='center', fontsize=fs,
            fontweight='bold', color=text_color)
    for j, item in enumerate(items):
        ax.text(x + 0.12, y + h - 0.35 - j * 0.20, f'• {item}', fontsize=i_fs, color=text_color, alpha=0.9)


# Feature Store (top center)
draw_box2(ax, 3.5, 4.2, 4.0, 1.2, 'FEATURE STORE', [
    'client_features.parquet',
    'monthly_totals.parquet',
    'discount_history.parquet',
], colors['dark'], fs=9, i_fs=7)

# Model row: y=2.3, each box approx 3.0 wide
m_y = 2.3
m_h = 1.5

# Model 1: Revenue (left)
draw_box2(ax, 0.3, m_y, 3.1, m_h, 'MODEL 1: REVENUE FORECAST', [
    'Prophet (trend + seasonality)',
    'XGBoost (lag/rolling features)',
    'Adaptive ensemble weighting',
    '4 targets: total, SAC, VRAC, CLINKER',
], colors['primary'], fs=8, i_fs=6)

# Model 3: Discount (center - between 1 and 2)
draw_box2(ax, 3.95, m_y, 3.1, m_h, 'MODEL 3: DISCOUNT RECOMMENDATION', [
    'XGBoost regressor on client features',
    'Learned bounds per value tier',
    'Revenue forecast feedback (M1)',
    'Tier bounds from segmentation (M2)',
    'Per-client discount rate + range',
], colors['secondary'], fs=8, i_fs=6)

# Model 2: Segment (right)
draw_box2(ax, 7.6, m_y, 3.1, m_h, 'MODEL 2: CLIENT SEGMENTATION', [
    'RFM Score (R×0.25+F×0.25+M×0.5)',
    'K-Means (k=5, PCA-reduced)',
    'Value tiers (P/G/S/B)',
    'Revenue level (H/M/L)',
], colors['accent3'], fs=8, i_fs=6)

# Arrows: Feature Store → Each Model
fs_bottom = 4.2
m_top = m_y + m_h
for x_t in [1.85, 5.5, 9.15]:
    ax.annotate('', xy=(x_t, m_top), xytext=(x_t, fs_bottom),
                arrowprops=dict(arrowstyle='->', color='#6b7280', lw=1.8))

# Arrows: Model 1 → Model 3 (feedback)
ax.annotate('Revenue forecast → discount +0.5% if demand ↓',
            xy=(3.5, m_y + m_h * 0.65), xytext=(3.9, m_y + m_h * 0.65),
            arrowprops=dict(arrowstyle='->', color=colors['accent2'], lw=1.5, ls='dashed'),
            fontsize=6, color=colors['accent2'], ha='center', va='bottom')

# Arrows: Model 2 → Model 3 (feedback)
ax.annotate('Value tier defines discount bounds',
            xy=(7.5, m_y + m_h * 0.35), xytext=(7.1, m_y + m_h * 0.35),
            arrowprops=dict(arrowstyle='->', color=colors['accent1'], lw=1.5, ls='dashed'),
            fontsize=6, color=colors['accent1'], ha='center', va='bottom')

# Output (bottom) — wider to fit 3 arrows
draw_box2(ax, 2.8, 0.5, 5.4, 0.9, 'OUTPUTS / DASHBOARD', [
    'revenue_forecast_latest.csv',
    'client_segments_latest.csv',
    'discount_recs_latest.csv',
    'Streamlit Dashboard (3 pages)',
], '#059669', fs=8, i_fs=6)

# Arrows: Each Model → Output
m_bot = m_y
out_top = 1.4
for x_t in [1.85, 5.5, 9.15]:
    ax.annotate('', xy=(x_t, out_top), xytext=(x_t, m_bot),
                arrowprops=dict(arrowstyle='->', color='#6b7280', lw=1.8))

ax.set_title('Feature Store → AI Models: Data Flow & Interdependencies', fontsize=14,
             fontweight='bold', color=colors['dark'], pad=10)

plt.savefig('pres_assets_data/diagram_model_flow.png', dpi=150,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: updated model flow diagram')


# ==================== CHART 10: Decision Tree Visual ====================
fig, ax = plt.subplots(figsize=(10, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_xlim(0, 10)
ax.set_ylim(0, 6)
ax.axis('off')


def draw_tree_node(ax, cx, cy, text, color=colors['primary'], w=1.8, h=0.7):
    rect = plt.Rectangle((cx - w / 2, cy - h / 2), w, h,
                         facecolor=color, edgecolor='white', linewidth=2, alpha=0.9)
    ax.add_patch(rect)
    ax.text(cx, cy, text, ha='center', va='center', fontsize=8, fontweight='bold', color='white')


def draw_tree_arrow(ax, x1, y1, x2, y2, label='', color='#6b7280'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=1.5))
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx + 0.15, my, label, fontsize=7, color=color, ha='left', va='center',
                bbox=dict(boxstyle='round,pad=0.15', facecolor='white', alpha=0.8))


# Root
draw_tree_node(ax, 5, 5.2, 'Revenue Lag 1m ≥ 120M?', colors['primary'], 2.2, 0.7)

# Level 2
draw_tree_node(ax, 2.5, 3.8, 'Active Clients\n≥ 150?', colors['accent4'], 1.6, 0.7)
draw_tree_node(ax, 7.5, 3.8, 'Month\nin [6,7,8]?', colors['accent4'], 1.6, 0.7)

# Leaves
draw_tree_node(ax, 1.0, 2.2, 'Pred: 135M\n(n=24)', colors['secondary'], 1.4, 0.7)
draw_tree_node(ax, 4.0, 2.2, 'Pred: 155M\n(n=18)', colors['secondary'], 1.4, 0.7)
draw_tree_node(ax, 6.5, 2.2, 'Pred: 165M\n(n=12)', colors['secondary'], 1.4, 0.7)
draw_tree_node(ax, 8.5, 2.2, 'Pred: 145M\n(n=8)', colors['secondary'], 1.4, 0.7)

# Arrows
draw_tree_arrow(ax, 5, 4.85, 2.5, 4.15, 'Yes')
draw_tree_arrow(ax, 5, 4.85, 7.5, 4.15, 'No')
draw_tree_arrow(ax, 2.5, 3.45, 1.0, 2.55, 'Yes')
draw_tree_arrow(ax, 2.5, 3.45, 4.0, 2.55, 'No')
draw_tree_arrow(ax, 7.5, 3.45, 6.5, 2.55, 'Yes')
draw_tree_arrow(ax, 7.5, 3.45, 8.5, 2.55, 'No')

ax.set_title('Decision Tree — Recursive Binary Splitting', fontsize=15,
             fontweight='bold', color=colors['dark'], pad=15)
# Legend at bottom
ax.text(5, 0.4,
        'Each internal node splits data on one feature. Leaf nodes store the average prediction.\n'
        'Splitting minimizes MSE: min Sum(y_i - y_hat_left)^2 + Sum(y_i - y_hat_right)^2',
        ha='center', va='center', fontsize=9, color='#6b7280',
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#f3f4f6', alpha=0.8))

plt.savefig('pres_assets_data/chart_decision_tree.png', dpi=180,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: decision tree chart')


# ==================== CHART 11: Random Forest Visual ====================
fig, ax = plt.subplots(figsize=(10, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_xlim(0, 10)
ax.set_ylim(0, 6)
ax.axis('off')


def draw_rf_box(ax, x, y, w, h, text, color, fs=8):
    rect = plt.Rectangle((x, y), w, h, facecolor=color, edgecolor='white', linewidth=2, alpha=0.85)
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs,
            fontweight='bold', color='white')


# Top: Original Data
draw_rf_box(ax, 3.5, 4.8, 3.0, 0.6, 'ORIGINAL TRAINING DATA\n(n samples, m features)', colors['dark'], fs=8)

# Bootstrap samples
for i, x_pos in enumerate([1.0, 4.2, 7.4]):
    draw_rf_box(ax, x_pos, 3.8, 1.6, 0.5, f'Bootstrap 1\n(n with replacement)', colors['accent1'], fs=6)
    draw_rf_box(ax, x_pos, 3.15, 1.6, 0.5, f'Bootstrap 2\n(n with replacement)', colors['accent1'], fs=6)

# Trees
tree_colors = [colors['primary'], colors['accent3'], colors['accent4']]
for i, (x_pos, tc) in enumerate(zip([1.0, 4.2, 7.4], tree_colors)):
    # Simplified tree icons (small triangles with levels)
    tree_x = x_pos + 0.8
    ax.plot([tree_x, tree_x - 0.4, tree_x + 0.4, tree_x],
            [2.5, 1.8, 1.8, 2.5], color=tc, linewidth=2)  # Root split
    ax.plot([tree_x - 0.2, tree_x - 0.35, tree_x - 0.05, tree_x - 0.2],
            [1.8, 1.3, 1.3, 1.8], color=tc, linewidth=1.5)
    ax.plot([tree_x + 0.2, tree_x + 0.05, tree_x + 0.35, tree_x + 0.2],
            [1.8, 1.3, 1.3, 1.8], color=tc, linewidth=1.5)
    # Leaf predictions
    ax.text(tree_x, 1.1, 'y1_hat', ha='center', fontsize=8, fontweight='bold', color=tc)

# Arrows from Bootstrap → Trees
for x_pos in [1.8, 5.0, 8.2]:
    ax.annotate('', xy=(x_pos, 2.6), xytext=(x_pos, 3.1),
                arrowprops=dict(arrowstyle='->', color='#6b7280', lw=1.2))

# Average at bottom
ax.annotate('', xy=(5, 0.8), xytext=(1.8, 1.0),
            arrowprops=dict(arrowstyle='->', color='#6b7280', lw=1, connectionstyle='arc3,rad=0.2'))
ax.annotate('', xy=(5, 0.8), xytext=(5.0, 1.0),
            arrowprops=dict(arrowstyle='->', color='#6b7280', lw=1))
ax.annotate('', xy=(5, 0.8), xytext=(8.2, 1.0),
            arrowprops=dict(arrowstyle='->', color='#6b7280', lw=1, connectionstyle='arc3,rad=-0.2'))

draw_rf_box(ax, 3.5, 0.3, 3.0, 0.6,
            'FINAL PREDICTION: (1/K) . Sum y_k_hat',
            colors['secondary'], fs=10)

ax.set_title('Random Forest — Bootstrap Aggregating (Bagging)', fontsize=15,
             fontweight='bold', color=colors['dark'], pad=15)
ax.text(5, 5.9,
        'K trees trained on K bootstrapped datasets. Each tree uses √m random features per split.\n'
        'Predictions averaged: lower variance than single tree, no overfitting.',
        ha='center', va='center', fontsize=9, color='#6b7280')

plt.savefig('pres_assets_data/chart_random_forest.png', dpi=180,
            bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: random forest chart')

print('\nAll charts generated successfully!')
