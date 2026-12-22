// Films the works of the lower list as they run, and packs each as a short
// loop with a poster: assets/works/<id>.mp4 and <id>.webp. Needs Chrome and ffmpeg.
//
//     node scripts/screens/record.mjs [id...]
//
// The sites are filmed live. Shield and CosyMC have to be running first:
// Shield's admin at :18090 with the password `demo` and no Telegram token,
// CosyMC's portal at :18100 with its API pointed at :18099, answered here.
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const WORKS = fileURLToPath(new URL('../../assets/works/', import.meta.url));
const page = (name) => new URL(`${name}.html`, import.meta.url).href;
const WIDE = { width: 1280, height: 800 };
const TALL = { width: 480, height: 600 };
// The end of a loop runs into its beginning for this long.
const FADE = 0.5;
const RATE = 30;

const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const ease = (t) => t * t * (3 - 2 * t);

/** Goes through 0 to 1 in this many ms, slow at both ends. */
async function glide(ms, step) {
    const start = Date.now();
    for (let share = 0, last = 0; share < 1; last = share) {
        await wait(12);
        share = Math.min(1, (Date.now() - start) / ms);
        await step(ease(share), ease(last));
    }
}

/** Scrolls as a hand does, whether the page scrolls itself or a library does. */
const wheel = (film, down, ms) => glide(ms, (now, last) => film.mouse.wheel(0, down * (now - last)));

const played = (seconds) => async (film) => {
    await film.evaluate(() => { window.play(); });
    await wait(seconds * 1000);
};

// CosyMC's API: a tester with a skin of their own.
const COSY = 'http://127.0.0.1:18100';
const cosyAnswers = async (context) => {
    const headers = { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*' };
    const answers = { '/users/me': { username: 'wombat', profiles: [{ id: '1' }] }, '/profiles/1/skin': { type: 'classic', imageLink: '/skin.png' } };
    const skin = readFileSync(new URL('wombat-skin.png', import.meta.url));
    await context.route('http://127.0.0.1:18099/**', (route) => {
        const { pathname } = new URL(route.request().url());
        return route.fulfill(pathname === '/skin.png' ? { body: skin, contentType: 'image/png', headers } : { json: answers[pathname] ?? {}, headers });
    });
    const later = Date.now() + 1e9;
    await context.addCookies([['accessToken', 'demo'], ['expiresAt', String(later)]].map(([name, value]) => ({ name, value, url: COSY })));
};

// What each film shows; `still` is the second its poster is taken at.
const FILMS = {
    moss: {
        url: 'https://moss.surf/', view: WIDE, settle: 5000,
        async play(film) {
            await wait(1600);
            for (let i = 0; i < 2; i++) { await film.mouse.wheel(0, 900); await wait(3000); }
        },
    },
    'axiome-chat': { url: page('axiome-chat'), view: TALL, play: played(6.8) },
    'foreverlaw-escrow': { url: page('escrow'), view: TALL, still: 6.4, play: played(8.6) },
    'naturalis-by-anastasiia': {
        url: 'https://naturalis.beauty/de', view: WIDE, settle: 4000,
        async play(film) { await wait(1100); await wheel(film, 1000, 1500); await wait(1500); await wheel(film, 1250, 1600); await wait(1700); },
    },
    shield: {
        still: 6,
        url: 'http://127.0.0.1:18090/', view: { width: 1000, height: 625 }, login: { username: 'tg-spam', password: 'demo' },
        async play(film) {
            await wait(500);
            await film.fill('[name=user_id]', '700100');
            await film.locator('textarea').pressSequentially('Remote job: earn 500 usd per day, write me in private today', { delay: 32 });
            await wait(350);
            await film.click('button[type=submit]');
            await wait(2300);
            await film.click('a[href*=detected_spam]');
            await wait(2600);
        },
    },
    whispertocode: { url: page('whispertocode'), view: TALL, still: 7.6, play: played(9.4) },
    'eugen-hergert': {
        url: 'https://eliasklarherz.eugenhergert.com/', view: { width: 400, height: 500 }, scale: 2, settle: 3000,
        async play(film) { await wait(1300); await wheel(film, 420, 1300); await wait(1000); await wheel(film, 2250, 1900); await wait(1900); },
    },
    cosymc: {
        url: `${COSY}/profile`, view: WIDE, settle: 5000, before: cosyAnswers,
        // Once round: the viewer turns a full circle over a drag as long as it is high.
        async play(film) {
            await film.mouse.move(790, 340);
            await film.mouse.down();
            await glide(7000, (now) => film.mouse.move(790 + 480 * now, 340));
            await film.mouse.up();
        },
    },
};

/** Every frame the page paints, with the time each stood. */
async function shoot(film, view, play, folder) {
    const session = await film.context().newCDPSession(film);
    const frames = [];
    session.on('Page.screencastFrame', ({ data, metadata, sessionId }) => {
        const name = `${frames.length}.jpg`;
        writeFileSync(join(folder, name), Buffer.from(data, 'base64'));
        frames.push({ name, at: metadata.timestamp });
        session.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
    });
    await session.send('Page.startScreencast', { format: 'jpeg', quality: 95, maxWidth: view.width * 2, maxHeight: view.height * 2, everyNthFrame: 1 });
    const start = Date.now();
    await play(film);
    const took = (Date.now() - start) / 1000;
    await session.send('Page.stopScreencast');
    const end = frames[0].at + took;
    const list = frames.map(({ name, at }, i) => `file '${name}'\nduration ${Math.max(0.001, (frames[i + 1]?.at ?? end) - at).toFixed(4)}`);
    writeFileSync(join(folder, 'frames.txt'), `${list.join('\n')}\nfile '${frames.at(-1).name}'\n`);
    return { took, count: frames.length };
}

async function record(browser, id) {
    const { url, view, scale = 1.5, settle = 800, still = 0, login, before, play } = FILMS[id];
    const folder = mkdtempSync(join(tmpdir(), 'film-'));
    const context = await browser.newContext({ viewport: view, deviceScaleFactor: scale, colorScheme: 'dark', httpCredentials: login });
    await before?.(context);
    const film = await context.newPage();
    await film.goto(url, { waitUntil: 'load' });
    await film.addStyleTag({ content: 'nextjs-portal { display: none; } ::-webkit-scrollbar { display: none; }' });
    await wait(settle);
    await film.mouse.move(view.width / 2, view.height / 2);
    const { took, count } = await shoot(film, view, play, folder);
    await context.close();
    const width = view.width > view.height ? 1280 : 720;
    const long = (took - FADE).toFixed(2);
    const loop = `fps=${RATE},scale=${width}:-2:flags=lanczos:in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,split[a][b];[a]trim=start=${FADE},setpts=PTS-STARTPTS[body];[b]trim=end=${FADE},setpts=PTS-STARTPTS[head];[body][head]xfade=duration=${FADE}:offset=${(took - 2 * FADE).toFixed(2)},format=yuv420p`;
    const ffmpeg = (...args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { cwd: folder });
    ffmpeg('-f', 'concat', '-i', 'frames.txt', '-filter_complex', loop, '-t', long, '-c:v', 'libx264', '-preset', 'veryslow', '-crf', '27', ...['-colorspace', '-color_primaries', '-color_trc'].flatMap((tag) => [tag, 'bt709']), '-color_range', 'tv', '-movflags', '+faststart', '-an', join(WORKS, `${id}.mp4`));
    ffmpeg('-ss', String(still), '-i', join(WORKS, `${id}.mp4`), '-frames:v', '1', '-c:v', 'libwebp', '-quality', '82', join(WORKS, `${id}.webp`));
    rmSync(folder, { recursive: true });
    console.log(`${id}: ${long} s, ${(count / took).toFixed(0)} frames a second`);
}

const ids = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] });
// One at a time, so that none of them stutters because of another.
for (const id of ids.length ? ids : Object.keys(FILMS)) await record(browser, id);
await browser.close();
