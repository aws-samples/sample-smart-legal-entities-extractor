# Implementation Plan

- [x] 1. Set up video-demos directory structure
  - Create `video-demos/` directory at project root
  - Create subdirectories: `scenarios/`, `fixtures/contracts/`, `test-results/`
  - Add `.gitignore` to exclude `test-results/` and `node_modules/`
  - _Requirements: 9.1_

- [x] 2. Initialize Playwright project
  - Create `video-demos/package.json` with Playwright dependency
  - Create `video-demos/playwright.config.ts` with video recording configuration
  - Configure viewport size (1920x1080), video mode, and base URL
  - _Requirements: 1.1, 1.2_

- [x] 3. Create authentication utility
  - Implement `scenarios/utils.ts` with `authenticate()` function
  - Handle Cognito login flow with username/password from environment variables
  - Check if already authenticated to skip login when possible
  - _Requirements: 5.1, 5.2, 5.3_

- [x] 4. Create job status polling utility
  - Add `waitForJobComplete()` function to `scenarios/utils.ts`
  - Poll job status table until specified status appears
  - Include timeout handling and error reporting
  - _Requirements: 3.2_

- [x] 5. Implement upload workflow scenario
  - Create `scenarios/upload-workflow.ts` with complete workflow
  - Authenticate before recording starts
  - Navigate to home page
  - Upload PDF contract from fixtures
  - Wait for job completion
  - Click on completed job
  - Switch between Form View and JSON View
  - Add appropriate waits for smooth video pacing
  - _Requirements: 3.1, 3.3, 3.4, 4.1_

- [x] 6. Add sample contract fixture
  - Copy a sample PDF contract to `fixtures/contracts/`
  - Ensure file is small enough for version control or document in README
  - _Requirements: 9.1, 9.2_

- [x] 7. Create comprehensive README
  - Document purpose and optional nature of video-demos
  - Include setup instructions (install dependencies, start app)
  - Explain how to run scenarios and find generated videos
  - Provide instructions for adding new scenarios
  - Include environment variable requirements (TEST_USERNAME, TEST_PASSWORD)
  - Add troubleshooting section
  - _Requirements: 8.4_

- [x] 8. Add video-demos to root .gitignore
  - Ensure `video-demos/test-results/` is ignored
  - Ensure `video-demos/node_modules/` is ignored
  - Keep scenario scripts and fixtures in version control
  - _Requirements: 9.5_

- [x] 9. Create example .env.video-demos file
  - Document required environment variables
  - Provide template for TEST_USERNAME and TEST_PASSWORD
  - Include instructions for obtaining test credentials
  - _Requirements: 5.1_

- [ ] 10. Test video generation end-to-end
  - Install dependencies in video-demos directory
  - Start main application
  - Run upload workflow scenario
  - Verify video is created in test-results
  - Check video quality and content
  - _Requirements: 1.2, 1.3_
