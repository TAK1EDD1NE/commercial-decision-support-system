import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import numpy as np
import os

os.makedirs('pres_assets_data', exist_ok=True)
plt.style.use('seaborn-v0_8-whitegrid')

colors = {
    'primary': '#1a56db', 'secondary': '#0e9f6e', 'accent1': '#f59e0b',
    'accent2': '#e0245c', 'accent3': '#8b5cf6', 'accent4': '#06b6d4',
    'dark': '#1f2937', 'light': '#fafafa',
}


# ==================== CHART 1: Data Volume by Table ====================
tables = ['clients', 'factures\n(invoices)', 'commandes\n(orders)', 'projets\n(projects)',
          'remises\n(discounts)', 'programmes\n(plans)', 'produits\n(products)',
          'nature_client', 'secterus', 'segments']
row_counts = [12842, 546409, 211940, 10199, 135, 255, 20, 25, 30, 15]
bar_colors_data = ['#3b82f6', '#8b5cf6', '#f59e0b', '#10b981', '#06b6d4', '#e0245c',
                   '#f97316', '#6366f1', '#14b8a6', '#a855f7']

fig, ax = plt.subplots(figsize=(14, 6))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

bars = ax.bar(range(len(tables)), row_counts, color=bar_colors_data, width=0.6, edgecolor='white', linewidth=1.5)

for bar, val in zip(bars, row_counts):
    y_pos = bar.get_height() + max(row_counts) * 0.01
    label = f'{val:,}' if val >= 1000 else str(val)
    ax.text(bar.get_x() + bar.get_width()/2, y_pos, label, ha='center', fontsize=9, fontweight='bold', color='#1f2937')

ax.set_xticks(range(len(tables)))
ax.set_xticklabels(tables, fontsize=10, rotation=25, ha='right')
ax.set_ylabel('Row Count', fontsize=13, color='#1f2937')
ax.set_title('Data Volume by Source Table', fontsize=20, fontweight='bold', color='#1f2937', pad=20)
ax.grid(axis='y', alpha=0.2)

# Log scale for readability
max_val = max(row_counts)
for tick in ax.get_yticks():
    if tick > 0:
        pass

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_data_volume.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: data volume chart')


# ==================== CHART 2: Column Schema Overview per Table ====================
# Show how many columns of each type per table
fig, ax = plt.subplots(figsize=(14, 8))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

table_data = {
    'clients': {'identifiers': 2, 'demographics': 2, 'dates': 1, 'financial': 4},
    'factures': {'identifiers': 3, 'dates': 1, 'quantities': 3, 'financial': 7, 'flags': 5},
    'commandes': {'identifiers': 4, 'dates': 1, 'quantities': 6, 'payment': 1},
    'projets': {'identifiers': 2, 'dates': 3, 'financial': 5, 'quantities': 6, 'flags': 4},
    'remises': {'identifiers': 1, 'dates': 2, 'rates': 1, 'flags': 2, 'reference': 1},
    'programmes': {'identifiers': 1, 'dates': 2, 'planning': 4, 'quantities': 8},
}

categories = ['identifiers', 'dates', 'financial', 'quantities', 'demographics', 'flags', 'payment', 'rates', 'planning', 'reference']
cat_colors = {'identifiers': '#3b82f6', 'dates': '#f59e0b', 'financial': '#10b981',
              'quantities': '#8b5cf6', 'demographics': '#06b6d4', 'flags': '#e0245c',
              'payment': '#f97316', 'rates': '#a855f7', 'planning': '#14b8a6', 'reference': '#6366f1'}

tables_list = list(table_data.keys())
for i, (table, cols) in enumerate(table_data.items()):
    y_base = i * 1.0
    x_start = 0
    for cat, count in cols.items():
        if count > 0:
            ax.barh(y_base, count, left=x_start, height=0.6, color=cat_colors[cat], edgecolor='white', linewidth=1)
            if count >= 2:
                ax.text(x_start + count/2, y_base, str(count), ha='center', va='center', fontsize=10, fontweight='bold', color='white')
            x_start += count

ax.set_yticks(range(len(tables_list)))
ax.set_yticklabels([t.title() for t in tables_list], fontsize=12, fontweight='bold')
ax.set_xlabel('Number of Columns', fontsize=13, color='#1f2937')
ax.set_title('Column Schema by Table and Category', fontsize=20, fontweight='bold', color='#1f2937', pad=20)
ax.set_xlim(0, 22)
ax.grid(axis='x', alpha=0.2)

legend_patches = [mpatches.Patch(color=c, label=k.title()) for k, c in cat_colors.items() if any(k in cols for cols in table_data.values())]
ax.legend(handles=legend_patches, fontsize=9, loc='upper right')

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_schema_overview.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: schema overview chart')


# ==================== CHART 3: Cleaning Flow Diagram ====================
fig, ax = plt.subplots(figsize=(14, 2.5))
fig.patch.set_facecolor('#fafafa')
ax.axis('off')

cols = {'Raw CSV': '#e0245c', 'Column Mapping': '#f59e0b', 'Date Parse': '#06b6d4',
        'Null Fill': '#10b981', 'Outlier Cap': '#8b5cf6', 'Cleaned': '#3b82f6'}
stages = list(cols.keys())

for i, (stage, color) in enumerate(cols.items()):
    x = i * 2.2 + 0.5
    rect = plt.Rectangle((x, 0.7), 1.6, 1.0, facecolor=color, edgecolor='white', linewidth=2, alpha=0.9)
    ax.add_patch(rect)
    ax.text(x + 0.8, 1.2, stage, ha='center', va='center', fontsize=10, fontweight='bold', color='white')

    if i < len(stages) - 1:
        ax.annotate('', xy=(x + 2.0, 1.2), xytext=(x + 1.7, 1.2),
                    arrowprops=dict(arrowstyle='->', color='#6b7280', lw=2.5))

plt.savefig('pres_assets_data/diagram_cleaning_flow.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: cleaning flow diagram')


# ==================== CHART 4: Null Handling Strategies ====================
strategies = ['Fill with 0\n(Quantities,\nMonetary)', 'Fill with Median\n(PU, DELAIS)', 'Drop Column\n(TIMBRE, NAT_PAIEMENT)',
              'Drop Row\n(Missing NATURE)', 'Keep NA &\nCap at P99']
counts = [42, 5, 7, 1, 4]
strat_colors = ['#10b981', '#f59e0b', '#e0245c', '#8b5cf6', '#3b82f6']

fig, ax = plt.subplots(figsize=(10, 5))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

bars = ax.barh(range(len(strategies)), counts, color=strat_colors, edgecolor='white', height=0.5)
for bar, val in zip(bars, counts):
    ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2, str(val), va='center', fontsize=12, fontweight='bold', color='#1f2937')

ax.set_yticks(range(len(strategies)))
ax.set_yticklabels(strategies, fontsize=11)
ax.set_xlabel('Number of Columns', fontsize=13, color='#1f2937')
ax.set_title('Cleaning Strategies Applied', fontsize=18, fontweight='bold', color='#1f2937', pad=20)
ax.invert_yaxis()
ax.grid(axis='x', alpha=0.2)

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_cleaning_strategies.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: cleaning strategies chart')


# ==================== CHART 5: Feature Engineering Categories ====================
categories_data = {
    'Recency': 8, 'Frequency': 7, 'Monetary': 12, 'Volume': 9,
    'Payment Behavior': 6, 'Demographics': 5, 'Lags': 16, 'Rolling Stats': 8,
    'Calendar': 3, 'Project Metrics': 7
}
cat_names = list(categories_data.keys())
cat_vals = list(categories_data.values())
cat_clrs = ['#3b82f6', '#8b5cf6', '#10b981', '#f59e0b', '#e0245c',
            '#06b6d4', '#f97316', '#a855f7', '#14b8a6', '#6366f1']

fig, ax = plt.subplots(figsize=(12, 5))
fig.patch.set_facecolor('#fafafa')
ax.set_facecolor('#fafafa')

bars = ax.bar(range(len(cat_names)), cat_vals, color=cat_clrs, width=0.55, edgecolor='white', linewidth=1.5)
for bar, val in zip(bars, cat_vals):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3, str(val), ha='center', fontsize=11, fontweight='bold', color='#1f2937')

ax.set_xticks(range(len(cat_names)))
ax.set_xticklabels(cat_names, fontsize=10, rotation=25, ha='right')
ax.set_ylabel('Number of Features', fontsize=13, color='#1f2937')
ax.set_title('Feature Engineering Categories', fontsize=18, fontweight='bold', color='#1f2937', pad=20)
ax.grid(axis='y', alpha=0.2)

plt.tight_layout(pad=2)
plt.savefig('pres_assets_data/chart_features_categories.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: feature categories chart')


# ==================== CHART 6: Feature Store ====================
fig, ax = plt.subplots(figsize=(10, 2.5))
fig.patch.set_facecolor('#fafafa')
ax.axis('off')

store_items = [
    ('client_features\n.parquet', '1 row per client\nRFM + demographics\n~81 features', '#3b82f6'),
    ('monthly_totals\n.parquet', '1 row per month\nTime-series + lags\n~45 features', '#10b981'),
    ('discount_history\n.parquet', 'Historical discounts\nPer invoice\nRates + forms', '#f59e0b'),
    ('project_features\n.parquet', 'Project-level\nBudget + delivery\nCompletion ratios', '#8b5cf6'),
]

for i, (name, desc, color) in enumerate(store_items):
    x = i * 2.4 + 0.3
    rect = plt.Rectangle((x, 0.1), 2.0, 2.0, facecolor=color, edgecolor='white', linewidth=2, alpha=0.85)
    ax.add_patch(rect)
    ax.text(x + 1.0, 0.7, name, ha='center', va='center', fontsize=9, fontweight='bold', color='white')
    ax.text(x + 1.0, 1.4, desc, ha='center', va='center', fontsize=7.5, color='white', alpha=0.9)

plt.savefig('pres_assets_data/diagram_feature_store.png', dpi=200, bbox_inches='tight', facecolor='#fafafa')
plt.close()
print('OK: feature store diagram')

print('\nAll charts generated!')
