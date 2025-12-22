---
inclusion: always
---

# Git Commit Message Guidelines

This project follows Conventional Commits with a squash-and-fast-forward merge strategy.

## Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type (Required)

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Code style (formatting, missing semicolons, etc.)
- `refactor`: Code change that neither fixes a bug nor adds a feature
- `perf`: Performance improvement
- `test`: Adding or updating tests
- `chore`: Maintenance tasks (dependencies, build config, etc.)
- `ci`: CI/CD changes

### Scope (Optional)

Indicates what part of the codebase is affected:
- `backend`: Backend infrastructure/stack
- `lambda`: Lambda functions
- `extraction`: Extraction workflow container
- `cdk`: CDK constructs
- `api`: API Gateway related
- `cognito`: Authentication/authorization
- `s3`: S3 bucket configuration
- `stepfunctions`: Step Functions state machine

### Subject (Required)

- Short summary (50 characters or less)
- Use imperative mood: "add" not "added" or "adds"
- No period at the end
- Lowercase after the colon

### Body (Optional)

- Explain **what** and **why**, not how
- Wrap at 72 characters
- Separate from subject with a blank line

### Footer (Optional)

- Breaking changes: `BREAKING CHANGE: description`
- Issue references: `Closes #123` or `Fixes #456`

## Examples

### Feature Addition
```
feat(lambda): add job status tracking endpoint

Implements GET /jobs/{id}/status to track extraction job progress.
Uses DynamoDB streams for real-time status updates.

Closes #42
```

### Bug Fix
```
fix(extraction): handle missing S3 object gracefully

Previously threw unhandled exception when S3 object was deleted
during processing. Now returns 404 with appropriate error message.
```

### Documentation
```
docs: update README with deployment instructions

Adds step-by-step guide for deploying to AWS with CDK.
Includes prerequisites and troubleshooting section.
```

### Refactoring
```
refactor(backend): extract S3 bucket creation to construct

Moves S3 bucket logic from backend_stack to pace_s3 construct
for better reusability and separation of concerns.
```

### Chore
```
chore: migrate license from ASL to MIT-0

Updates all source files with new license headers and replaces
root LICENSE file per project requirements.
```

### Breaking Change
```
feat(api)!: change job response format to include metadata

BREAKING CHANGE: Job API responses now include a metadata object.
Clients must update to handle the new response structure.

Before: { "id": "123", "status": "complete" }
After: { "id": "123", "status": "complete", "metadata": {...} }
```

## Workflow

1. Work on feature branch with multiple commits (any format)
2. Before merging to main, squash all commits into one
3. Write a proper Conventional Commit message for the squashed commit
4. Fast-forward merge to main (no merge commits)

## When Suggesting Commit Messages

When the user completes work and asks about committing:
- Analyze the changes made
- Suggest a commit message following this format
- Include type, scope (if applicable), and clear subject
- Add body if changes are complex or need explanation
- Include footer if there are breaking changes or issue references
