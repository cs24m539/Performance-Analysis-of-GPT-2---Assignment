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
