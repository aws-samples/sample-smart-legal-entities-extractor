---
inclusion: manual
---

# Video Demos Development Workflow

When working on video-demos tasks (Playwright video automation feature):

## Development Notes Management

**ALWAYS** read and update `video-demos/DEV_NOTES.md` during development:

1. **Before starting a task**: Read DEV_NOTES.md to understand:
   - Previous implementation decisions
   - Discovered selectors and timing values
   - Common issues and solutions
   - Application structure and authentication flow

2. **During implementation**: Document:
   - New selectors discovered through browser inspection
   - Timing values that work well for video recording
   - Any quirks or unexpected behavior
   - Workarounds for issues encountered

3. **After completing a task**: Update DEV_NOTES.md with:
   - Key findings and implementation details
   - Important notes for subsequent tasks
   - New selectors or patterns discovered
   - Any changes to the approach or architecture

## Why This Matters

The video-demos feature is being developed incrementally. Each task builds on previous work, so maintaining accurate development notes:
- Prevents rediscovering the same information
- Ensures consistent selector usage across scenarios
- Captures timing values that produce smooth videos
- Documents the authentication flow and application structure
- Helps troubleshoot issues quickly

## Example Updates

When you discover a new selector:
```markdown
### Selectors Reference
'[data-testid="json-view-tab"]'  // JSON view tab button
'[data-testid="form-view-tab"]'  // Form view tab button
```

When you find a good timing value:
```markdown
### Timing Considerations
- After clicking job row: Wait 1000ms for details page to load
- After switching views: Wait 2000ms for content to render
```

When you encounter an issue:
```markdown
### Common Issues & Solutions
**Issue**: JSON view doesn't load
**Solution**: Wait for the job details API call to complete before switching views
```

## Workflow Summary

```
Read DEV_NOTES.md → Implement Task → Update DEV_NOTES.md → Mark Task Complete
```

This ensures knowledge is preserved and shared across all video-demos tasks.
