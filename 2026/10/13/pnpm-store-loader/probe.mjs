import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { nanoid } from 'nanoid';
import picocolors from 'picocolors';
import metadata from 'picocolors/package.json' with { type: 'json' };

const require = createRequire(import.meta.url);
assert.equal(nanoid(8).length, 8);
assert.equal(picocolors.createColors(false).green('ok'), 'ok');
assert.equal(require('picocolors').createColors(false).red('cjs-ok'), 'cjs-ok');
assert.equal(metadata.version, '1.1.1');
const resolved = require.resolve('picocolors/package.json');
let filesystem;
try {
  filesystem = { status: 'ok', name: JSON.parse(readFileSync(resolved, 'utf8')).name };
} catch (error) {
  filesystem = { status: 'error', code: error.code };
}
console.log(JSON.stringify({
  node: process.versions.node,
  esm: 'ok', commonjs: 'ok', jsonImport: 'ok',
  resolved,
  exists: existsSync(resolved),
  filesystem,
}));
