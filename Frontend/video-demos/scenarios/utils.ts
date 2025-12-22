/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { Page } from '@playwright/test';

/**
 * Authenticates the user with Cognito credentials before video recording starts.
 * Checks if already authenticated to skip login when possible.
 * 
 * @param page - Playwright page object
 * @throws Error if TEST_USERNAME or TEST_PASSWORD environment variables are not set
 * @throws Error if authentication fails
 */
export async function authenticate(page: Page): Promise<void> {
  const username = process.env.TEST_USERNAME;
  const password = process.env.TEST_PASSWORD;

  if (!username || !password) {
    throw new Error(
      'TEST_USERNAME and TEST_PASSWORD environment variables must be set. ' +
      'Please create a .env file in the video-demos directory with these credentials.'
    );
  }

  console.log('🔐 Checking authentication status...');

  // Navigate to the home page
  await page.goto('/');

  // Wait a moment for the page to load and determine auth state
  await page.waitForTimeout(2000);

  // Check if we're already authenticated by looking for the authenticated app content
  // If we see the Authenticator component (login form), we need to authenticate
  const isLoginPage = await page.locator('input[name="username"]').isVisible({ timeout: 5000 }).catch(() => false);

  if (!isLoginPage) {
    console.log('✅ Already authenticated, skipping login');
    return;
  }

  console.log('🔑 Logging in with Cognito credentials...');

  try {
    // Wait for the login form to be fully loaded
    await page.waitForSelector('input[name="username"]', { timeout: 10000 });
    
    // Fill in the username field
    await page.fill('input[name="username"]', username);
    console.log('  ✓ Username entered');

    // Small delay for natural interaction
    await page.waitForTimeout(500);

    // Fill in the password field
    await page.fill('input[name="password"]', password);
    console.log('  ✓ Password entered');

    // Small delay before clicking submit
    await page.waitForTimeout(500);

    // Click the sign in button
    await page.click('button[type="submit"]');
    console.log('  ✓ Sign in button clicked');

    // Wait for the login form to disappear (authentication in progress)
    await page.waitForSelector('input[name="username"]', { state: 'hidden', timeout: 30000 });
    console.log('  ✓ Login form dismissed');

    // Wait for authenticated content to appear
    // Look for the jobs table or upload button which only appear when authenticated
    await page.waitForSelector('table, button:has-text("Send contract"), button:has-text("Enviar contrato")', { 
      timeout: 10000,
      state: 'visible'
    });
    console.log('  ✓ Authenticated content loaded');

    console.log('✅ Authentication successful');
  } catch (error) {
    console.error('❌ Authentication failed:', error);
    
    // Capture a screenshot for debugging
    await page.screenshot({ 
      path: `video-demos/test-results/auth-error-${Date.now()}.png`,
      fullPage: true 
    });
    
    throw new Error(
      `Authentication failed: ${error instanceof Error ? error.message : String(error)}. ` +
      'Please check your TEST_USERNAME and TEST_PASSWORD credentials.'
    );
  }
}

/**
 * Extracts the job ID from the upload response by intercepting the API call.
 * This should be called BEFORE triggering the upload.
 * 
 * @param page - Playwright page object
 * @returns Promise that resolves with the job ID when the createJob API call completes
 */
export async function captureJobIdFromUpload(page: Page): Promise<Promise<string>> {
  return new Promise((resolve) => {
    page.on('response', async (response) => {
      const url = response.url();
      // Listen for the POST /jobs API call
      if (url.includes('/jobs') && response.request().method() === 'POST') {
        try {
          const responseBody = await response.json();
          if (responseBody && responseBody.id) {
            console.log(`  ✓ Captured job ID from API: ${responseBody.id}`);
            resolve(responseBody.id);
          }
        } catch (e) {
          // Response might not be JSON or might not have an ID
          console.log('  Could not extract job ID from response');
        }
      }
    });
  });
}

/**
 * Waits for a specific job (by ID) to reach a specific status.
 * Uses data-job-id and data-status attributes for reliable, language-independent tracking.
 * 
 * @param page - Playwright page object
 * @param jobId - The unique job ID to track
 * @param status - The status to wait for (e.g., 'SUCCEEDED', 'FAILED', 'RUNNING')
 * @param timeout - Maximum time to wait in milliseconds (default: 360000ms = 6 minutes)
 * @throws Error if the job does not reach the expected status within the timeout
 */
export async function waitForJobComplete(
  page: Page,
  jobId: string,
  status: string,
  timeout: number = 360000
): Promise<void> {
  console.log(`⏳ Waiting for job ${jobId} to reach status: "${status}" (timeout: ${timeout}ms)...`);
  
  const startTime = Date.now();
  const pollInterval = 30000; // Check every 30 seconds

  while (Date.now() - startTime < timeout) {
    try {
      // Click the refresh button to update the job list
      const refreshButton = page.locator('[data-testid="refresh-jobs-button"]');
      const refreshExists = await refreshButton.isVisible({ timeout: 1000 }).catch(() => false);
      
      if (refreshExists) {
        console.log('  🔄 Clicking refresh button to update job list...');
        await refreshButton.click();
        console.log('  ✓ Refresh button clicked, waiting for update...');
        await page.waitForTimeout(3000); // Wait for the refresh to complete and animation to finish
      } else {
        console.log('  ⚠️  Refresh button not found, skipping refresh');
      }
      
      // Look for the specific job's status badge using both data-job-id and data-status
      const jobBadge = page.locator(`[data-testid="job-status"][data-job-id="${jobId}"]`);
      const badgeExists = await jobBadge.isVisible({ timeout: 2000 }).catch(() => false);
      
      if (badgeExists) {
        const currentStatus = await jobBadge.getAttribute('data-status');
        const displayText = await jobBadge.textContent();
        
        if (currentStatus === status) {
          console.log(`✅ Job ${jobId} reached status: "${status}" (displayed as: "${displayText?.trim()}")`);
          return;
        }
        
        console.log(`  Job ${jobId} current status: "${currentStatus}" (displayed as: "${displayText?.trim()}"), waiting for "${status}"...`);
      } else {
        console.log(`  Job ${jobId} not visible yet, continuing to poll...`);
      }
    } catch (error) {
      // Element might not be visible yet, continue polling
      console.log(`  Job ${jobId} status not visible yet, continuing to poll... Error: ${error}`);
    }

    // Wait before next poll
    await page.waitForTimeout(pollInterval);
  }

  // Timeout reached
  const elapsedTime = Date.now() - startTime;
  console.error(`❌ Timeout: Job ${jobId} did not reach status "${status}" after ${elapsedTime}ms`);
  
  // Capture a screenshot for debugging
  await page.screenshot({ 
    path: `video-demos/test-results/job-timeout-${Date.now()}.png`,
    fullPage: true 
  });
  
  throw new Error(
    `Job ${jobId} did not complete within ${timeout}ms. Expected status: "${status}". ` +
    'Check the screenshot in test-results for the current state.'
  );
}
