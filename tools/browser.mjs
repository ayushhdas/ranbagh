// Shared headless-Chromium launcher (software WebGL2 via SwiftShader).
import { chromium } from 'playwright-core';
import fs from 'fs';
const base = process.env.PLAYWRIGHT_BROWSERS_PATH || '/opt/playwright/browsers';
export function exe() {
  const dirs = fs.readdirSync(base).filter(d => /^chromium-\d+$/.test(d)).sort();
  return `${base}/${dirs[dirs.length - 1]}/chrome-linux64/chrome`;
}
export async function launch() {
  return chromium.launch({ executablePath: exe(), headless: true, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu-watchdog', '--autoplay-policy=no-user-gesture-required', '--js-flags=--max-old-space-size=900'] });
}
