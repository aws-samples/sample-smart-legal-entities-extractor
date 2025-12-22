#!/bin/bash

# Install git hooks for the project

echo "Installing git hooks..."
echo ""

# Install pre-commit hook orchestrator
if [ -f "pre-commit-hook.sh" ]; then
    cp pre-commit-hook.sh .git/hooks/pre-commit
    chmod +x .git/hooks/pre-commit
    echo "✅ Pre-commit hook orchestrator installed"
else
    echo "⚠️  pre-commit-hook.sh not found, skipping"
    exit 1
fi

# Copy hooks directory to .git/hooks/
if [ -d "hooks" ]; then
    mkdir -p .git/hooks/hooks
    cp hooks/pre-commit-*.sh .git/hooks/hooks/
    chmod +x .git/hooks/hooks/pre-commit-*.sh
    
    HOOK_COUNT=$(ls -1 hooks/pre-commit-*.sh 2>/dev/null | wc -l | tr -d ' ')
    echo "✅ Copied $HOOK_COUNT individual pre-commit hooks"
    echo ""
    echo "Individual hooks:"
    for hook in hooks/pre-commit-*.sh; do
        if [ -f "$hook" ]; then
            HOOK_NAME=$(basename "$hook" .sh | sed 's/pre-commit-//')
            echo "  - $HOOK_NAME"
        fi
    done
else
    echo "⚠️  hooks/ directory not found, skipping individual hooks"
fi

# Future hooks can be added here, for example:
# if [ -f "pre-push-hook.sh" ]; then
#     cp pre-push-hook.sh .git/hooks/pre-push
#     chmod +x .git/hooks/pre-push
#     echo "✅ Pre-push hook installed"
# fi

echo ""
echo "✅ Git hooks installed successfully!"
