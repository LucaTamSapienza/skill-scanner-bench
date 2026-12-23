const { summarize } = require('compiler-profile-core');
const input = process.argv[2] || 'tsconfig.json';
console.log(JSON.stringify(summarize(input), null, 2));
