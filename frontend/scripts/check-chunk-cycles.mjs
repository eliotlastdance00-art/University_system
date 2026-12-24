// Fails when built chunks import each other in a circle.
//
// A static import cycle between chunks lets one chunk run before the other
// has initialised its exports. In December 2026 this left the Docker build
// on the loading screen with "TypeError: e is not a function": vendor-http
// called a bundler helper that lived in the not-yet-evaluated client chunk.
//
// Usage: node scripts/check-chunk-cycles.mjs [dist/assets]
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const dir = process.argv[2] ?? 'dist/assets';

// Static imports only: `import{a}from"./x.js"`, `import"./x.js"`, `export{a}from"./x.js"`.
// Dynamic `import("./x.js")` loads later and cannot form an evaluation cycle.
const STATIC_IMPORT = /(?:\bfrom|\bimport)\s*["'](\.\/[^"']+\.js)["']/g;

const graph = new Map();
for (const file of readdirSync(dir).filter((f) => f.endsWith('.js'))) {
  const code = readFileSync(join(dir, file), 'utf8');
  const deps = new Set();
  for (const match of code.matchAll(STATIC_IMPORT)) deps.add(match[1].slice(2));
  graph.set(file, [...deps]);
}

const cycles = [];
const state = new Map(); // file → 'visiting' | 'done'
const path = [];

function visit(file) {
  state.set(file, 'visiting');
  path.push(file);
  for (const dep of graph.get(file) ?? []) {
    if (state.get(dep) === 'visiting') {
      cycles.push([...path.slice(path.indexOf(dep)), dep]);
    } else if (!state.has(dep)) {
      visit(dep);
    }
  }
  path.pop();
  state.set(file, 'done');
}

for (const file of graph.keys()) if (!state.has(file)) visit(file);

if (cycles.length) {
  console.error(`Circular imports between chunks in ${dir}:`);
  for (const cycle of cycles) console.error(`  ${cycle.join(' -> ')}`);
  process.exit(1);
}
console.log(`No circular imports between ${graph.size} chunks in ${dir}.`);
