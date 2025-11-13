#!/usr/bin/env python3
"""
Roofline Analysis Plotter for CS6886W Assignment 2
Plots performance of GPT-2 variants on Roofline model
"""

import matplotlib.pyplot as plt
import numpy as np

# ============================================================================
# STEP 1: CONFIGURE YOUR SYSTEM PARAMETERS
# ============================================================================

# TODO: Replace with YOUR system's actual values
# You can find these by:
# - Peak Memory Bandwidth: Run STREAM benchmark
# - Peak Compute: CPU specs (cores × freq × ops_per_cycle × SIMD_width)

peak_memory_bandwidth = 14.15  # GB/s (REPLACE WITH YOUR VALUE)
peak_compute_performance = 198.4  # GFLOPS (REPLACE WITH YOUR VALUE)

# ============================================================================
# STEP 2: ENTER YOUR MEASURED PERFORMANCE DATA
# ============================================================================

# TODO: Replace with YOUR actual measurements from perf counters and benchmarks

variants = {
    'Naive (Task 3)': {
        'flops': 955271724668,      # Total FLOPs (from perf counters)
        'bytes': 16040251392,       # Total bytes transferred (from perf)
        'gflops': 1.281,        # Achieved GFLOPS (calculated)
        'color': 'red',
        'marker': 'o'
    },
    'Default (Task 4)': {
        'flops': 979340408230,      # Total FLOPs
        'bytes': 105737511552,       # Total bytes transferred
        'gflops': 11.931,       # Achieved GFLOPS
        'color': 'blue',
        'marker': 's'
    },
    'OpenBLAS (Task 5)': {
        'flops': 979324247060,      # Total FLOPs
        'bytes': 77057056192,       # Total bytes transferred
        'gflops': 12.279,      # Achieved GFLOPS
        'color': 'green',
        'marker': '^'
    }
}

# ============================================================================
# CALCULATION: Operation Intensity
# ============================================================================

print("="*70)
print("CALCULATING OPERATION INTENSITY")
print("="*70)

for name, data in variants.items():
    data['oi'] = data['flops'] / data['bytes']  # FLOPs per Byte
    print(f"{name:20s}: OI = {data['oi']:.3f} FLOPs/Byte")

print()

# ============================================================================
# ROOFLINE PLOT GENERATION
# ============================================================================

fig, ax = plt.subplots(figsize=(12, 8))

# Generate operation intensity range
oi_range = np.logspace(-2, 2, 1000)

# Calculate roofline components
ridge_point = peak_compute_performance / peak_memory_bandwidth
memory_bound = peak_memory_bandwidth * oi_range
compute_bound = np.ones_like(oi_range) * peak_compute_performance
roofline = np.minimum(memory_bound, compute_bound)

# Plot the roofline
ax.loglog(oi_range, roofline, 'k-', linewidth=2.5, label='Roofline', zorder=1)

# Add ridge point line
ax.axvline(x=ridge_point, color='gray', linestyle='--', alpha=0.5, linewidth=1.5)
ax.text(ridge_point * 1.2, peak_compute_performance/3, 
        f'Ridge Point\nOI = {ridge_point:.2f} FLOPs/Byte',
        fontsize=10, bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

# Plot memory bandwidth ceiling
ax.loglog([oi_range[0], ridge_point], 
          [peak_memory_bandwidth * oi_range[0], peak_compute_performance],
          'b--', linewidth=1.5, alpha=0.5, 
          label=f'Memory Bandwidth Ceiling ({peak_memory_bandwidth} GB/s)')

# Plot compute ceiling
ax.axhline(y=peak_compute_performance, color='r', linestyle='--', 
           linewidth=1.5, alpha=0.5, 
           label=f'Compute Ceiling ({peak_compute_performance} GFLOPS)')

# Plot data points for each variant
for name, data in variants.items():
    ax.loglog(data['oi'], data['gflops'], 
             marker=data['marker'], markersize=14, 
             color=data['color'], label=name,
             markeredgewidth=2, markeredgecolor='black', zorder=3)
    
    # Add annotation
    ax.annotate(f"{name}\n({data['oi']:.2f}, {data['gflops']:.1f})",
               xy=(data['oi'], data['gflops']),
               xytext=(15, 15), textcoords='offset points',
               fontsize=9, 
               bbox=dict(boxstyle='round,pad=0.5', facecolor=data['color'], 
                        alpha=0.3, edgecolor='black'),
               arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0',
                             color='black', lw=1))

# Formatting
ax.set_xlabel('Operation Intensity (FLOPs/Byte)', fontsize=14, fontweight='bold')
ax.set_ylabel('Performance (GFLOPS)', fontsize=14, fontweight='bold')
ax.set_title('Roofline Analysis: GPT-2 Performance Variants\nCS6886W Assignment 2', 
            fontsize=16, fontweight='bold', pad=20)
ax.grid(True, which='both', alpha=0.3, linestyle=':', linewidth=0.5)
ax.legend(loc='lower right', fontsize=10, framealpha=0.9)

# Set axis limits
ax.set_xlim([0.01, 100])
ax.set_ylim([1, peak_compute_performance * 2])

# Add shaded regions
memory_bound_region = ax.fill_between(
    [0.01, ridge_point], [1, 1], 
    [peak_compute_performance * 2, peak_compute_performance * 2],
    alpha=0.1, color='blue', label='Memory-Bound Region'
)
compute_bound_region = ax.fill_between(
    [ridge_point, 100], [1, 1], 
    [peak_compute_performance * 2, peak_compute_performance * 2],
    alpha=0.1, color='red', label='Compute-Bound Region'
)

plt.tight_layout()

# Save plot
output_file = 'roofline_analysis_task7.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"\n✓ Plot saved as: {output_file}")

plt.show()

# ============================================================================
# ANALYSIS REPORT
# ============================================================================

print("\n" + "="*70)
print("ROOFLINE ANALYSIS SUMMARY")
print("="*70)

print(f"\nSystem Specifications:")
print(f"  Peak Memory Bandwidth:    {peak_memory_bandwidth} GB/s")
print(f"  Peak Compute Performance: {peak_compute_performance} GFLOPS")
print(f"  Ridge Point:              {ridge_point:.3f} FLOPs/Byte")

print("\n" + "-"*70)
print(f"{'Variant':<25} {'OI':<12} {'GFLOPS':<12} {'Region':<20} {'Efficiency':<12}")
print("-"*70)

for name, data in variants.items():
    region = "Memory-Bound" if data['oi'] < ridge_point else "Compute-Bound"
    efficiency = (data['gflops'] / peak_compute_performance) * 100
    
    print(f"{name:<25} {data['oi']:<12.3f} {data['gflops']:<12.2f} "
          f"{region:<20} {efficiency:<12.2f}%")

print("-"*70)

print("\n" + "="*70)
print("DETAILED ANALYSIS")
print("="*70)

for name, data in variants.items():
    region = "Memory-Bound" if data['oi'] < ridge_point else "Compute-Bound"
    efficiency = (data['gflops'] / peak_compute_performance) * 100
    
    print(f"\n{name}:")
    print(f"  Operation Intensity:     {data['oi']:.3f} FLOPs/Byte")
    print(f"  Achieved Performance:    {data['gflops']:.2f} GFLOPS")
    print(f"  Performance Region:      {region}")
    print(f"  Compute Efficiency:      {efficiency:.2f}%")
    
    if data['oi'] < ridge_point:
        # Memory-bound
        theoretical_max = peak_memory_bandwidth * data['oi']
        memory_efficiency = (data['gflops'] / theoretical_max) * 100
        print(f"  Memory Bandwidth Bound:  {theoretical_max:.2f} GFLOPS")
        print(f"  Memory Efficiency:       {memory_efficiency:.2f}%")
        print(f"  Bottleneck:              Memory bandwidth")
        print(f"  Optimization Strategy:   Improve data locality, reduce memory traffic")
    else:
        # Compute-bound
        print(f"  Compute Bound:           {peak_compute_performance:.2f} GFLOPS")
        print(f"  Bottleneck:              Compute capacity")
        print(f"  Optimization Strategy:   Improve arithmetic intensity, use SIMD/vectorization")

print("\n" + "="*70)
print("COMPARATIVE INSIGHTS")
print("="*70)

# Calculate speedups
baseline_perf = variants['Naive (Task 3)']['gflops']

print("\nSpeedup vs Naive Execution:")
for name, data in variants.items():
    speedup = data['gflops'] / baseline_perf
    print(f"  {name:25s}: {speedup:.2f}x")

print("\n" + "="*70)

# Save analysis to text file
with open('roofline_analysis_report.txt', 'w') as f:
    f.write("="*70 + "\n")
    f.write("ROOFLINE ANALYSIS REPORT - CS6886W Assignment 2\n")
    f.write("="*70 + "\n\n")
    
    f.write(f"System Specifications:\n")
    f.write(f"  Peak Memory Bandwidth:    {peak_memory_bandwidth} GB/s\n")
    f.write(f"  Peak Compute Performance: {peak_compute_performance} GFLOPS\n")
    f.write(f"  Ridge Point:              {ridge_point:.3f} FLOPs/Byte\n\n")
    
    for name, data in variants.items():
        region = "Memory-Bound" if data['oi'] < ridge_point else "Compute-Bound"
        efficiency = (data['gflops'] / peak_compute_performance) * 100
        f.write(f"{name}:\n")
        f.write(f"  Operation Intensity:  {data['oi']:.3f} FLOPs/Byte\n")
        f.write(f"  Performance:          {data['gflops']:.2f} GFLOPS\n")
        f.write(f"  Region:               {region}\n")
        f.write(f"  Efficiency:           {efficiency:.2f}%\n\n")

print("✓ Analysis report saved as: roofline_analysis_report.txt")
print("\n" + "="*70)
print("NEXT STEPS:")
print("="*70)
print("1. Include 'roofline_analysis_task7.png' in your report")
print("2. Include 'roofline_analysis_report.txt' analysis")
print("3. Discuss the bottlenecks and optimization opportunities")
print("="*70 + "\n")
