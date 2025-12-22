/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { test, expect } from '@playwright/test';
import { authenticate } from './utils';

/**
 * Simple test to verify authentication utility works correctly.
 * This test authenticates and verifies we reach the authenticated home page.
 */
test('Authentication utility test', async ({ page }) => {
  console.log('🧪 Testing authentication utility...');

  // Authenticate using the utility function
  await authenticate(page);

  // Verify we're on the home page
  await expect(page).toHaveURL('/');
  console.log('  ✓ On home page');

  // Verify authenticated content is visible (refresh button or upload button)
  const refreshButton = page.locator('button:has(svg)').first();
  await expect(refreshButton).toBeVisible({ timeout: 5000 });
  console.log('  ✓ Authenticated page content visible');

  console.log('✅ Authentication utility test passed');
});
