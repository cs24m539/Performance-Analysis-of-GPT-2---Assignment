#!/usr/bin/env python3
# compute_oi_from_perf.py
# Usage: python3 compute_oi_from_perf.py perf_full_run.txt

import sys
import re
from pathlib import Path

if len(sys.argv) < 2:
    print("Usage: python3 compute_oi_from_perf.py <perf_output_file>")
    sys.exit(1)

p = Path(sys.argv[1])
if not p.exists():
    print("File not found:", p)
    sys.exit(1)

txt = p.read_text()

def find_count(name_variants):
    # Try several variants, return int count or 0
    for name in name_variants:
        # match lines like: "   21,287      L1-dcache-load-misses            #    5.62% of ..."
        m = re.search(r'([\d,]+)\s+' + re.escape(name), txt, flags=re.IGNORECASE)
        if m:
            return int(m.group(1).replace(',',''))
    return 0

# event name variants to search in perf output
events = {
    'scalar_single': ['fp_arith_inst_retired.scalar_single', 'fp_arith_inst_retired.scalar single', 'fp_arith_inst_retired.scalar_single'],
    'scalar_double': ['fp_arith_inst_retired.scalar_double', 'fp_arith_inst_retired.scalar double'],
    'p128_single':   ['fp_arith_inst_retired.128b_packed_single', 'fp_arith_inst_retired.128b_packed single', 'fp_arith_inst_retired.128b_packed_single'],
    'p128_double':   ['fp_arith_inst_retired.128b_packed_double', 'fp_arith_inst_retired.128b_packed double'],
    'p256_single':   ['fp_arith_inst_retired.256b_packed_single', 'fp_arith_inst_retired.256b_packed single'],
    'p256_double':   ['fp_arith_inst_retired.256b_packed_double', 'fp_arith_inst_retired.256b_packed double'],
    'vector':        ['fp_arith_inst_retired.vector', 'fp_arith_inst_retired.vector'],
    'l1_loads':      ['L1-dcache-loads','l1-dcache-loads','L1-dcache loads','l1-dcache loads'],
    'l1_load_misses':['L1-dcache-load-misses','l1-dcache-load-misses','L1-dcache load-misses','l1-dcache load-misses'],
    'l3_miss':       ['mem_load_retired.l3_miss','mem_load_retired.l3_miss'],
    'l3_hit':        ['mem_load_retired.l3_hit','mem_load_retired.l3_hit'],
    'cycles':        ['cycles'],
    'instructions':  ['instructions','insns','instructions'],
}

counts = {k: find_count(v) for k,v in events.items()}

# time
m = re.search(r'([\d\.]+)\s+seconds time elapsed', txt)
time_s = float(m.group(1)) if m else None

# prefer L3 misses (DRAM) for bytes if present, otherwise L1 load misses
cache_line = 64
l3_misses = counts['l3_miss']
l1_misses = counts['l1_load_misses']
if l3_misses:
    bytes_transferred = l3_misses * cache_line
    bytes_source = 'L3_misses'
else:
    bytes_transferred = l1_misses * cache_line
    bytes_source = 'L1_misses'

# FLOPs calculation: compute two flavors (FMA=1 and FMA=2)
S = counts['scalar_single']
D = counts['scalar_double']
P128S = counts['p128_single']
P128D = counts['p128_double']
P256S = counts['p256_single']
P256D = counts['p256_double']
V = counts['vector']

# lanes per packed instruction
# 128b = 16 bytes -> singles = 4 (32-bit), doubles = 2 (64-bit)
# 256b = 32 bytes -> singles = 8, doubles = 4
def lanes128_single(): return 128//32
def lanes128_double(): return 128//64
def lanes256_single(): return 256//32
def lanes256_double(): return 256//64

# FLOPs assuming 1 op per lane and assuming 2 ops per lane (FMA)
flops_no_fma = 0
flops_fma = 0

flops_no_fma += S * 1
flops_no_fma += D * 1
flops_fma     += S * 1
flops_fma     += D * 1

flops_no_fma += P128S * lanes128_single()
flops_fma     += P128S * lanes128_single() * 2

flops_no_fma += P128D * lanes128_double()
flops_fma     += P128D * lanes128_double() * 2

flops_no_fma += P256S * lanes256_single()
flops_fma     += P256S * lanes256_single() * 2

flops_no_fma += P256D * lanes256_double()
flops_fma     += P256D * lanes256_double() * 2

# vector event: unknown width -> we print the count and leave it as ambiguous
# If vector present, we show it and assume 4 lanes as fallback for estimation
vector_assumed_lanes = 4
flops_no_fma += V * vector_assumed_lanes
flops_fma     += V * vector_assumed_lanes * 2

def fmt(n):
    return f"{n:,}"

print("Parsed perf counts (zeros mean event not present or zero):")
for k in ['scalar_single','scalar_double','p128_single','p128_double','p256_single','p256_double','vector','l1_loads','l1_load_misses','l3_miss','cycles','instructions']:
    print(f"  {k:15s}: {fmt(counts.get(k,0))}")

print()
print(f"Wallclock time (seconds): {time_s if time_s is not None else 'NOT FOUND'}")
print(f"Bytes estimate source: {bytes_source}")
print(f"Bytes transferred estimate : {fmt(bytes_transferred)} bytes")

if time_s:
    gflops_no_fma = flops_no_fma / (time_s * 1e9)
    gflops_fma = flops_fma / (time_s * 1e9)
else:
    gflops_no_fma = None
    gflops_fma = None

print()
print("FLOP estimates:")
print(f"  FLOPs (assume 1 FP-op per lane) : {fmt(flops_no_fma)}")
print(f"  FLOPs (assume FMA counts as 2) : {fmt(flops_fma)}")
if time_s:
    print(f"  GFLOPS (1-op/inst) : {gflops_no_fma:.3f} GFLOPS")
    print(f"  GFLOPS (FMA=2)     : {gflops_fma:.3f} GFLOPS")

# Operation intensity
if bytes_transferred>0:
    oi_no_fma = flops_no_fma / bytes_transferred
    oi_fma = flops_fma / bytes_transferred
    print()
    print("Operation Intensity (FLOP / byte):")
    print(f"  OI (1-op/inst) : {oi_no_fma:.6g} FLOP/byte")
    print(f"  OI (FMA=2)     : {oi_fma:.6g} FLOP/byte")
else:
    print("\nBytes transferred is zero — cannot compute OI.")

print("\nNotes:")
print(" - The script prefers mem_load_retired.l3_miss for bytes; if missing it uses L1-dcache-load-misses.")
print(" - 'vector' event is ambiguous; script uses 4 lanes as fallback for vector events. Edit if you know vector width.")

