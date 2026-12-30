const assert = require('node:assert/strict');
const colors = require('picocolors');
assert.equal(colors.createColors(false).green('ok'), 'ok');
console.log(JSON.stringify({node: process.versions.node, commonjsEntry: 'ok'}));
