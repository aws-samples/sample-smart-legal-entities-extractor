# Git Hooks

This directory contains modular git hooks for the project.

## Structure

- `pre-commit-*.sh` - Individual pre-commit hooks that run specific checks
- Each hook is independent and can be enabled/disabled by adding/removing the file

## Current Hooks

### pre-commit-license.sh
Checks that all files have proper license headers using `addlicense`.
- Runs on all files in the repository
- Automatically adds missing headers if found
- Requires Docker to run the addlicense container

### pre-commit-ruff.sh
Runs ruff formatting and linting on staged Python files.
- Only checks files that are staged for commit
- Automatically formats and fixes linting issues
- Requires `uv` and `ruff` to be installed

## Installation

Run the installation script from the project root:

```bash
./install-git-hooks.sh
```

This will:
1. Copy the main orchestrator (`pre-commit-hook.sh`) to `.git/hooks/pre-commit`
2. Copy all individual hooks to `.git/hooks/hooks/`
3. Make all hooks executable

## Adding New Hooks

To add a new pre-commit hook:

1. Create a new file in this directory: `hooks/pre-commit-<name>.sh`
2. Make it executable: `chmod +x hooks/pre-commit-<name>.sh`
3. Follow this template:

```bash
#!/bin/bash

# Pre-commit hook to <description>

echo "Running <name> checks..."

# Your check logic here

if [ $? -ne 0 ]; then
    echo "❌ <name> check failed!"
    exit 1
fi

echo "✅ <name> check passed"
exit 0
```

4. Run `./install-git-hooks.sh` to install the new hook

The orchestrator will automatically discover and run your new hook.

## Disabling Hooks

To temporarily disable a hook without removing it:

```bash
# Rename the hook to disable it
mv .git/hooks/hooks/pre-commit-ruff.sh .git/hooks/hooks/pre-commit-ruff.sh.disabled
```

To permanently disable a hook, remove it from this directory and reinstall:

```bash
rm hooks/pre-commit-<name>.sh
./install-git-hooks.sh
```

## Hook Execution Order

Hooks are executed in alphabetical order by filename. To control execution order, use numeric prefixes:

- `pre-commit-01-license.sh`
- `pre-commit-02-ruff.sh`
- `pre-commit-03-tests.sh`
