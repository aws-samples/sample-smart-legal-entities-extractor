#!/bin/bash

echo "Installing git hooks..."

# Create hooks directory if it doesn't exist
mkdir -p .git/hooks

# Create pre-commit hook for license headers
cat > .git/hooks/pre-commit << 'EOF'
#!/bin/bash

# Pre-commit hook to ensure all files have license headers

echo "Checking license headers..."

docker run --rm -v ${PWD}:/src ghcr.io/google/addlicense \
    -f /src/license-header.txt \
    -check \
    -ignore '**/node_modules/**' \
    -ignore '**/.git/**' \
    -ignore '**/dist/**' \
    -ignore '**/build/**' \
    -ignore '**/.vite/**' \
    -ignore '**/coverage/**' \
    -ignore '**/pnpm-lock.yaml' \
    -ignore '**/.env' \
    -ignore '**/.env.local' \
    -ignore '**/video-demos/test-results/**' \
    -ignore '**/video-demos/videos/**' \
    -ignore '**/video-demos/.cache/**' \
    -ignore '**/video-demos/playwright-report/**' \
    /src 2>&1 | grep -v "WARNING: The requested image's platform"

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Some files are missing license headers!"
    echo "Running addlicense to fix..."
    
    docker run --rm -v ${PWD}:/src ghcr.io/google/addlicense \
        -f /src/license-header.txt \
        -v \
        -ignore '**/node_modules/**' \
        -ignore '**/.git/**' \
        -ignore '**/dist/**' \
        -ignore '**/build/**' \
        -ignore '**/.vite/**' \
        -ignore '**/coverage/**' \
        -ignore '**/pnpm-lock.yaml' \
        -ignore '**/.env' \
        -ignore '**/.env.local' \
        -ignore '**/video-demos/test-results/**' \
        -ignore '**/video-demos/videos/**' \
        -ignore '**/video-demos/.cache/**' \
        -ignore '**/video-demos/playwright-report/**' \
        /src 2>&1 | grep -v "WARNING: The requested image's platform"
    
    echo ""
    echo "✅ License headers added. Please review and stage the changes."
    echo "Run 'git add' for the modified files and commit again."
    exit 1
fi

echo "✅ All files have license headers"
exit 0
EOF

chmod +x .git/hooks/pre-commit

echo ""
echo "✅ Pre-commit hook installed (license headers)"
echo ""
echo "Git hooks installed successfully!"
