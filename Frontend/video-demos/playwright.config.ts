import { defineConfig, devices } from '@playwright/test';
import * as dotenv from 'dotenv';

// Load environment variables from .env file
dotenv.config();

// Generate timestamp for unique test run directories
const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, -5); // YYYY-MM-DDTHH-MM-SS

/**
 * Playwright configuration for video demo generation
 * 
 * This configuration is optimized for creating high-quality demo videos
 * that showcase the contract extraction application's features.
 */
export default defineConfig({
  testDir: './scenarios',
  
  // 15 minutes per scenario - allows time for upload and processing
  timeout: 900000,
  
  // Expect assertions timeout
  expect: {
    timeout: 10000,
  },
  
  // Run tests sequentially to avoid resource conflicts
  fullyParallel: false,
  workers: 1,
  
  // Fail the build on CI if you accidentally left test.only in the source code
  forbidOnly: !!process.env.CI,
  
  // Retry on CI only
  retries: process.env.CI ? 2 : 0,
  
  // Reporter to use
  reporter: 'html',
  
  // Shared settings for all projects
  use: {
    // Base URL for the application
    baseURL: 'http://localhost:5173',
    
    // Always record video for demo purposes
    video: 'on',
    
    // High resolution viewport for professional-looking demos
    viewport: { width: 1920, height: 1080 },
    
    // Run in headed mode to show browser interactions
    headless: false,
    
    // Collect trace for debugging if needed
    trace: 'on-first-retry',
    
    // Screenshot on failure
    screenshot: 'only-on-failure',
    
    // Action timeout
    actionTimeout: 15000,
    
    // Navigation timeout
    navigationTimeout: 30000,
  },
  
  // Configure projects for different browsers if needed
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  
  // Output directory with timestamp subfolder to prevent overwrites
  outputDir: `test-results/${timestamp}/`,
});
