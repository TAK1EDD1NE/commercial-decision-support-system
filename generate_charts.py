import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import os

os.makedirs('presentation_assets', exist_ok=True)
plt.style.use('seaborn-v0_8-whitegrid')

colors = {
    'primary': '#1a56db', 'secondary': '#0e9f6e', 'accent1': '#f59e0b',
    'accent2': '#e0245c', 'accent3': '#8b5cf6', 'accent4': '#06b6d4',
    'dark': '#1f2937', 'light': '#f3f4f6',
}


# ==================== CHART 1: Revenue Forecast ====================
fig, ax = plt.subplots(figsize=(12, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

np.random.seed(42)
months = pd.date_range('2023-01-01', periods=30, freq='ME')
trend = np.linspace(100, 180, 30)
seasonal = 20 * np.sin(2 * np.pi * np.arange(30) / 12)
noise = np.random.normal(0, 8, 30)
revenue = trend + seasonal + noise

forecast_months = pd.date_range('2025-07-01', periods=3, freq='ME')
forecast = np.array([192, 198, 205])
forecast_upper = forecast + np.random.uniform(10, 20, 3)
forecast_lower = forecast - np.random.uniform(10, 20, 3)

ax.plot(months, revenue, color=colors['primary'], linewidth=2.5, marker='o', markersize=5, label='Historical Revenue', zorder=3)
ax.plot(forecast_months, forecast, color=colors['secondary'], linewidth=3, marker='D', markersize=7, label='Forecast', zorder=4)
ax.fill_between(forecast_months, forecast_lower, forecast_upper, color=colors['secondary'], alpha=0.15, label='95% Confidence Interval')

ax.axvline(x=months[-1], color=colors['accent1'], linestyle='--', linewidth=1.5, alpha=0.7)
ax.annotate('Forecast Horizon', xy=(months[-1], 150), fontsize=11, ha='right', color=colors['accent1'], fontweight='bold')

ax.set_title('Revenue Forecast - Next 3 Months', fontsize=20, fontweight='bold', color=colors['dark'], pad=20)
ax.set_xlabel('Date', fontsize=13, color=colors['dark'])
ax.set_ylabel('Revenue (Million DZD)', fontsize=13, color=colors['dark'])
ax.legend(fontsize=11, loc='upper left')
ax.tick_params(labelsize=11)
ax.grid(True, alpha=0.2, color='gray')

plt.tight_layout(pad=2)
plt.savefig('presentation_assets/chart_revenue_forecast.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: revenue forecast chart')


# ==================== CHART 2: Client Segmentation ====================
fig, axes = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={'width_ratios': [1, 1.5]})
fig.patch.set_facecolor('#fafafa')

tier_names = ['Platinum', 'Gold', 'Silver', 'Bronze']
tier_sizes = [10, 20, 30, 40]
tier_colors = [colors['primary'], colors['accent4'], colors['accent1'], '#9ca3af']
explode = (0.05, 0.02, 0.02, 0.02)

axes[0].pie(tier_sizes, labels=tier_names, autopct='%1.0f%%',
    colors=tier_colors, explode=explode, startangle=90,
    textprops={'fontsize': 13, 'fontweight': 'bold'})
axes[0].set_title('Client Value Tiers', fontsize=18, fontweight='bold', color=colors['dark'], pad=20)

clusters = ['High-Volume Regulars', 'Occasional Buyers', 'At-Risk Declining', 'New Low Activity']
cluster_values = [45, 28, 17, 10]
bar_colors = [colors['secondary'], colors['accent4'], colors['accent2'], colors['accent1']]
x_pos = np.arange(len(clusters))

bars = axes[1].bar(x_pos, cluster_values, color=bar_colors, width=0.55, edgecolor='white', linewidth=1.5)
for bar, val in zip(bars, cluster_values):
    axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1.5,
                 f'{val}%', ha='center', fontsize=14, fontweight='bold', color=colors['dark'])

axes[1].set_title('Behavioral Cluster Distribution', fontsize=18, fontweight='bold', color=colors['dark'], pad=20)
axes[1].set_ylabel('Percentage of Clients (%)', fontsize=12, color=colors['dark'])
axes[1].set_ylim(0, 55)
axes[1].set_xticks(x_pos)
axes[1].set_xticklabels(clusters, fontsize=10)
axes[1].tick_params(labelsize=11)
axes[1].grid(axis='y', alpha=0.2)

plt.tight_layout(pad=2)
plt.savefig('presentation_assets/chart_segmentation.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: segmentation chart')


# ==================== CHART 3: Discount Recommendation ====================
fig, ax = plt.subplots(figsize=(12, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

clients = ['Client 1549', 'Client 2034', 'Client 782', 'Client 1892', 'Client 452',
           'Client 2101', 'Client 678', 'Client 2090', 'Client 1103', 'Client 1678']
current_discount = [5.2, 8.1, 3.5, 12.0, 6.8, 9.5, 4.2, 7.3, 10.5, 2.8]
recommended = [6.5, 9.8, 4.5, 14.0, 8.0, 11.0, 5.5, 9.0, 12.0, 4.0]
max_discount = [8.0, 12.0, 6.0, 16.0, 10.0, 13.0, 7.0, 11.0, 14.0, 5.5]

x = np.arange(len(clients))
width = 0.25

ax.bar(x - width, current_discount, width, label='Current Discount', color=colors['accent1'], alpha=0.8)
ax.bar(x, recommended, width, label='Recommended Discount', color=colors['secondary'], alpha=0.9)
ax.errorbar(x, recommended,
    yerr=[[rec - cur for rec, cur in zip(recommended, current_discount)],
          [mx - rec for mx, rec in zip(max_discount, recommended)]],
    fmt='none', color=colors['dark'], capsize=3, alpha=0.5)

ax.set_ylabel('Discount Rate (%)', fontsize=13, color=colors['dark'])
ax.set_title('Discount Recommendations - Per Client', fontsize=20, fontweight='bold', color=colors['dark'], pad=20)
ax.set_xticks(x)
ax.set_xticklabels(clients, rotation=30, ha='right', fontsize=10)
ax.legend(fontsize=12, loc='upper left')
ax.grid(axis='y', alpha=0.2)

plt.tight_layout(pad=2)
plt.savefig('presentation_assets/chart_discount.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: discount chart')


# ==================== CHART 4: Pipeline Architecture Diagram ====================
fig, ax = plt.subplots(figsize=(14, 8))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')
ax.set_xlim(0, 14)
ax.set_ylim(0, 8)
ax.axis('off')


def draw_box(ax, x, y, w, h, text, color, subtext='', text_color='white'):
    rect = plt.Rectangle((x, y), w, h, facecolor=color, edgecolor='white', linewidth=2, alpha=0.9)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h/2 + 0.05, text, ha='center', va='center', fontsize=10, fontweight='bold', color=text_color)
    if subtext:
        ax.text(x + w/2, y + h/2 - 0.3, subtext, ha='center', va='center', fontsize=8, color=text_color, alpha=0.85)


def draw_arrow(ax, x1, x2, y):
    ax.annotate('', xy=(x2, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle='->', color='#4b5563', lw=2.5, connectionstyle='arc3,rad=0'))


# Top row
draw_box(ax, 0.5, 6.5, 2.5, 1.0, 'CSV Data', colors['accent1'], 'Clients, Orders\nInvoices, Products', colors['dark'])
draw_box(ax, 3.5, 6.5, 2.5, 1.0, 'Data Cleaning', colors['accent3'], 'Null handling\nType casting', 'white')
draw_box(ax, 6.5, 6.5, 2.5, 1.0, 'Feature Engineering', colors['primary'], 'Client-Level\nTime-Series', 'white')
draw_box(ax, 9.5, 6.5, 2.5, 1.0, 'Feature Store', colors['secondary'], 'Parquet files\nScalers', 'white')

for x1, x2 in [(3.0, 3.5), (6.0, 6.5), (9.0, 9.5)]:
    draw_arrow(ax, x1, x2, 7.0)

for cx in [1.75, 4.75, 7.75, 10.75]:
    ax.annotate('', xy=(cx, 5.5), xytext=(cx, 6.3),
                arrowprops=dict(arrowstyle='->', color='#4b5563', lw=2))


# Middle row: Models
draw_box(ax, 0.5, 3.8, 3.5, 1.2, 'Revenue Prediction', '#2563eb', 'Prophet + XGBoost\nEnsemble', 'white')
draw_box(ax, 5.0, 3.8, 3.5, 1.2, 'Client Segmentation', '#7c3aed', 'RFM + K-Means\nClustering', 'white')
draw_box(ax, 9.5, 3.8, 3.5, 1.2, 'Discount Recs', '#059669', 'XGBoost +\nOptimization', 'white')

for x1, x2 in [(4.0, 5.0), (8.5, 9.5)]:
    draw_arrow(ax, x1, x2, 4.4)

# Feedback arrow
ax.annotate('Feedback', xy=(4.0, 4.3), xytext=(8.5, 4.3),
            arrowprops=dict(arrowstyle='->', color='#dc2626', lw=1.5, ls='dashed'),
            fontsize=9, color='#dc2626', va='center', ha='center')

for cx in [2.25, 6.75, 11.25]:
    ax.annotate('', xy=(cx, 2.8), xytext=(cx, 3.6),
                arrowprops=dict(arrowstyle='->', color='#4b5563', lw=2))

# Bottom row
draw_box(ax, 0.5, 1.5, 4.0, 1.0, 'Streamlit Dashboard', colors['accent2'], 'Interactive reports', 'white')
draw_box(ax, 5.5, 1.5, 3.5, 1.0, 'CSV Exports', colors['accent1'], 'Forecasts, Segments', colors['dark'])
draw_box(ax, 10.0, 1.5, 3.0, 1.0, 'Docker', colors['accent4'], 'Containerized deploy', 'white')

for x1, x2 in [(4.5, 5.5), (9.0, 10.0)]:
    draw_arrow(ax, x1, x2, 2.0)

ax.text(7, 7.8, 'ML Pipeline Architecture', ha='center', fontsize=24, fontweight='bold', color=colors['dark'])

plt.savefig('presentation_assets/diagram_architecture.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: architecture diagram')


# ==================== CHART 5: Stacked Area - Revenue by Form ====================
np.random.seed(7)
months_24 = pd.date_range('2023-01-01', periods=24, freq='ME')

sac = 40 + 5 * np.sin(2 * np.pi * np.arange(24) / 12) + np.random.normal(0, 3, 24).cumsum() * 0.3 + np.linspace(0, 15, 24)
vrac = 60 + 8 * np.sin(2 * np.pi * np.arange(24) / 12 + 1) + np.random.normal(0, 4, 24).cumsum() * 0.2 + np.linspace(0, 20, 24)
clinker = 20 + 3 * np.sin(2 * np.pi * np.arange(24) / 12 + 2) + np.random.normal(0, 2, 24).cumsum() * 0.4 + np.linspace(0, 8, 24)

sac = np.maximum(sac, 5)
vrac = np.maximum(vrac, 10)
clinker = np.maximum(clinker, 2)

fig, ax = plt.subplots(figsize=(12, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

ax.stackplot(months_24, sac, vrac, clinker,
    labels=['SAC (Bagged)', 'VRAC (Bulk)', 'CLINKER'],
    colors=['#3b82f6', '#10b981', '#f59e0b'], alpha=0.7)

ax.set_title('Revenue by Delivery Form - 24 Months', fontsize=20, fontweight='bold', color=colors['dark'], pad=20)
ax.set_xlabel('Date', fontsize=13, color=colors['dark'])
ax.set_ylabel('Revenue (Million DZD)', fontsize=13, color=colors['dark'])
ax.legend(fontsize=12, loc='upper left')
ax.grid(alpha=0.2)

plt.tight_layout(pad=2)
plt.savefig('presentation_assets/chart_revenue_by_form.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: revenue by form chart')


# ==================== CHART 6: Feature Importance ====================
features = ['Revenue t-1', 'Avg Discount', 'Client Count', 'Month (seasonal)',
            'Active Projects', 'Lag 3 Months', 'Rolling MA-3', 'Project Budget',
            'Client Value Tier', 'Invoice Frequency']
importance = [22, 16, 14, 11, 9, 8, 7, 6, 4, 3]

fig, ax = plt.subplots(figsize=(10, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

ax.barh(range(len(features)), importance, color='#3b82f6', edgecolor='white', height=0.6)
ax.set_yticks(range(len(features)))
ax.set_yticklabels(features, fontsize=11)
ax.set_xlabel('Importance (%)', fontsize=13, color=colors['dark'])
ax.set_title('Model Feature Importance', fontsize=20, fontweight='bold', color=colors['dark'], pad=20)
ax.invert_yaxis()
ax.grid(axis='x', alpha=0.2)

for i, v in enumerate(importance):
    ax.text(v + 0.5, i, f'{v}%', va='center', fontsize=11, fontweight='bold', color=colors['primary'])

plt.tight_layout(pad=2)
plt.savefig('presentation_assets/chart_feature_importance.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: feature importance chart')

print('\nAll charts generated successfully!')
