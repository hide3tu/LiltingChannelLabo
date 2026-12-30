import assert from 'node:assert/strict';
import sharp from 'sharp';
import Database from 'better-sqlite3';

const png = await sharp({ create: { width: 8, height: 8, channels: 3, background: '#336699' } }).png().toBuffer();
const image = await sharp(png).metadata();
assert.equal(image.width, 8);
assert.equal(image.height, 8);
const database = new Database(':memory:');
const row = database.prepare('SELECT 6 * 7 AS answer').get();
assert.equal(row.answer, 42);
database.close();
console.log(JSON.stringify({node:process.versions.node,sharp:sharp.versions.sharp,width:image.width,height:image.height,sqliteAnswer:row.answer}));
