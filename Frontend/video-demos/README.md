# Video Demos

Automated video generation tools for creating demonstration videos of the contract extraction application using Playwright. **This is completely optional** - you can safely ignore this directory if you don't need to generate demo videos.

## Quick Start

```bash
# 1. Install dependencies
cd video-demos
pnpm install

# 2. Configure credentials
cp .env.example .env
# Edit .env with your TEST_USERNAME and TEST_PASSWORD

# 3. Start main app (in separate terminal)
cd .. && pnpm dev

# 4. Run scenarios
pnpm playwright test

# 5. Convert videos to MP4/GIF (requires Docker)
pnpm run convert
```

## Purpose

Uses Playwright to automate browser interactions and record videos showcasing application features. Useful for:
- Product demonstrations
- Tutorial videos
- Regression test scenarios
- Feature showcases

## Prerequisites

- Node.js and pnpm
- Test credentials for authentication
- Main application running on `http://localhost:5173`
- Docker (for video conversion)

## Environment Setup

Create `.env` file with test credentials:

```env
TEST_USERNAME=your-test-username
TEST_PASSWORD=your-test-password
```

These credentials authenticate before recording starts - videos show the authenticated state without the login process.

## Running Scenarios

```bash
# All scenarios
pnpm playwright test

# Specific scenario
pnpm playwright test upload-workflow

# Interactive UI mode
pnpm playwright test --ui
```

## Video Output

Videos are saved to `test-results/` in WebM format:
```
test-results/upload-workflow-Upload-and-extract-contract-workflow-chromium/video.webm
```

**Note**: Videos include the full workflow including polling periods. For production demos, you may want to edit the videos to speed up or skip the waiting sections.

## Video Conversion

Convert WebM videos to MP4 (broad compatibility) and GIF (README embedding):

```bash
# Convert all videos
pnpm run convert

# MP4 only (skip GIF)
pnpm run convert:no-gif

# Custom GIF settings
pnpm tsx scripts/convert-videos.ts --gif-width 600 --gif-fps 15
```

**Requirements**: Docker must be installed and running. Uses `linuxserver/ffmpeg` image (auto-pulled on first use).

**Output**: Saved to `videos/` directory
- MP4: ~2.6 MB (H.264 codec)
- GIF: ~24 MB (800px wide, 10 fps)

## Embedding Videos

### GIF Preview with MP4 Link (Recommended)
```markdown
[![Demo](videos/demo.gif)](videos/demo.mp4)
*Click to view full-quality video*
```

### HTML Video Tag
```html
<video width="800" controls>
  <source src="videos/demo.mp4" type="video/mp4">
</video>
```

### Direct GIF
```markdown
![Demo](videos/demo.gif)
```

## Available Scenarios

### upload-workflow.spec.ts
Complete contract upload and extraction workflow:
1. Navigate to home page
2. Upload PDF contract
3. Wait for job completion
4. View extraction results
5. Switch between Form View and JSON View

## Creating New Scenarios

```typescript
// scenarios/my-demo.spec.ts
import { test } from '@playwright/test';
import { authenticate, waitForJobComplete } from './utils';

test('My feature demo', async ({ page }) => {
  await authenticate(page);
  await page.goto('/');
  await page.waitForTimeout(1000);
  
  // Your interactions here
  await page.click('[data-testid="button"]');
  await page.waitForTimeout(2000);
});
```

**Tips**:
- Use `authenticate(page)` before recording
- Add 1-2 second pauses between actions
- Use `waitForJobComplete()` for async operations
- Add realistic timing for smooth videos

## Configuration

`playwright.config.ts` settings:
- Video: Always on
- Resolution: 1920x1080 (Full HD)
- Headless: false (better quality)
- Timeout: 15 minutes per scenario

## Troubleshooting

### Connection refused
**Solution**: Start dev server: `cd .. && pnpm dev`

### Authentication failed
**Solution**: Check `.env` file has correct `TEST_USERNAME` and `TEST_PASSWORD`

### Job timeout
**Solution**: Increase timeout: `waitForJobComplete(page, 'SUCCEEDED', 300000)`

### Element not found
**Solution**: Run with UI mode to debug: `pnpm playwright test --ui`

### Choppy videos
**Solution**: Close other apps, ensure `headless: false`, reduce viewport size

### Browser not found
**Solution**: Install browsers: `pnpm playwright install`

### Docker not found (conversion)
**Solution**: Install Docker Desktop from https://docs.docker.com/desktop/

## Project Structure

```
video-demos/
├── scenarios/              # Test scripts
│   ├── upload-workflow.spec.ts
│   └── utils.ts           # Shared utilities (auth, polling)
├── scripts/               # Video conversion scripts
│   └── convert-videos.ts
├── fixtures/              # Sample data
│   └── contracts/         # PDF contracts
├── test-results/          # Generated videos (gitignored)
├── videos/                # Converted MP4/GIF (gitignored)
├── playwright.config.ts   # Configuration
├── .env                   # Credentials (gitignored)
└── .env.example           # Template
```

## Technical Notes

### Language-Independent Testing
Uses `data-status` attributes instead of translated text for reliable testing:
```typescript
// Polls for data-status="SUCCEEDED" instead of "Concluído" or "Complete"
await waitForJobComplete(page, 'SUCCEEDED', 120000);
```

Status values: `RUNNING`, `SUCCEEDED`, `FAILED`, `TIMED_OUT`, `ABORTED`

### Docker-Based FFmpeg
All video processing uses Docker for consistency across platforms:
- No local FFmpeg installation required
- Same codecs and versions everywhere
- Isolated from host system

### Video Optimization
- MP4: H.264 codec, CRF 23, AAC audio, faststart flag
- GIF: Palette-based encoding, Lanczos scaling, optimized for web
- Polling: 30-second intervals to reduce video length

## Resources

- Playwright docs: https://playwright.dev
- FFmpeg docs: https://ffmpeg.org/documentation.html
- Docker install: https://docs.docker.com/desktop/
