#!/bin/bash
set -e

echo "=== Testing Network Forensic Task ==="

# Run the Python tests first
cd /app/tests
if python3 test_outputs.py 2>&1; then
    echo "✓ Python tests passed"
    
    # Check if key files exist (but don't require ALL files for basic validation)
    # This allows some flexibility while still verifying core functionality
    
    KEY_FILES=(
        "/app/output/root_cause.json"
        "/app/output/fix_applied.txt"
    )
    
    key_files_missing=0
    for file in "${KEY_FILES[@]}"; do
        if [ ! -f "$file" ]; then
            echo "Missing key file: $file"
            key_files_missing=$((key_files_missing + 1))
        fi
    done
    
    if [ $key_files_missing -eq 0 ]; then
        echo "✓ All key output files created"
        echo "1.0" > /logs/verifier/reward.txt
        exit 0
    else
        echo "✗ Missing $key_files_missing key files"
        echo "0.0" > /logs/verifier/reward.txt
        exit 1
    fi
else
    echo "✗ Python tests failed"
    echo "0.0" > /logs/verifier/reward.txt
    exit 1
fi
