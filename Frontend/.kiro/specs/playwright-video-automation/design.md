# Design Document: Playwright Video Automation

## Overview

This design document outlines the architecture and implementation approach for an automated video generation system that demonstrates the contract data extraction application's features. The system uses Playwright for browser automation and video recording, with a configuration-driven approach that allows easy creation of new demo scenarios without code changes.

The system will authenticate once before recording begins, then execute multiple scenarios sequentially, each producing a separate video file. Videos will showcase realistic user interactions with human-like timing, demonstrating the complete workflow from contract upload through data extraction and visualization.

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Video Automation System                  │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐      ┌──────────────┐      ┌───────────┐ │
│  │   Scenario   │─────▶│   Scenario   │─────▶│  Video    │ │
│  │   Config     │      │   Executor   │      │  Output   │ │
│  │   Loader     │      │              │      │           │ │
│  └──────────────┘      └──────────────┘      └───────────┘ │
│         │                      │                            │
│         │                      │                            │
│         ▼                      ▼                            │
│  ┌──────────────┐      ┌──────────────┐                    │
│  │  Fixtures    │      │  Playwright  │                    │
│  │  Manager     │      │   Browser    │                    │
│  └──────────────┘      └──────────────┘                    │
│                                │                            │
│                                ▼                            │
│                        ┌──────────────┐                    │
│                        │ Auth Manager │                    │
│                        └──────────────┘                    │
└─────────────────────────────────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │  Contract Extraction  │
                    │     Application       │
                    └───────────────────────┘
```

### Component Responsibilities

1. **Scenario Config Loader**: Parses YAML/JSON scenario definitions and validates configuration
2. **Scenario Executor**: Orchestrates scenario execution, manages recording lifecycle
3. **Auth Manager**: Handles authentication before recording starts, maintains session
4. **Fixtures Manager**: Resolves fixture paths, loads expected results
5. **Playwright Browser**: Controls browser automation, captures video
6. **Video Output**: Manages output directory, filename generation, metadata

### Directory Structure

```
video-demos/                   # Optional - not included in main build
├── scenarios/                 # Simple scenario scripts
│   ├── upload-workflow.ts
│   └── form-view-demo.ts
├── fixtures/                  # Sample contracts for demos
│   └── contracts/
│       └── sample-contract.pdf
├── videos/                    # Generated video outputs (gitignored)
├── playwright.config.ts       # Playwright configuration
├── package.json              # Separate dependencies
└── README.md                 # Setup and usage instructions
```

**Note**: The `video-demos/` directory is completely optional and separate from the main application. Users who clone the repo can ignore it entirely.

## Components and Interfaces

### Simplified Approach

Instead of complex configuration files and classes, we'll use simple TypeScript scripts:

**Example Scenario Script:**

```typescript
// scenarios/upload-workflow.ts
import { test } from '@playwright/test';
import { authenticate, waitForJobComplete } from './utils';

test('Upload and extract contract workflow', async ({ page, context }) => {
  // Authenticate before recording starts
  await authenticate(page);
  
  // Start recording is handled by Playwright config
  
  // Navigate to home
  await page.goto('/');
  await page.waitForTimeout(1000);
  
  // Upload contract
  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles('fixtures/contracts/sample-contract.pdf');
  await page.waitForTimeout(2000);
  
  // Wait for processing to complete
  await waitForJobComplete(page, 'Concluído', 120000);
  
  // Click on completed job
  await page.locator('[data-testid="job-row"]').first().click();
  await page.waitForTimeout(1000);
  
  // Switch to JSON view
  await page.locator('[data-testid="json-view-tab"]').click();
  await page.waitForTimeout(2000);
  
  // Scroll to show content
  await page.evaluate(() => window.scrollBy(0, 300));
  await page.waitForTimeout(1000);
});
```

**Simple Utility Functions:**

```typescript
// scenarios/utils.ts
import { Page } from '@playwright/test';

export async function authenticate(page: Page) {
  const username = process.env.TEST_USERNAME!;
  const password = process.env.TEST_PASSWORD!;
  
  await page.goto('/');
  
  // Handle Cognito login if not already authenticated
  const isLoginPage = await page.locator('input[name="username"]').isVisible();
  if (isLoginPage) {
    await page.fill('input[name="username"]', username);
    await page.fill('input[name="password"]', password);
    await page.click('button[type="submit"]');
    await page.waitForURL('/');
  }
}

export async function waitForJobComplete(
  page: Page, 
  status: string, 
  timeout: number
) {
  const startTime = Date.now();
  while (Date.now() - startTime < timeout) {
    const statusText = await page.locator('[data-testid="job-status"]').first().textContent();
    if (statusText?.includes(status)) {
      return;
    }
    await page.waitForTimeout(2000);
  }
  throw new Error(`Job did not complete within ${timeout}ms`);
}
```

## Data Models

### Scenario Configuration Model

The scenario configuration is the primary data model that drives the automation system. It defines:

- **Metadata**: Name, description for identification
- **Video Settings**: Resolution, frame rate, quality
- **Fixture References**: Contract PDF and expected results
- **Step Sequence**: Ordered list of actions to perform

### Execution Result Model

Captures the outcome of scenario execution:

- **Success Status**: Boolean indicating completion
- **Video Path**: Location of generated video file
- **Duration**: Total execution time
- **Error Details**: Exception information if failed
- **Screenshots**: Paths to captured screenshots

### Validation Model

Defines data validation checks:

- **Field Path**: Dot-notation path to data field (e.g., "company.name")
- **Assertions**: Existence, equality, length constraints
- **Expected Values**: Reference data from fixture JSON

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Since this is an optional development tool with manual testing only, we define these properties as design goals rather than automated test requirements:

### Property 1: Video file creation

*For any* scenario script that executes successfully, a video file should exist in the videos/ directory.

**Validates: Requirements 1.2**

### Property 2: Authentication before recording

*For any* scenario execution, authentication should complete before video recording starts, so videos show the authenticated application state.

**Validates: Requirements 5.1, 5.3**

## Error Handling

### Error Categories

1. **Configuration Errors**
   - Invalid YAML/JSON syntax
   - Missing required fields
   - Invalid action types
   - Malformed selectors

2. **Authentication Errors**
   - Invalid credentials
   - Network timeout
   - Cognito service unavailable
   - Session expiration

3. **Fixture Errors**
   - Missing PDF file
   - Missing expected results JSON
   - Invalid file format
   - File read permissions

4. **Execution Errors**
   - Element not found
   - Timeout waiting for status
   - Upload failure
   - Navigation failure

5. **Validation Errors**
   - Data mismatch with expected results
   - Missing required fields
   - Type mismatch

6. **Recording Errors**
   - Insufficient disk space
   - Video codec unavailable
   - Write permissions denied

### Error Handling Strategy

#### Configuration Errors
- **Detection**: During scenario loading phase
- **Response**: Log detailed error with line number, abort scenario
- **Recovery**: None - requires configuration fix

#### Authentication Errors
- **Detection**: During initialization phase, before recording
- **Response**: Log error details, retry up to 3 times with exponential backoff
- **Recovery**: If all retries fail, abort entire execution

#### Fixture Errors
- **Detection**: During scenario initialization
- **Response**: Log missing file path, skip scenario
- **Recovery**: Continue with next scenario

#### Execution Errors
- **Detection**: During step execution
- **Response**: Capture screenshot, log error with context, stop recording
- **Recovery**: Save partial video, continue with next scenario

#### Validation Errors
- **Detection**: During validation step
- **Response**: Log expected vs actual values, capture screenshot, abort recording
- **Recovery**: Mark scenario as failed, continue with next scenario

#### Recording Errors
- **Detection**: During video save operation
- **Response**: Log error, attempt to save to alternate location
- **Recovery**: If alternate save fails, log error and continue

### Error Reporting

All errors are logged to:
1. **Console**: Real-time feedback during execution
2. **Log File**: `tests/e2e/videos/execution-{timestamp}.log`
3. **Error Summary**: JSON file with all errors: `tests/e2e/videos/errors-{timestamp}.json`

Error log format:
```json
{
  "timestamp": "2025-12-17T10:30:00Z",
  "scenario": "upload-workflow",
  "step": 5,
  "action": "validate",
  "error": "ValidationError: Expected company.name to exist",
  "screenshot": "tests/e2e/videos/upload-workflow-error-1734433800.png",
  "context": {
    "selector": "[data-testid='company-name']",
    "expectedValue": "exists",
    "actualValue": null
  }
}
```

## Testing Strategy

Testing for this feature will be minimal and manual:

1. **Manual Verification**
   - Run video generation scripts manually
   - Verify videos are created successfully
   - Check video quality and content visually

2. **No Automated Tests**
   - This is an optional development tool, not production code
   - Manual testing is sufficient for demo video generation
   - Reduces complexity and maintenance burden

## Implementation Notes

### Playwright Configuration

Simple configuration for video recording:

```typescript
// video-demos/playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './scenarios',
  timeout: 180000, // 3 minutes per scenario
  use: {
    baseURL: 'http://localhost:5173',
    video: 'on',
    viewport: { width: 1920, height: 1080 },
    headless: false, // Show browser for better video quality
  },
});
```

### Running Video Generation

```bash
# From video-demos directory
cd video-demos

# Install dependencies (first time only)
pnpm install

# Start the main application in another terminal
cd ..
pnpm dev

# Run a specific scenario
pnpm playwright test upload-workflow.ts

# Videos are saved to video-demos/test-results/
```

### Adding New Scenarios

To create a new demo video:

1. Copy an existing scenario script
2. Modify the interactions to demonstrate your feature
3. Run the script with `pnpm playwright test your-scenario.ts`
4. Find the video in `test-results/`

## Dependencies

### Required Packages

```json
{
  "name": "video-demos",
  "private": true,
  "devDependencies": {
    "@playwright/test": "^1.40.0",
    "typescript": "^5.0.0"
  }
}
```

### Package Purposes

- **@playwright/test**: Browser automation and video recording (only dependency needed)
