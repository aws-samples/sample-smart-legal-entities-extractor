import { test, expect } from '@playwright/test';
import { authenticateUser, waitForJobCompletion, uploadContract } from './utils';
import { generateNarration } from './polly-narration';

test('Upload and extract contract workflow with narration', async ({ page }) => {
  console.log('🎬 Starting upload workflow scenario with narration...');

  // Start narration generation in parallel with test execution
  const narrationPromises = [
    generateNarration("Welcome to the Contract Data Extractor demo. Let's start by uploading a PDF contract."),
    generateNarration("First, we'll sign in to the application using our credentials."),
    generateNarration("Now we'll upload a contract PDF file for data extraction."),
    generateNarration("The system is now processing the contract using AI to extract key information."),
    generateNarration("Great! The extraction is complete. Let's examine the extracted contract data."),
    generateNarration("We can switch between Form View and JSON View to see the data in different formats.")
  ];

  // Authentication
  await Promise.all([
    authenticateUser(page),
    narrationPromises[1] // "First, we'll sign in..."
  ]);
  console.log('✓ Authentication complete');

  // Navigate to home page
  await page.goto('/');
  console.log('✓ Navigated to home page');

  // Upload contract
  console.log('📤 Uploading contract...');
  const jobId = await Promise.all([
    uploadContract(page, 'fixtures/contract_1_en.pdf'),
    narrationPromises[2] // "Now we'll upload..."
  ]).then(([result]) => result);

  // Wait for extraction to complete
  console.log('⏳ Waiting for extraction to complete...');
  await Promise.all([
    waitForJobCompletion(page, jobId, 'SUCCEEDED', 600000),
    narrationPromises[3] // "The system is processing..."
  ]);
  console.log('✓ Job completed');

  // Open completed job
  console.log('🖱️  Opening completed job...');
  await page.locator(`[data-testid="job-row-${jobId}"]`).click();
  await expect(page.locator('[data-testid="job-details"]')).toBeVisible();
  console.log('  ✓ Job details opened');

  // Demonstrate view switching with narration
  console.log('🔄 Demonstrating view switching...');
  await Promise.all([
    (async () => {
      await expect(page.locator('[data-testid="form-view"]')).toBeVisible();
      console.log('  ✓ Form View displayed');
      
      await page.locator('[data-testid="json-view-tab"]').click();
      await expect(page.locator('[data-testid="json-view"]')).toBeVisible();
      console.log('  ✓ Switched to JSON View');
      
      await page.locator('[data-testid="form-view-tab"]').click();
      await expect(page.locator('[data-testid="form-view"]')).toBeVisible();
      console.log('  ✓ Switched back to Form View');
    })(),
    narrationPromises[5] // "We can switch between views..."
  ]);

  // Wait for all narration to complete
  await Promise.all(narrationPromises);

  console.log('✅ Upload workflow scenario with narration complete!');
});

// Example with SSML and different voice
test('Upload workflow with SSML narration', async ({ page }) => {
  const ssmlText = `
    <speak>
      <prosody rate="medium" pitch="medium">
        Welcome to the <emphasis level="strong">Contract Data Extractor</emphasis> demo.
      </prosody>
      <break time="1s"/>
      Let's start by uploading a PDF contract.
    </speak>
  `;

  // Generate narration with SSML and different voice
  const narrationPromise = generateNarration(ssmlText, true, 'Matthew', false);

  // Run test steps...
  await authenticateUser(page);
  
  // Wait for narration to complete
  await narrationPromise;
  
  console.log('✅ SSML narration test complete!');
});
