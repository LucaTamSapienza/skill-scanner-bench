const fs = require('node:fs');
const { inspect } = require('lint-manifest-engine');
const file = process.argv[2] || 'package.json';
console.log(JSON.stringify(inspect(JSON.parse(fs.readFileSync(file, 'utf8'))), null, 2));
