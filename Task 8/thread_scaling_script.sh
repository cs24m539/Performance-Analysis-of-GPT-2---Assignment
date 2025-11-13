#!/bin/bash

# Thread Scaling Benchmark Script for Task 8
# Fixed version with proper path handling for build/bin/llama-bench

set -e  # Exit on error

# ============================================================================
# CONFIGURATION
# ============================================================================

# Detect llama.cpp directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Try to find llama-bench executable in various locations
if [ -f "$SCRIPT_DIR/build/bin/llama-bench" ]; then
    LLAMA_DIR="$SCRIPT_DIR"
    BENCHMARK_CMD="$SCRIPT_DIR/build/bin/llama-bench"
elif [ -f "$SCRIPT_DIR/llama-bench" ]; then
    LLAMA_DIR="$SCRIPT_DIR"
    BENCHMARK_CMD="$SCRIPT_DIR/llama-bench"
elif [ -f "$HOME/llama.cpp/build/bin/llama-bench" ]; then
    LLAMA_DIR="$HOME/llama.cpp"
    BENCHMARK_CMD="$HOME/llama.cpp/build/bin/llama-bench"
elif [ -f "$HOME/llama.cpp/llama-bench" ]; then
    LLAMA_DIR="$HOME/llama.cpp"
    BENCHMARK_CMD="$HOME/llama.cpp/llama-bench"
elif [ -f "./build/bin/llama-bench" ]; then
    LLAMA_DIR="."
    BENCHMARK_CMD="./build/bin/llama-bench"
elif [ -f "./llama-bench" ]; then
    LLAMA_DIR="."
    BENCHMARK_CMD="./llama-bench"
else
    echo "Error: Cannot find llama-bench executable!"
    echo "Searched in:"
    echo "  - $SCRIPT_DIR/build/bin/llama-bench"
    echo "  - $SCRIPT_DIR/llama-bench"
    echo "  - $HOME/llama.cpp/build/bin/llama-bench"
    echo "  - $HOME/llama.cpp/llama-bench"
    echo ""
    echo "Please build llama.cpp first:"
    echo "  cd ~/llama.cpp"
    echo "  cmake -B build && cmake --build build --config Release"
    exit 1
fi

cd "$LLAMA_DIR"
echo "Working directory: $(pwd)"
echo "Benchmark command: $BENCHMARK_CMD"
echo ""

# Configuration
MODEL_FILE="gpt2-medium.gguf"
THREADS=(1 2 4 8 12 16 20 24 28 32)  # Add more if needed: 12 16 20 24 28 32
OUTPUT_DIR="task8_results"

# Check if model exists
if [ ! -f "$MODEL_FILE" ]; then
    echo "Error: Model file '$MODEL_FILE' not found!"
    echo "Please ensure $MODEL_FILE is in $LLAMA_DIR"
    echo "Current directory: $(pwd)"
    ls -lh *.gguf 2>/dev/null || echo "No .gguf files found"
    exit 1
fi

# Perf events (adjust based on your CPU - see Task 6)
PERF_EVENTS="fp_arith_inst_retired.scalar_single,fp_arith_inst_retired.scalar_double,fp_arith_inst_retired.128b_packed_single,fp_arith_inst_retired.128b_packed_double,fp_arith_inst_retired.vector,mem_load_retired.l1_hit,mem_load_retired.l1_miss,mem_load_retired.l2_hit,mem_load_retired.l3_hit,mem_load_retired.l3_miss,L1-dcache-loads,L1-dcache-load-misses,cycles,instructions"

# Try to add FP counters if available
if perf list 2>/dev/null | grep -q "fp_arith_inst_retired.scalar_single"; then
    PERF_EVENTS="$PERF_EVENTS,fp_arith_inst_retired.scalar_single,fp_arith_inst_retired.scalar_double"
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

echo "=========================================="
echo "Thread Scaling Benchmark - Task 8"
echo "=========================================="
echo "Model: $MODEL_FILE"
echo "Thread counts: ${THREADS[@]}"
echo "Output directory: $OUTPUT_DIR"
echo "Perf events: $PERF_EVENTS"
echo ""

# ============================================================================
# CHECK BUILD CONFIGURATION
# ============================================================================

echo "Checking build configuration..."

# Check if we need to rebuild
if [ ! -f "$BENCHMARK_CMD" ]; then
    echo "llama-bench not found, building now..."
    
    # Check if Intel oneAPI is available
    if [ -f "/opt/intel/oneapi/setvars.sh" ]; then
        echo "Found Intel oneAPI at /opt/intel/oneapi"
        source /opt/intel/oneapi/setvars.sh intel64 > /dev/null 2>&1 || true
        USE_MKL=true
    elif [ -f "/home/intel/oneapi/setvars.sh" ]; then
        echo "Found Intel oneAPI at /home/intel/oneapi"
        source /home/intel/oneapi/setvars.sh intel64 > /dev/null 2>&1 || true
        USE_MKL=true
    elif [ -f "$HOME/intel/oneapi/setvars.sh" ]; then
        echo "Found Intel oneAPI at $HOME/intel/oneapi"
        source "$HOME/intel/oneapi/setvars.sh" intel64 > /dev/null 2>&1 || true
        USE_MKL=true
    else
        echo "Intel oneAPI not found, will use OpenBLAS"
        USE_MKL=false
    fi

    echo ""
    echo "Building llama.cpp..."

    # Clean previous build
    rm -rf build

    if [ "$USE_MKL" = true ]; then
        echo "Building with Intel MKL..."
        cmake -B build \
          -DGGML_BLAS=ON \
          -DGGML_BLAS_VENDOR=Intel10_64lp \
          -DCMAKE_C_COMPILER=icx \
          -DCMAKE_CXX_COMPILER=icpx \
          -DGGML_NATIVE=ON 2>&1 | tee "$OUTPUT_DIR/build_log.txt"
    else
        echo "Building with OpenBLAS..."
        cmake -B build \
          -DGGML_BLAS=ON \
          -DGGML_BLAS_VENDOR=OpenBLAS \
          -DGGML_NATIVE=ON 2>&1 | tee "$OUTPUT_DIR/build_log.txt"
    fi

    cmake --build build --config Release 2>&1 | tee -a "$OUTPUT_DIR/build_log.txt"

    echo ""
    echo "Build completed."
else
    echo "Using existing build: $BENCHMARK_CMD"
fi

# Verify llama-bench exists
if [ ! -f "$BENCHMARK_CMD" ]; then
    echo "Error: llama-bench not found after build!"
    echo "Expected location: $BENCHMARK_CMD"
    echo "Listing build directory:"
    ls -la build/bin/ 2>/dev/null || echo "build/bin/ not found"
    exit 1
fi

echo "✓ llama-bench found: $(ls -lh $BENCHMARK_CMD)"
echo ""

# ============================================================================
# RUN BENCHMARKS
# ============================================================================

echo "Starting benchmarks..."
echo ""

for t in "${THREADS[@]}"; do
    echo "=========================================="
    echo "Running with $t thread(s)..."
    echo "=========================================="
    
    OUTPUT_FILE="$OUTPUT_DIR/benchmark_${t}threads.txt"
    PERF_FILE="$OUTPUT_DIR/perf_${t}threads.txt"
    
    # Standard benchmark run
    echo "Standard benchmark run..."
    "$BENCHMARK_CMD" -m "$MODEL_FILE" -p 0 -n 256 -t "$t" 2>&1 | tee "$OUTPUT_FILE"
    
    echo ""
    echo "Running with perf counters..."
    
    # Run with perf (may need sudo)
    if command -v perf &> /dev/null; then
        sudo perf stat -e "$PERF_EVENTS" \
            -o "$PERF_FILE" \
            "$BENCHMARK_CMD" -m "$MODEL_FILE" -p 0 -n 256 -t "$t" 2>&1 | tee -a "$OUTPUT_FILE"
    else
        echo "Warning: perf not available, skipping perf counters"
        echo "Install with: sudo apt install linux-tools-generic"
    fi
    
    echo ""
    echo "Results saved to:"
    echo "  - Benchmark: $OUTPUT_FILE"
    echo "  - Perf data: $PERF_FILE"
    echo ""
    
    # Small delay between runs
    sleep 2
done

# ============================================================================
# SUMMARY
# ============================================================================

echo "=========================================="
echo "All benchmarks completed!"
echo "=========================================="
echo "Results directory: $OUTPUT_DIR"
echo ""

# Parse and display summary
echo "Performance Summary:"
echo "--------------------"
printf "%-10s %-20s %-15s\n" "Threads" "Tokens/sec" "Time (s)"
echo "--------------------"

for t in "${THREADS[@]}"; do
    OUTPUT_FILE="$OUTPUT_DIR/benchmark_${t}threads.txt"
    
    if [ -f "$OUTPUT_FILE" ]; then
        # Extract tokens/sec from output (try multiple patterns)
        TPS=$(grep -oP 'tg 256.*?\K[\d.]+(?= ±)' "$OUTPUT_FILE" 2>/dev/null || \
              grep -oP '[\d.]+(?= tokens/s)' "$OUTPUT_FILE" 2>/dev/null | head -1 || \
              echo "N/A")
        
        if [ "$TPS" != "N/A" ] && [ -n "$TPS" ]; then
            # Calculate time if we have tps
            TIME=$(echo "scale=2; 256 / $TPS" | bc 2>/dev/null || echo "N/A")
        else
            TIME="N/A"
        fi
        
        printf "%-10s %-20s %-15s\n" "$t" "$TPS" "$TIME"
    fi
done

echo "--------------------"
echo ""

# ============================================================================
# GENERATE ANALYSIS SCRIPT
# ============================================================================

cat > "$OUTPUT_DIR/parse_results.sh" << 'PARSE_EOF'
#!/bin/bash
# Quick result parser

echo "Thread Scaling Results Summary"
echo "=============================="
echo ""

for f in task8_results/benchmark_*threads.txt; do
    if [ -f "$f" ]; then
        threads=$(basename "$f" | grep -oP '\d+(?=threads)')
        tps=$(grep -oP 'tg 256.*?\K[\d.]+(?= ±)' "$f" 2>/dev/null || \
              grep -oP '[\d.]+(?= tokens/s)' "$f" 2>/dev/null | head -1)
        
        if [ -n "$tps" ]; then
            printf "Threads: %2s  ->  %8.2f tokens/sec\n" "$threads" "$tps"
        fi
    fi
done
PARSE_EOF

chmod +x "$OUTPUT_DIR/parse_results.sh"

echo "Analysis tools created:"
echo "  - $OUTPUT_DIR/parse_results.sh  (quick summary)"
echo ""

# ============================================================================
# NEXT STEPS
# ============================================================================

echo "Next steps:"
echo "==========="
echo "1. View summary:"
echo "   $OUTPUT_DIR/parse_results.sh"
echo ""
echo "2. Analyze individual results:"
echo "   cat $OUTPUT_DIR/benchmark_1threads.txt"
echo "   cat $OUTPUT_DIR/perf_1threads.txt"
echo ""
echo "3. Create plots:"
echo "   python3 thread_scaling_analysis.py"
echo ""
echo "4. For Task 8 deliverables, include:"
echo "   - All benchmark logs from $OUTPUT_DIR/"
echo "   - Performance counter outputs"
echo "   - Roofline plot with thread scaling"
echo "   - Analysis of scaling efficiency"
echo ""
echo "=========================================="
