/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { test, expect } from '@playwright/test';
import { generateNarration } from './polly-narration';
import { authenticate, waitForJobComplete } from './utils';

/**
 * Upload Workflow Scenario
 * 
 * Demonstrates the complete contract upload and extraction workflow:
 * 1. Authenticate (before recording starts)
 * 2. Navigate to home page
 * 3. Upload a PDF contract using inline dropzone
 * 4. Wait for job completion
 * 5. Click on completed job
 * 6. Switch between Form View and JSON View
 * 
 * Note: Language selection removed - contract type is now auto-detected by backend
 * 
 * Requirements: 3.1, 3.3, 3.4, 4.1
 */
test('Upload and extract contract workflow', async ({ page }) => {
  console.log('🎬 Starting upload workflow scenario...');

  // Step 1: Authenticate before recording starts
  // This ensures the video shows the authenticated application state
  await authenticate(page),
  console.log('✓ Authentication complete');
  
  // Add a 3 second delay after authentication before starting upload
  await Promise.all([
    page.waitForTimeout(3000),
    generateNarration("O primeiro passo é fazer o login usando seu usuário e senha."),
    generateNarration("The first step is to log in using your username and password.", false, 'Joanna', true),
  ]);

  // Step 2: Navigate to home page
  // Add a brief pause for smooth video pacing
//   await page.goto('/');
  await page.waitForTimeout(1500);
  console.log('✓ Navigated to home page');

  // Step 3: Upload PDF contract from fixtures
  console.log('📤 Uploading contract...');
  
  // Set up listener to capture the job ID from the API response
  const { captureJobIdFromUpload } = await import('./utils');
  const jobIdPromise = captureJobIdFromUpload(page);
  
  // Generate narration for the upload step
  await Promise.all([
    page.waitForTimeout(1000),
    generateNarration("Em seguida, vamos fazer o upload de um contrato. Neste cenário vamos fazer o teste com um contrato social, brasileiro."),
    generateNarration("Next, we will upload a contract. In this scenario we will test with a Brazilian incorporation contract.", false, 'Joanna', true),
  ]);

  // Find the inline file input in the header dropzone
  const fileInput = page.locator('[data-testid="file-upload-input"]');
  await fileInput.setInputFiles('fixtures/contracts/contract_1_pt_BR.pdf');
  console.log('  ✓ Contract file selected and upload started');

  // Wait for the job ID to be captured from the API response
  const jobId = await jobIdPromise;
  console.log(`  ✓ Job created with ID: ${jobId}`);

  // Add a pause to show the upload progress and completion
  await Promise.all([
    page.waitForTimeout(3000),
    generateNarration("Após submeter o contrato, o processo de extração é iniciado"),
    generateNarration("After submitting the contract, the extraction process begins", false, 'Joanna', true),
  ]);

  // Step 4: Wait for job completion
  // Note: We'll poll in the background without showing it in the video
  // The video will show a smooth transition from upload to completed results
  console.log('⏳ Waiting for extraction to complete...');
  await Promise.all([
    waitForJobComplete(page, jobId, 'SUCCEEDED', 600000),
    generateNarration("O processo de extração utiliza uma técnica que alia LLMs e Grafos de Conhecimento. Uma ontologia que representa as entidades e os relacionamentos entre elas é utilizada em conjunto com agentes de IA generativa para identificar e extrair informações de forma inteligente e eficiente dos contratos."),
    generateNarration("The extraction process uses a technique that combines LLMs and Knowledge Graphs. An ontology that represents entities and their relationships is used together with generative AI agents to intelligently and efficiently identify and extract information from contracts.", false, 'Joanna', true),
  ]); // 10 minute timeout for processing
  console.log('✓ Job completed');

  // Use the refresh button to show the completed job (smoother than page reload)
  const refreshButton = page.locator('[data-testid="refresh-jobs-button"]');
  await refreshButton.click();
  console.log('  ✓ Refreshed jobs list');
  
  // Wait for the refresh to complete and show the updated status
  await page.waitForTimeout(2000);
  
  // Add a 3 second pause to show the completed job in the list
  await Promise.all([
    page.waitForTimeout(3000),
    generateNarration("Uma vez completo o processo de extração, podemos investigar os resultados clicando no nome do arquivo."),
    generateNarration("Once the extraction process is complete, we can investigate the results by clicking on the file name.", false, 'Joanna', true)
  ]);

  // Step 5: Click on completed job
  console.log('🖱️  Opening completed job...');
  
  // Click on the filename link to view job details
  const jobLink = page.locator(`a[href="/jobs/${jobId}"]`).first();
  await jobLink.click();
  console.log('  ✓ Job details opened');

  // Wait for the results page to load
  await page.waitForTimeout(2000);

  // Add a 3 second pause after page load before switching views
  await Promise.all([
    page.waitForTimeout(3000),
    generateNarration("A página de detalhes da extração exibe as entidades extraídas, com uma visualização amigável em forma de formulário."),
    generateNarration("The extraction details page displays the extracted entities with a user-friendly form view.", false, 'Joanna', true),
    generateNarration("E também uma forma de visualização do arquivo json, que pode ser usada para integração com sistemas internos do cliente."),
    generateNarration("And also a JSON file view, which can be used for integration with the client's internal systems.", false, 'Joanna', true)
  ]);

  // Step 6: Switch between Form View and JSON View
  console.log('🔄 Demonstrating view switching...');

  // Find the view toggle buttons
  const formViewButton = page.locator('button:has-text("Form View")').first();
  const jsonViewButton = page.locator('button:has-text("JSON View")').first();

  // Verify Form View button is visible
  await expect(formViewButton).toBeVisible();
  console.log('  ✓ Form View displayed');

  // Add a pause to show the form view content
  await page.waitForTimeout(2000);

  // Scroll down to show more form content
  await page.evaluate(() => window.scrollBy(0, 300));
  await page.waitForTimeout(1500);

  // Switch to JSON View
  await jsonViewButton.click();
  console.log('  ✓ Switched to JSON View');

  // Wait to show the JSON content
  await page.waitForTimeout(2000);

  // Scroll to show JSON content
  await page.evaluate(() => window.scrollBy(0, 300));
  await page.waitForTimeout(1500);

  // Switch back to Form View
  await formViewButton.click();
  console.log('  ✓ Switched back to Form View');

  // Final pause to show the form view again
  await page.waitForTimeout(2000);

  console.log('✅ Upload workflow scenario complete!');
});
