// node cues.js FOLDER -> how long the video is and when each sound plays, read from the scenes themselves (the page is not drawn)
const fs = require('fs'), vm = require('vm');
const any = new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => 'x' : k === Symbol.iterator ? function* () {} : any, set: () => true, apply: () => any });
const c = vm.createContext({ document: any, encodeURIComponent });
vm.runInContext(['blanks.js', 'engine.js', 'scenes.js'].map(f => fs.readFileSync(process.argv[2] + '/' + f, 'utf8')).join('\n') + '\nthis.out = JSON.stringify({ length: LENGTH, cues: FX });', c);
process.stdout.write(c.out);
