#!/bin/bash

# Pre-commit hook to run ruff formatting and linting on staged Python files

echo "Running ruff checks on staged Python files..."

# Get list of staged Python files
STAGED_PY_FILES=$(git diff --cached --name-only --diff-filter=ACM | grep '\.py$' || true)

if [ -z "$STAGED_PY_FILES" ]; then
    echo "No staged Python files to check"
    exit 0
fi

echo "Checking files:"
echo "$STAGED_PY_FILES" | sed 's/^/  - /'
echo ""

# Run ruff format check
echo "Running ruff format..."
if ! uv run ruff format --check $STAGED_PY_FILES 2>&1 | grep -v "warning: The top-level linter settings"; then
    echo ""
    echo "❌ Ruff formatting issues found!"
    echo "Running ruff format to fix..."
    uv run ruff format $STAGED_PY_FILES 2>&1 | grep -v "warning: The top-level linter settings"
    echo ""
    echo "✅ Files formatted. Please review and stage the changes."
    echo "Run 'git add' for the modified files and commit again."
    exit 1
fi

# Run ruff linting
echo "Running ruff check..."
if ! uv run ruff check --fix $STAGED_PY_FILES 2>&1 | grep -v "warning: The top-level linter settings"; then
    echo ""
    echo "❌ Ruff linting issues found and fixed!"
    echo "Please review and stage the changes."
    echo "Run 'git add' for the modified files and commit again."
    exit 1
fi

echo "✅ All Python files pass ruff checks"
exit 0
