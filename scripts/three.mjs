// Packs what the block of flats uses of three.js (js/modules/block-*.js) into
// libs/three/three.min.js. The site is served as plain files, so the library
// has to lie among them. Run after updating three or using more of it:
// npm run three

import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';

const root = new URL('../', import.meta.url);
const OUT = new URL('libs/three/three.min.js', root);
const ENTRY = 'three-of-the-block.js';

/** The names the modules take from the library, as `THREE.<name>`. */
async function usedNames() {
    const modules = new URL('js/modules/', root);
    const files = (await readdir(modules)).filter((name) => /^block-.*\.js$/.test(name));
    const sources = await Promise.all(files.map((name) => readFile(new URL(name, modules), 'utf8')));
    return [...new Set(sources.flatMap((source) => Array.from(source.matchAll(/\bTHREE\.(\w+)/g), ([, name]) => name)))].sort();
}

const ADDONS = { Reflector: 'objects/Reflector.js', mergeGeometries: 'utils/BufferGeometryUtils.js' };
const names = await usedNames();
const entry = [
    `export { ${names.filter((name) => !(name in ADDONS)).join(', ')} } from 'three';`,
    ...Object.entries(ADDONS).map(([name, path]) => `export { ${name} } from 'three/addons/${path}';`),
].join('\n');

const [{ output: [bundle] }] = await build({
    configFile: false,
    root: fileURLToPath(root),
    logLevel: 'warn',
    publicDir: false,
    plugins: [{
        name: 'entry',
        enforce: 'pre',
        resolveId: (id) => (id.endsWith(ENTRY) ? `\0${ENTRY}` : null),
        load: (id) => (id === `\0${ENTRY}` ? entry : null),
    }],
    build: {
        write: false,
        lib: { entry: ENTRY, formats: ['es'] },
        minify: true,
        target: 'es2022',
    },
});
// The licence asks to be kept with every copy.
const licence = await readFile(new URL('node_modules/three/LICENSE', root), 'utf8');
await mkdir(new URL('./', OUT), { recursive: true });
await writeFile(OUT, `/*!\n${licence.trim()}\n*/\n${bundle.code}`);
console.log(`libs/three/three.min.js: ${names.length} names`);
