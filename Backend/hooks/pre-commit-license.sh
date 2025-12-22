#!/bin/bash

# Pre-commit hook to ensure all files have license headers

echo "Checking license headers..."

# Run addlicense in check mode on staged files
# Ignore common directories that shouldn't have license headers
docker run --rm -v ${PWD}:/src ghcr.io/google/addlicense \
    -f /src/license-header.txt \
    -check \
    -ignore '**/.venv/**' \
    -ignore '**/cdk.out/**' \
    -ignore '**/__pycache__/**' \
    -ignore '**/.pytest_cache/**' \
    -ignore '**/*.egg-info/**' \
    -ignore '**/node_modules/**' \
    -ignore '**/.git/**' \
    -ignore '**/uv.lock' \
    /src 2>&1 | grep -v "WARNING: The requested image's platform"

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Some files are missing license headers!"
    echo "Running addlicense to fix..."
    
    docker run --rm -v ${PWD}:/src ghcr.io/google/addlicense \
        -f /src/license-header.txt \
        -v \
        -ignore '**/.venv/**' \
        -ignore '**/cdk.out/**' \
        -ignore '**/__pycache__/**' \
        -ignore '**/.pytest_cache/**' \
        -ignore '**/*.egg-info/**' \
        -ignore '**/node_modules/**' \
        -ignore '**/.git/**' \
        -ignore '**/uv.lock' \
        /src 2>&1 | grep -v "WARNING: The requested image's platform"
    
    echo ""
    echo "✅ License headers added. Please review and stage the changes."
    echo "Run 'git add' for the modified files and commit again."
    exit 1
fi

echo "✅ All files have license headers"
exit 0
