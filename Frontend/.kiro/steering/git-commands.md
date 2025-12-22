# Git Command Best Practices

When running git commands, always include the `--no-pager` flag to prevent the pager from interfering with command output.

## Rule

**ALWAYS** add `--no-pager` to git commands that display output.

## Examples

Good:
```bash
git --no-pager status
git --no-pager log
git --no-pager diff
git --no-pager show
git --no-pager branch
```

Bad:
```bash
git status
git log
git diff
git show
git branch
```

## Why

The git pager can cause issues in automated scripts and IDE integrations by:
- Blocking command execution waiting for user input
- Interfering with output parsing
- Creating unnecessary interactive sessions

## Note

Commands that don't display output (like `git add`, `git commit`, `git push`) don't need `--no-pager`.
