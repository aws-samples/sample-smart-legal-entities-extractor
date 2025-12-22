# AWS CLI Best Practices

When running AWS CLI commands, always include the `--no-cli-pager` flag to prevent the pager from interfering with command output.

## Rule

**ALWAYS** add `--no-cli-pager` to AWS CLI commands.

## Examples

Good:
```bash
aws cloudformation list-stacks --no-cli-pager
aws s3 ls --no-cli-pager
aws ec2 describe-instances --no-cli-pager
```

Bad:
```bash
aws cloudformation list-stacks
aws s3 ls
aws ec2 describe-instances
```

## Why

The AWS CLI pager can cause issues in automated scripts and IDE integrations by:
- Blocking command execution waiting for user input
- Interfering with output parsing
- Creating unnecessary interactive sessions
