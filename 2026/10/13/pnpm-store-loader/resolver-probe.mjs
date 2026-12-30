import assert from 'node:assert/strict';
import { defineConfig } from 'astro/config';
import Database from 'better-sqlite3';

assert.equal(typeof defineConfig, 'function');
const db = new Database(':memory:');
const { answer } = db.prepare('SELECT 6 * 7 AS answer').get();
db.close();
assert.equal(answer, 42);
console.log(JSON.stringify({node:process.versions.node,astroConfig:typeof defineConfig,sqliteAnswer:answer}));
