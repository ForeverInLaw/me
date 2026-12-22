// Prints every label of labels.html as a picture for the scenes to wear.
import { mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const OUT = new URL('../../node_modules/.cache/scenes/labels/', import.meta.url);

await mkdir(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage();
await page.goto(new URL('labels.html', import.meta.url).href);
// The one font that comes from the network; without it the emoji would be blank.
const emoji = await page.evaluate(() => document.fonts.load('700 100px "Noto Emoji"', '\u{1F344}\u{1F511}\u{1F422}\u{1F525}').then((faces) => faces.length));
if (!emoji) throw new Error('Noto Emoji did not load');
await page.evaluate(() => document.fonts.ready);
for (const label of await page.locator('section').all()) {
    await label.screenshot({ path: fileURLToPath(new URL(`${await label.getAttribute('id')}.png`, OUT)), omitBackground: true });
}
await browser.close();
