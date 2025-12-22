#!/bin/bash

# Main pre-commit hook orchestrator
# Runs all individual pre-commit hooks in the hooks/ directory

echo "Running pre-commit checks..."
echo ""

# Exit on first error
set -e

HOOKS_DIR="$(dirname "$0")/hooks"
HOOK_COUNT=0
FAILED_HOOKS=()

# Run each pre-commit hook
for hook in "$HOOKS_DIR"/pre-commit-*.sh; do
    if [ -f "$hook" ]; then
        HOOK_COUNT=$((HOOK_COUNT + 1))
        HOOK_NAME=$(basename "$hook" .sh)
        
        echo "[$HOOK_COUNT] Running $HOOK_NAME..."
        echo ""
        
        if ! bash "$hook"; then
            FAILED_HOOKS+=("$HOOK_NAME")
            echo ""
            echo "❌ $HOOK_NAME failed!"
            exit 1
        fi
        
        echo ""
    fi
done

if [ $HOOK_COUNT -eq 0 ]; then
    echo "⚠️  No pre-commit hooks found in $HOOKS_DIR"
    exit 0
fi

echo "✅ All $HOOK_COUNT pre-commit checks passed!"
exit 0
