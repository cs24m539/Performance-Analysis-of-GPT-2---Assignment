import matplotlib.pyplot as plt
import numpy as np
import re
import os

# System parameters (REPLACE WITH YOUR ACTUAL VALUES)
peak_memory_bandwidth = 14.15  # GB/s
peak_compute_performance = 198.4  # GFLOPS

# Thread counts tested
thread_counts = [1, 2, 4, 8, 12, 16, 20, 24, 28, 32]

# Data structure to store results
# REPLACE these with your actual measurements from perf output
thread_data = {
    1:  {'flops': 979377279441, 'bytes': 76414649408, 'gflops': 12.177, 'time': 80.427298262},
    2:  {'flops': 979399110527, 'bytes': 77511631360, 'gflops': 17.564 , 'time': 55.760547598},
    4:  {'flops': 979004187136, 'bytes': 79480876800, 'gflops': 19.813, 'time': 49.4115134},
    8:  {'flops': 979186739205, 'bytes': 93306249088, 'gflops': 9.846, 'time': 99.452185208},
    12: {'flops': 978006928234, 'bytes': 103688866944, 'gflops': 6.812, 'time': 143.570225432},
    16: {'flops': 979917079604, 'bytes': 105907939776, 'gflops': 6.359, 'time': 154.105235969},
    20: {'flops': 979873127707, 'bytes': 106694999744, 'gflops': 5.878, 'time': 166.714023291},
    24: {'flops': 979080461174, 'bytes': 113020397440, 'gflops': 4.951, 'time': 197.761019111},
    28: {'flops': 977487145569, 'bytes': 125670439168, 'gflops': 3.781, 'time': 258.558526658},
    32: {'flops': 979307325714, 'bytes': 130568014208, 'gflops': 3.414, 'time': 286.829475243},
}

# Calculate Operation Intensity for each thread count
for threads, data in thread_data.items():
    data['oi'] = data['flops'] / data['bytes']

# Create figure with subplots
fig = plt.figure(figsize=(16, 10))

# =====================
# Subplot 1: Roofline with Thread Scaling
# =====================
ax1 = plt.subplot(2, 2, 1)

# Generate operation intensity range
oi_range = np.logspace(-2, 2, 1000)

# Calculate roofline
ridge_point = peak_compute_performance / peak_memory_bandwidth
memory_bound = peak_memory_bandwidth * oi_range
compute_bound = np.ones_like(oi_range) * peak_compute_performance
roofline = np.minimum(memory_bound, compute_bound)

# Plot roofline
ax1.loglog(oi_range, roofline, 'k-', linewidth=2.5, label='Roofline', zorder=1)

# Add ridge point
ax1.axvline(x=ridge_point, color='gray', linestyle='--', alpha=0.5)

# Plot thread scaling points with color gradient
colors = plt.cm.viridis(np.linspace(0, 1, len(thread_counts)))

for i, threads in enumerate(thread_counts):
    data = thread_data[threads]
    ax1.loglog(data['oi'], data['gflops'], 
              marker='o', markersize=8, 
              color=colors[i], 
              markeredgewidth=1.5, 
              markeredgecolor='black',
              label=f'{threads} threads',
              zorder=2)

ax1.set_xlabel('Operation Intensity (FLOPs/Byte)', fontsize=12, fontweight='bold')
ax1.set_ylabel('Performance (GFLOPS)', fontsize=12, fontweight='bold')
ax1.set_title('Roofline Analysis: Thread Scaling', fontsize=14, fontweight='bold')
ax1.grid(True, which='both', alpha=0.3)
ax1.legend(loc='upper left', fontsize=8, ncol=2)
ax1.set_xlim([0.01, 100])
ax1.set_ylim([1, peak_compute_performance * 1.5])

# =====================
# Subplot 2: Speedup vs Thread Count
# =====================
ax2 = plt.subplot(2, 2, 2)

gflops_values = [thread_data[t]['gflops'] for t in thread_counts]
baseline_gflops = thread_data[1]['gflops']
speedup = [g / baseline_gflops for g in gflops_values]
ideal_speedup = thread_counts

ax2.plot(thread_counts, speedup, 'o-', linewidth=2, markersize=8, 
         label='Actual Speedup', color='blue')
ax2.plot(thread_counts, ideal_speedup, '--', linewidth=2, 
         label='Ideal Speedup', color='red', alpha=0.7)

ax2.set_xlabel('Number of Threads', fontsize=12, fontweight='bold')
ax2.set_ylabel('Speedup', fontsize=12, fontweight='bold')
ax2.set_title('Parallel Scaling Efficiency', fontsize=14, fontweight='bold')
ax2.grid(True, alpha=0.3)
ax2.legend(fontsize=10)
ax2.set_xticks(thread_counts)

# =====================
# Subplot 3: Performance vs Thread Count
# =====================
ax3 = plt.subplot(2, 2, 3)

ax3.plot(thread_counts, gflops_values, 'o-', linewidth=2, markersize=8, color='green')
ax3.axhline(y=peak_compute_performance, color='red', linestyle='--', 
           linewidth=2, alpha=0.7, label=f'Peak ({peak_compute_performance} GFLOPS)')

ax3.set_xlabel('Number of Threads', fontsize=12, fontweight='bold')
ax3.set_ylabel('Performance (GFLOPS)', fontsize=12, fontweight='bold')
ax3.set_title('Absolute Performance vs Threads', fontsize=14, fontweight='bold')
ax3.grid(True, alpha=0.3)
ax3.legend(fontsize=10)
ax3.set_xticks(thread_counts)

# =====================
# Subplot 4: Parallel Efficiency
# =====================
ax4 = plt.subplot(2, 2, 4)

efficiency = [(s / t) * 100 for s, t in zip(speedup, thread_counts)]

ax4.plot(thread_counts, efficiency, 'o-', linewidth=2, markersize=8, color='orange')
ax4.axhline(y=100, color='red', linestyle='--', linewidth=2, alpha=0.7, label='100% Efficiency')

ax4.set_xlabel('Number of Threads', fontsize=12, fontweight='bold')
ax4.set_ylabel('Parallel Efficiency (%)', fontsize=12, fontweight='bold')
ax4.set_title('Parallel Efficiency', fontsize=14, fontweight='bold')
ax4.grid(True, alpha=0.3)
ax4.legend(fontsize=10)
ax4.set_xticks(thread_counts)
ax4.set_ylim([0, 120])

plt.tight_layout()
plt.savefig('thread_scaling_analysis_task8.png', dpi=300, bbox_inches='tight')
plt.show()

# =====================
# Print Detailed Analysis
# =====================
print("\n" + "="*70)
print("THREAD SCALING ANALYSIS - TASK 8")
print("="*70)

print(f"\nSystem Specifications:")
print(f"  Peak Memory Bandwidth: {peak_memory_bandwidth} GB/s")
print(f"  Peak Compute Performance: {peak_compute_performance} GFLOPS")
print(f"  Ridge Point (OI): {ridge_point:.3f} FLOPs/Byte")

print("\n" + "-"*70)
print(f"{'Threads':<10} {'GFLOPS':<12} {'Speedup':<12} {'Efficiency':<12} {'OI':<12}")
print("-"*70)

for i, threads in enumerate(thread_counts):
    data = thread_data[threads]
    sp = speedup[i]
    eff = efficiency[i]
    print(f"{threads:<10} {data['gflops']:<12.2f} {sp:<12.2f} {eff:<12.2f}% {data['oi']:<12.3f}")

print("-"*70)

# Calculate scaling metrics
max_threads = thread_counts[-1]
max_speedup = speedup[-1]
max_efficiency = efficiency[-1]
peak_utilization = (thread_data[max_threads]['gflops'] / peak_compute_performance) * 100

print("\n" + "="*70)
print("SCALING SUMMARY")
print("="*70)
print(f"Maximum Threads Tested: {max_threads}")
print(f"Maximum Speedup Achieved: {max_speedup:.2f}x")
print(f"Final Parallel Efficiency: {max_efficiency:.2f}%")
print(f"Peak Compute Utilization: {peak_utilization:.2f}%")

# Determine bottleneck
avg_oi = np.mean([data['oi'] for data in thread_data.values()])
if avg_oi < ridge_point:
    bottleneck = "Memory-Bound (OI < Ridge Point)"
    recommendation = "Performance limited by memory bandwidth"
else:
    bottleneck = "Compute-Bound (OI > Ridge Point)"
    recommendation = "Performance limited by compute capacity"

print(f"\nBottleneck Analysis:")
print(f"  Average OI: {avg_oi:.3f} FLOPs/Byte")
print(f"  Classification: {bottleneck}")
print(f"  Recommendation: {recommendation}")

print("\n" + "="*70)
print("KEY OBSERVATIONS")
print("="*70)

# Analyze scaling behavior
if max_speedup > 0.85 * max_threads:
    scaling = "Excellent - Near linear scaling"
elif max_speedup > 0.6 * max_threads:
    scaling = "Good - Reasonable scaling with some overhead"
else:
    scaling = "Poor - Significant scaling bottlenecks"

print(f"1. Scaling Behavior: {scaling}")
print(f"2. As threads increase, we observe:")

# Check if approaching peak
if peak_utilization > 80:
    print(f"   - High utilization ({peak_utilization:.1f}%) of peak compute")
elif peak_utilization > 50:
    print(f"   - Moderate utilization ({peak_utilization:.1f}%) of peak compute")
else:
    print(f"   - Low utilization ({peak_utilization:.1f}%) of peak compute")

# Check efficiency drop
eff_drop = efficiency[0] - efficiency[-1]
if eff_drop > 50:
    print(f"   - Significant efficiency drop ({eff_drop:.1f}%) due to overhead")
elif eff_drop > 20:
    print(f"   - Moderate efficiency drop ({eff_drop:.1f}%) from parallelization overhead")
else:
    print(f"   - Good efficiency maintained ({eff_drop:.1f}% drop)")

print("\n3. MKL Optimization Impact:")
print("   - Intel MKL provides optimized BLAS routines")
print("   - Thread scaling benefits from MKL's parallel implementation")
print("   - Performance gains plateau as system resources saturate")

print("\n" + "="*70)
