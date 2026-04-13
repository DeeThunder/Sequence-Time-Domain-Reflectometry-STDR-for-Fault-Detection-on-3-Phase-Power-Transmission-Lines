"""
STDR Performance Analysis Script
==================================
Analyzes Sequence Time Domain Reflectometer (STDR) simulation results
for fault detection on transmission lines.

Generates thesis-quality tables and plots for Chapter Four (Results and Discussion).
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings
import sys

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

warnings.filterwarnings('ignore')

# Set style for publication-quality plots
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

# Configuration
DATA_FILE = 'STDR_Noise_Sweep_Results.csv'
RESULTS_DIR = Path('results')
FIGURES_DIR = Path('figures')
EFFECTIVENESS_THRESHOLD = 5.0  # ±5% error margin
MISSED_DETECTION_THRESHOLD = 50.0  # >50% error indicates missed detection

# Create output directories
RESULTS_DIR.mkdir(exist_ok=True)
FIGURES_DIR.mkdir(exist_ok=True)

print("="*80)
print("STDR PERFORMANCE ANALYSIS")
print("="*80)
print()

# ============================================================================
# PHASE 1: DATA LOADING AND PREPROCESSING
# ============================================================================
print("Phase 1: Loading and preprocessing data...")
print("-"*80)

# Load the dataset
df_raw = pd.read_csv(DATA_FILE)
print(f"✓ Loaded {len(df_raw)} rows from {DATA_FILE}")
print(f"  Columns: {list(df_raw.columns)}")
print()

# Transform from 3-phase format to per-phase format
# Each row becomes 3 rows (one per phase A, B, C)
data_expanded = []

for _, row in df_raw.iterrows():
    for phase in ['A', 'B', 'C']:
        data_expanded.append({
            'NoiseLevel': row['NoiseLevel'],
            'FaultType': row['FaultType'],
            'TrueDistance': row['TrueDistance_m'],
            'EstimatedDistance': row[f'Est{phase}'],
            'Tau': row[f'Tau{phase}'],
            'AbsoluteError': row[f'Err{phase}'],
            'Phase': phase
        })

df = pd.DataFrame(data_expanded)

# Calculate percentage error: |(Estimated - True) / True| × 100
df['ErrorPercent'] = np.abs(
    (df['EstimatedDistance'] - df['TrueDistance']) / df['TrueDistance']
) * 100

# Handle division by zero (if any)
df['ErrorPercent'] = df['ErrorPercent'].replace([np.inf, -np.inf], np.nan)

print(f"✓ Expanded to {len(df)} per-phase records")
print(f"  Noise levels: {sorted(df['NoiseLevel'].unique())}")
print(f"  Fault types: {sorted(df['FaultType'].unique())}")
print(f"  Fault distances: {sorted(df['TrueDistance'].unique())}")
print(f"  Phases: {sorted(df['Phase'].unique())}")
print()

# ============================================================================
# PHASE 2: FAULT LOCATION ACCURACY ANALYSIS
# ============================================================================
print("Phase 2: Fault location accuracy analysis...")
print("-"*80)

# Summary table
summary_table = df[['NoiseLevel', 'FaultType', 'TrueDistance', 
                     'EstimatedDistance', 'ErrorPercent', 'Phase']].copy()
summary_table = summary_table.sort_values(['NoiseLevel', 'FaultType', 'TrueDistance', 'Phase'])
summary_table.to_csv(RESULTS_DIR / 'summary_table.csv', index=False)
print(f"✓ Saved summary table: {RESULTS_DIR / 'summary_table.csv'}")
print(f"  Total records: {len(summary_table)}")
print()

# Accuracy statistics grouped by noise level
accuracy_vs_noise = df.groupby('NoiseLevel')['ErrorPercent'].agg([
    ('MeanError_%', 'mean'),
    ('MaxError_%', 'max'),
    ('StdError_%', 'std'),
    ('MinError_%', 'min')
]).reset_index()
accuracy_vs_noise.to_csv(RESULTS_DIR / 'accuracy_vs_noise.csv', index=False)
print(f"✓ Saved accuracy vs noise: {RESULTS_DIR / 'accuracy_vs_noise.csv'}")
print(accuracy_vs_noise.to_string(index=False))
print()

# Accuracy statistics grouped by fault distance
accuracy_vs_distance = df.groupby('TrueDistance')['ErrorPercent'].agg([
    ('MeanError_%', 'mean'),
    ('MaxError_%', 'max'),
    ('StdError_%', 'std'),
    ('MinError_%', 'min')
]).reset_index()
accuracy_vs_distance.to_csv(RESULTS_DIR / 'accuracy_vs_distance.csv', index=False)
print(f"✓ Saved accuracy vs distance: {RESULTS_DIR / 'accuracy_vs_distance.csv'}")
print(accuracy_vs_distance.to_string(index=False))
print()

# Additional: Accuracy by noise level and fault type
accuracy_by_type = df.groupby(['NoiseLevel', 'FaultType'])['ErrorPercent'].agg([
    ('MeanError_%', 'mean'),
    ('MaxError_%', 'max')
]).reset_index()
accuracy_by_type.to_csv(RESULTS_DIR / 'accuracy_by_fault_type.csv', index=False)
print(f"✓ Saved accuracy by fault type: {RESULTS_DIR / 'accuracy_by_fault_type.csv'}")
print()

# ============================================================================
# PHASE 3: VISUALIZATION GENERATION
# ============================================================================
print("Phase 3: Generating visualizations...")
print("-"*80)

# Plot 1: Mean error vs noise level (line plot with error bars)
fig, ax = plt.subplots(figsize=(10, 6))
noise_stats = df.groupby('NoiseLevel')['ErrorPercent'].agg(['mean', 'std']).reset_index()
ax.errorbar(noise_stats['NoiseLevel'], noise_stats['mean'], 
            yerr=noise_stats['std'], marker='o', linewidth=2, 
            markersize=8, capsize=5, capthick=2)
ax.set_xlabel('Noise Level', fontsize=12, fontweight='bold')
ax.set_ylabel('Mean Fault Location Error (%)', fontsize=12, fontweight='bold')
ax.set_title('STDR Fault Location Error vs Noise Level', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.set_xscale('symlog')  # Use symlog to handle zero noise level
plt.tight_layout()
plt.savefig(FIGURES_DIR / 'error_vs_noise_line.png', dpi=300, bbox_inches='tight')
plt.close()
print(f"✓ Saved plot: {FIGURES_DIR / 'error_vs_noise_line.png'}")

# Plot 2: Box plot of error distribution by noise level
fig, ax = plt.subplots(figsize=(10, 6))
df_plot = df.copy()
df_plot['NoiseLevel_str'] = df_plot['NoiseLevel'].astype(str)
sns.boxplot(data=df_plot, x='NoiseLevel_str', y='ErrorPercent', ax=ax)
ax.set_xlabel('Noise Level', fontsize=12, fontweight='bold')
ax.set_ylabel('Fault Location Error (%)', fontsize=12, fontweight='bold')
ax.set_title('STDR Error Distribution by Noise Level', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig(FIGURES_DIR / 'error_vs_noise_boxplot.png', dpi=300, bbox_inches='tight')
plt.close()
print(f"✓ Saved plot: {FIGURES_DIR / 'error_vs_noise_boxplot.png'}")

# Plot 3: Mean error vs fault distance (grouped by noise level)
fig, ax = plt.subplots(figsize=(12, 6))
for noise in sorted(df['NoiseLevel'].unique()):
    subset = df[df['NoiseLevel'] == noise]
    distance_stats = subset.groupby('TrueDistance')['ErrorPercent'].mean()
    ax.plot(distance_stats.index, distance_stats.values, 
            marker='o', linewidth=2, markersize=6, label=f'Noise={noise}')
ax.set_xlabel('Fault Distance (m)', fontsize=12, fontweight='bold')
ax.set_ylabel('Mean Fault Location Error (%)', fontsize=12, fontweight='bold')
ax.set_title('STDR Error vs Fault Distance (by Noise Level)', fontsize=14, fontweight='bold')
ax.legend(title='Noise Level', fontsize=10)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(FIGURES_DIR / 'error_vs_distance.png', dpi=300, bbox_inches='tight')
plt.close()
print(f"✓ Saved plot: {FIGURES_DIR / 'error_vs_distance.png'}")
print()

# ============================================================================
# PHASE 4: RESPONSE CHARACTERISTICS ANALYSIS
# ============================================================================
print("Phase 4: Response characteristics analysis...")
print("-"*80)

# Analyze correlation peak characteristics using Tau values
response_chars = df.groupby('NoiseLevel').agg({
    'Tau': ['mean', 'var', 'std'],
    'ErrorPercent': lambda x: (x > MISSED_DETECTION_THRESHOLD).sum()
}).reset_index()

response_chars.columns = ['NoiseLevel', 'MeanTau', 'VarianceTau', 'StdTau', 'MissedDetections']

# Identify unstable responses (high variance in Tau)
response_chars['UnstableResponses'] = response_chars['VarianceTau'] > response_chars['VarianceTau'].median()
response_chars['UnstableResponses'] = response_chars['UnstableResponses'].astype(int)

# Determine if peak magnitude degrades with noise
response_chars['PeakDegradation'] = 'No'
if len(response_chars) > 1:
    tau_trend = response_chars['MeanTau'].diff()
    if tau_trend.iloc[-1] > 0:
        response_chars.loc[response_chars.index[-1], 'PeakDegradation'] = 'Yes'

response_chars.to_csv(RESULTS_DIR / 'response_characteristics.csv', index=False)
print(f"✓ Saved response characteristics: {RESULTS_DIR / 'response_characteristics.csv'}")
print(response_chars.to_string(index=False))
print()

# Plot 4: Correlation peak (Tau) vs noise level
fig, ax = plt.subplots(figsize=(10, 6))
ax.errorbar(response_chars['NoiseLevel'], response_chars['MeanTau'], 
            yerr=response_chars['StdTau'], marker='s', linewidth=2,
            markersize=8, capsize=5, capthick=2, color='darkblue')
ax.set_xlabel('Noise Level', fontsize=12, fontweight='bold')
ax.set_ylabel('Mean Correlation Peak (Tau)', fontsize=12, fontweight='bold')
ax.set_title('STDR Correlation Peak vs Noise Level', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.set_xscale('symlog')
plt.tight_layout()
plt.savefig(FIGURES_DIR / 'correlation_peak_vs_noise.png', dpi=300, bbox_inches='tight')
plt.close()
print(f"✓ Saved plot: {FIGURES_DIR / 'correlation_peak_vs_noise.png'}")
print()

# ============================================================================
# PHASE 5: FAULT LOCATION EFFECTIVENESS
# ============================================================================
print("Phase 5: Fault location effectiveness evaluation...")
print("-"*80)

# Calculate effectiveness: percentage of cases within ±5% error
effectiveness = df.groupby('NoiseLevel').apply(
    lambda x: pd.Series({
        'TotalCases': len(x),
        'SuccessfulCases': (x['ErrorPercent'] <= EFFECTIVENESS_THRESHOLD).sum(),
        'Effectiveness_%': (x['ErrorPercent'] <= EFFECTIVENESS_THRESHOLD).sum() / len(x) * 100
    })
).reset_index()

effectiveness.to_csv(RESULTS_DIR / 'effectiveness_summary.csv', index=False)
print(f"✓ Saved effectiveness summary: {RESULTS_DIR / 'effectiveness_summary.csv'}")
print(effectiveness.to_string(index=False))
print()

# Identify noise threshold where effectiveness drops below 90%
threshold_90 = effectiveness[effectiveness['Effectiveness_%'] < 90]
if not threshold_90.empty:
    critical_noise = threshold_90.iloc[0]['NoiseLevel']
    print(f"⚠ Performance degrades below 90% at noise level: {critical_noise}")
else:
    print(f"✓ Performance remains above 90% for all tested noise levels")
print()

# Plot 5: Effectiveness vs noise level (bar chart)
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(effectiveness['NoiseLevel'].astype(str), effectiveness['Effectiveness_%'], 
               color='steelblue', edgecolor='black', linewidth=1.5)
ax.axhline(y=90, color='red', linestyle='--', linewidth=2, label='90% Threshold')
ax.set_xlabel('Noise Level', fontsize=12, fontweight='bold')
ax.set_ylabel('Effectiveness (%)', fontsize=12, fontweight='bold')
ax.set_title('STDR Fault Location Effectiveness (±5% Error Criterion)', 
             fontsize=14, fontweight='bold')
ax.set_ylim([0, 105])
ax.legend(fontsize=10)
ax.grid(True, alpha=0.3, axis='y')

# Add value labels on bars
for bar in bars:
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height,
            f'{height:.1f}%', ha='center', va='bottom', fontweight='bold')

plt.tight_layout()
plt.savefig(FIGURES_DIR / 'effectiveness_vs_noise.png', dpi=300, bbox_inches='tight')
plt.close()
print(f"✓ Saved plot: {FIGURES_DIR / 'effectiveness_vs_noise.png'}")
print()

# ============================================================================
# PHASE 6: PERFORMANCE SUMMARY AND INTERPRETATION
# ============================================================================
print("Phase 6: Generating performance summary...")
print("-"*80)

# Comprehensive performance summary
performance_summary = df.groupby('NoiseLevel').agg({
    'ErrorPercent': ['mean', 'max'],
    'Tau': 'mean'
}).reset_index()

performance_summary.columns = ['NoiseLevel', 'MeanError_%', 'MaxError_%', 'MeanCorrelationPeak']

# Add detection success rate from effectiveness
performance_summary = performance_summary.merge(
    effectiveness[['NoiseLevel', 'Effectiveness_%']], 
    on='NoiseLevel'
)
performance_summary.rename(columns={'Effectiveness_%': 'DetectionSuccessRate_%'}, inplace=True)

# Add interpretation
def interpret_performance(row):
    mean_err = row['MeanError_%']
    success_rate = row['DetectionSuccessRate_%']
    
    if mean_err < 1 and success_rate > 95:
        return 'Excellent - High precision, minimal noise impact'
    elif mean_err < 5 and success_rate > 90:
        return 'Good - Acceptable accuracy, reliable detection'
    elif mean_err < 10 and success_rate > 80:
        return 'Acceptable - Moderate accuracy, some degradation'
    else:
        return 'Poor - Significant errors, unreliable detection'

performance_summary['Interpretation'] = performance_summary.apply(interpret_performance, axis=1)

performance_summary.to_csv(RESULTS_DIR / 'performance_summary.csv', index=False)
print(f"✓ Saved performance summary: {RESULTS_DIR / 'performance_summary.csv'}")
print()
print("PERFORMANCE SUMMARY BY NOISE LEVEL:")
print("="*80)
print(performance_summary.to_string(index=False))
print()

# Additional metrics: Stability, Detectability, Sensitivity
print("ADDITIONAL PERFORMANCE METRICS:")
print("-"*80)

# Stability: coefficient of variation (CV) of errors
stability = df.groupby('NoiseLevel')['ErrorPercent'].apply(
    lambda x: (x.std() / x.mean() * 100) if x.mean() > 0 else 0
).reset_index()
stability.columns = ['NoiseLevel', 'Stability_CV_%']
print("Stability (Coefficient of Variation):")
print(stability.to_string(index=False))
print()

# Detectability: percentage of faults with error < 10%
detectability = df.groupby('NoiseLevel').apply(
    lambda x: (x['ErrorPercent'] < 10).sum() / len(x) * 100
).reset_index()
detectability.columns = ['NoiseLevel', 'Detectability_%']
print("Detectability (Error < 10%):")
print(detectability.to_string(index=False))
print()

# Sensitivity to noise: error increase rate
if len(accuracy_vs_noise) > 1:
    noise_sensitivity = accuracy_vs_noise.copy()
    noise_sensitivity['ErrorIncrease_%'] = noise_sensitivity['MeanError_%'].diff()
    noise_sensitivity['NoiseIncrease'] = noise_sensitivity['NoiseLevel'].diff()
    noise_sensitivity['Sensitivity'] = noise_sensitivity['ErrorIncrease_%'] / noise_sensitivity['NoiseIncrease']
    print("Sensitivity to Noise (Error increase per unit noise):")
    print(noise_sensitivity[['NoiseLevel', 'MeanError_%', 'Sensitivity']].to_string(index=False))
    print()

# Combine all additional metrics
additional_metrics = stability.merge(detectability, on='NoiseLevel')
additional_metrics.to_csv(RESULTS_DIR / 'additional_metrics.csv', index=False)
print(f"✓ Saved additional metrics: {RESULTS_DIR / 'additional_metrics.csv'}")
print()

# ============================================================================
# FINAL SUMMARY
# ============================================================================
print("="*80)
print("ANALYSIS COMPLETE!")
print("="*80)
print()
print("Generated Files:")
print("-"*80)
print("CSV Tables:")
for csv_file in sorted(RESULTS_DIR.glob('*.csv')):
    print(f"  • {csv_file}")
print()
print("Figures:")
for fig_file in sorted(FIGURES_DIR.glob('*.png')):
    print(f"  • {fig_file}")
print()
print("All outputs are thesis-ready and saved in:")
print(f"  • Results: {RESULTS_DIR.absolute()}")
print(f"  • Figures: {FIGURES_DIR.absolute()}")
print()
print("="*80)
