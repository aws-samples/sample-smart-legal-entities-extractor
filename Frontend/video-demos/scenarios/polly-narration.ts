import { PollyClient, SynthesizeSpeechCommand } from "@aws-sdk/client-polly";
import { createHash } from "crypto";
import { promises as fs } from "fs";
import { join } from "path";
import { test } from '@playwright/test';

interface NarrationOptions {
  text: string;
  isSSML?: boolean;
  voiceId?: string;
  isGenerative?: boolean;
  filename?: string;
}

export class PollyNarration {
  private client: PollyClient;
  private cacheDir: string;
  private outputDir: string;
  private narrationCounter: number = 0;

  constructor() {
    this.client = new PollyClient({ region: process.env.AWS_REGION || 'us-east-1' });
    this.cacheDir = join(process.cwd(), '.cache', 'polly');
    // Get the test output directory from Playwright
    this.outputDir = test.info().outputDir;
  }

  private getCacheKey(options: NarrationOptions): string {
    const { text, isSSML = false, voiceId = 'Camila', isGenerative = false } = options;
    const content = JSON.stringify({ text, isSSML, voiceId, isGenerative });
    return createHash('sha256').update(content).digest('hex');
  }

  private async ensureDirectories(): Promise<void> {
    try {
      await fs.mkdir(this.cacheDir, { recursive: true });
      await fs.mkdir(this.outputDir, { recursive: true });
    } catch (error) {
      // Directories might already exist
    }
  }

  private async getCachedAudio(cacheKey: string): Promise<Buffer | null> {
    try {
      const cachePath = join(this.cacheDir, `${cacheKey}.mp3`);
      return await fs.readFile(cachePath);
    } catch {
      return null;
    }
  }

  private async cacheAudio(cacheKey: string, audioData: Buffer): Promise<void> {
    try {
      await this.ensureDirectories();
      const cachePath = join(this.cacheDir, `${cacheKey}.mp3`);
      await fs.writeFile(cachePath, audioData);
    } catch (error) {
      console.warn(`Failed to cache audio: ${error}`);
    }
  }

  private async saveNamedAudio(audioData: Buffer, filename: string): Promise<void> {
    try {
      await this.ensureDirectories();
      const outputPath = join(this.outputDir, filename);
      await fs.writeFile(outputPath, audioData);
    } catch (error) {
      console.warn(`Failed to save named audio: ${error}`);
    }
  }

  private generateFilename(options: NarrationOptions): string {
    if (options.filename) {
      return options.filename.endsWith('.mp3') ? options.filename : `${options.filename}.mp3`;
    }
    
    // Auto-generate meaningful filename
    this.narrationCounter++;
    const prefix = String(this.narrationCounter).padStart(3, '0');
    const textPreview = options.text.slice(0, 30).replace(/[^a-zA-Z0-9\s]/g, '').replace(/\s+/g, '-');
    return `narration-${prefix}-${textPreview}.mp3`;
  }

  private async synthesizeWithRetry(options: NarrationOptions, maxRetries = 3): Promise<Buffer> {
    const { text, isSSML = false, voiceId = 'Camila', isGenerative = false } = options;
    
    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      try {
        const command = new SynthesizeSpeechCommand({
          Text: text,
          TextType: isSSML ? 'ssml' : 'text',
          VoiceId: voiceId,
          OutputFormat: 'mp3',
          Engine: isGenerative ? 'generative' : 'neural'
        });

        const response = await this.client.send(command);
        if (!response.AudioStream) {
          throw new Error('No audio stream received');
        }

        const chunks: Uint8Array[] = [];
        for await (const chunk of response.AudioStream) {
          chunks.push(chunk);
        }
        
        return Buffer.concat(chunks);
      } catch (error) {
        if (attempt === maxRetries) {
          throw error;
        }
        console.warn(`Polly attempt ${attempt} failed, retrying...`);
        await new Promise(resolve => setTimeout(resolve, 1000 * attempt));
      }
    }
    
    throw new Error('All retry attempts failed');
  }

  async generateNarration(options: NarrationOptions): Promise<Buffer | null> {
    try {
      const cacheKey = this.getCacheKey(options);
      
      // Check cache first
      let audioData = await this.getCachedAudio(cacheKey);
      
      if (!audioData) {
        // Generate new audio
        audioData = await this.synthesizeWithRetry(options);
        // Cache the result
        await this.cacheAudio(cacheKey, audioData);
      }

      // Save with meaningful filename
      const filename = this.generateFilename(options);
      await this.saveNamedAudio(audioData, filename);
      
      console.log(`🎙️  Generated: ${filename}`);
      
      return audioData;
    } catch (error) {
      console.warn(`Polly narration failed: ${error}`);
      return null;
    }
  }
}

// Convenience function for use in tests
export async function generateNarration(
  text: string,
  isSSML = false,
  voiceId = 'Camila',
  isGenerative = true,
  filename?: string
): Promise<Buffer | null> {
  const polly = new PollyNarration();
  return polly.generateNarration({ text, isSSML, voiceId, isGenerative, filename });
}
