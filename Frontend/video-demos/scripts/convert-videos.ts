/**
 * Licensed under the MIT License. See the LICENSE accompanying this file
 * for the specific language governing permissions and limitations under
 * the License.
 */

import { execSync } from 'child_process';
import { existsSync, mkdirSync, readdirSync, statSync } from 'fs';
import { join, basename, dirname, resolve } from 'path';

/**
 * Video Conversion Utility
 * 
 * Converts Playwright-generated WebM videos to:
 * 1. MP4 format with H.264 codec for broad compatibility
 * 2. Animated GIF format for README embedding (optional)
 * 
 * Uses FFmpeg via Docker container if FFmpeg is not installed locally.
 * 
 * Requirements: 10.1, 10.2, 10.3, 10.4, 10.5
 */

interface ConversionOptions {
  inputDir: string;
  outputDir: string;
  generateGif: boolean;
  gifWidth: number;
  gifFps: number;
}

const DEFAULT_OPTIONS: ConversionOptions = {
  inputDir: 'test-results',
  outputDir: 'videos',
  generateGif: true,
  gifWidth: 800, // Optimized width for README embedding
  gifFps: 10, // Lower FPS for smaller file size
};

/**
 * Check if Docker is available and running
 */
function isDockerAvailable(): boolean {
  try {
    execSync('docker info', { stdio: 'ignore' });
    return true;
  } catch {
    return false;
  }
}

/**
 * Convert WebM to MP4 using FFmpeg via Docker
 */
function convertToMP4(inputPath: string, outputPath: string): void {
  console.log(`  Converting to MP4: ${basename(outputPath)}`);
  
  // Use FFmpeg via Docker container
  const absoluteInputDir = resolve(dirname(inputPath));
  const absoluteOutputDir = resolve(dirname(outputPath));
  const containerInputPath = `/work/input/${basename(inputPath)}`;
  const containerOutputPath = `/work/output/${basename(outputPath)}`;
  
  const cmd = `docker run --rm -v "${absoluteInputDir}:/work/input" -v "${absoluteOutputDir}:/work/output" ` +
    `linuxserver/ffmpeg:latest -i "${containerInputPath}" ` +
    `-c:v libx264 -preset medium -crf 23 -c:a aac -b:a 128k ` +
    `-movflags +faststart "${containerOutputPath}"`;
  
  execSync(cmd, { stdio: 'inherit' });
  
  console.log(`  ✓ MP4 created: ${outputPath}`);
}

/**
 * Convert video to optimized GIF for README embedding via Docker
 */
function convertToGIF(inputPath: string, outputPath: string, width: number, fps: number): void {
  console.log(`  Converting to GIF: ${basename(outputPath)}`);
  
  // Generate palette for better quality GIF
  const paletteFile = outputPath.replace('.gif', '-palette.png');
  
  // Use FFmpeg via Docker container
  const absoluteInputDir = resolve(dirname(inputPath));
  const absoluteOutputDir = resolve(dirname(outputPath));
  const containerInputPath = `/work/input/${basename(inputPath)}`;
  const containerPalettePath = `/work/output/${basename(paletteFile)}`;
  const containerOutputPath = `/work/output/${basename(outputPath)}`;
  
  // Generate palette
  const paletteCmd = `docker run --rm -v "${absoluteInputDir}:/work/input" -v "${absoluteOutputDir}:/work/output" ` +
    `linuxserver/ffmpeg:latest -i "${containerInputPath}" ` +
    `-vf "fps=${fps},scale=${width}:-1:flags=lanczos,palettegen" "${containerPalettePath}"`;
  
  execSync(paletteCmd, { stdio: 'inherit' });
  
  // Generate GIF using palette
  const gifCmd = `docker run --rm -v "${absoluteInputDir}:/work/input" -v "${absoluteOutputDir}:/work/output" ` +
    `linuxserver/ffmpeg:latest -i "${containerInputPath}" -i "${containerPalettePath}" ` +
    `-filter_complex "fps=${fps},scale=${width}:-1:flags=lanczos[x];[x][1:v]paletteuse" ` +
    `"${containerOutputPath}"`;
  
  execSync(gifCmd, { stdio: 'inherit' });
  
  console.log(`  ✓ GIF created: ${outputPath}`);
}

/**
 * Find all WebM video files in test results
 */
function findVideoFiles(dir: string): string[] {
  const videos: string[] = [];
  
  function traverse(currentDir: string) {
    if (!existsSync(currentDir)) return;
    
    const entries = readdirSync(currentDir);
    
    for (const entry of entries) {
      const fullPath = join(currentDir, entry);
      const stat = statSync(fullPath);
      
      if (stat.isDirectory()) {
        traverse(fullPath);
      } else if (entry.endsWith('.webm')) {
        videos.push(fullPath);
      }
    }
  }
  
  traverse(dir);
  return videos;
}

/**
 * Main conversion function
 */
async function convertVideos(options: Partial<ConversionOptions> = {}) {
  const opts = { ...DEFAULT_OPTIONS, ...options };
  
  console.log('🎬 Video Conversion Utility');
  console.log('==========================\n');
  
  // Check for Docker
  const hasDocker = isDockerAvailable();
  
  if (!hasDocker) {
    console.error('❌ Error: Docker is not available or not running.');
    console.error('   Please install and start Docker to convert videos.');
    console.error('   - macOS: https://docs.docker.com/desktop/install/mac-install/');
    console.error('   - Ubuntu: https://docs.docker.com/engine/install/ubuntu/');
    console.error('   - Windows: https://docs.docker.com/desktop/install/windows-install/');
    process.exit(1);
  }
  
  console.log('🐳 Using FFmpeg via Docker container (linuxserver/ffmpeg)');
  
  // Create output directory
  if (!existsSync(opts.outputDir)) {
    mkdirSync(opts.outputDir, { recursive: true });
    console.log(`✓ Created output directory: ${opts.outputDir}\n`);
  }
  
  // Find all video files
  console.log(`🔍 Searching for videos in: ${opts.inputDir}`);
  const videoFiles = findVideoFiles(opts.inputDir);
  
  if (videoFiles.length === 0) {
    console.log('⚠️  No video files found. Run Playwright tests first to generate videos.');
    process.exit(0);
  }
  
  console.log(`✓ Found ${videoFiles.length} video(s)\n`);
  
  // Generate timestamp for unique filenames
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, -5); // YYYY-MM-DDTHH-MM-SS
  
  // Convert each video
  for (let i = 0; i < videoFiles.length; i++) {
    const inputPath = videoFiles[i];
    const videoName = basename(dirname(inputPath)); // Use parent directory name
    
    console.log(`[${i + 1}/${videoFiles.length}] Processing: ${videoName}`);
    
    // Convert to MP4 with timestamp
    const mp4Path = join(opts.outputDir, `${videoName}-${timestamp}.mp4`);
    try {
      convertToMP4(inputPath, mp4Path);
    } catch (error) {
      console.error(`  ❌ Failed to convert to MP4: ${error}`);
      continue;
    }
    
    // Convert to GIF if requested
    if (opts.generateGif) {
      const gifPath = join(opts.outputDir, `${videoName}-${timestamp}.gif`);
      try {
        convertToGIF(inputPath, gifPath, opts.gifWidth, opts.gifFps);
      } catch (error) {
        console.error(`  ❌ Failed to convert to GIF: ${error}`);
      }
    }
    
    console.log('');
  }
  
  console.log('✅ Video conversion complete!');
  console.log(`\n📁 Output directory: ${opts.outputDir}`);
  console.log('\nGenerated files:');
  
  const outputFiles = readdirSync(opts.outputDir);
  for (const file of outputFiles) {
    const filePath = join(opts.outputDir, file);
    const stat = statSync(filePath);
    const sizeMB = (stat.size / (1024 * 1024)).toFixed(2);
    console.log(`  - ${file} (${sizeMB} MB)`);
  }
}

// Run conversion if executed directly
if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  const options: Partial<ConversionOptions> = {};
  
  // Parse command line arguments
  for (let i = 0; i < args.length; i++) {
    switch (args[i]) {
      case '--no-gif':
        options.generateGif = false;
        break;
      case '--gif-width':
        options.gifWidth = parseInt(args[++i]);
        break;
      case '--gif-fps':
        options.gifFps = parseInt(args[++i]);
        break;

      case '--input':
        options.inputDir = args[++i];
        break;
      case '--output':
        options.outputDir = args[++i];
        break;
      case '--help':
        console.log(`
Video Conversion Utility

Usage: tsx scripts/convert-videos.ts [options]

Options:
  --no-gif              Skip GIF generation
  --gif-width <width>   GIF width in pixels (default: 800)
  --gif-fps <fps>       GIF frame rate (default: 10)
  --input <dir>         Input directory (default: test-results)
  --output <dir>        Output directory (default: videos)
  --help                Show this help message

Examples:
  tsx scripts/convert-videos.ts
  tsx scripts/convert-videos.ts --no-gif
  tsx scripts/convert-videos.ts --gif-width 600 --gif-fps 15
        `);
        process.exit(0);
    }
  }
  
  convertVideos(options).catch(console.error);
}

export { convertVideos, ConversionOptions };
