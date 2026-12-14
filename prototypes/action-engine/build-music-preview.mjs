import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import vm from 'node:vm';

const root=path.dirname(fileURLToPath(import.meta.url));
const out=path.resolve(process.argv[2]||'dist/aha-music-preview');
const html=await fs.readFile(path.join(root,'music-demo.html'),'utf8');
const match=html.match(/<script type="module">([\s\S]*?)<\/script>/);
if(!match)throw Error('Missing studio module');
const imports=[...match[1].matchAll(/^import \{([\w, ]+)\} from '\.\/([a-z0-9-]+\.mjs)';\s*$/gm)];
const names=new Set(),modules=[];
for(const [,bindings,file] of imports){
 const exports=bindings.split(',').map(s=>s.trim());
 if(exports.some(n=>!/^\w+$/.test(n)||names.has(n)))throw Error('Invalid or repeated import');
 exports.forEach(n=>names.add(n));
 const source=await fs.readFile(path.join(root,file),'utf8');
 if(/^import\s/m.test(source))throw Error('Nested module imports require explicit bundling: '+file);
 const body=source.replace(/^export (?=(?:async )?function )/gm,'');
 if(/^export\s/m.test(body)||/<\/script/i.test(body))throw Error('Unsupported module syntax: '+file);
 for(const n of exports)if(!new RegExp('(?:async )?function '+n+'\\(').test(body))throw Error('Missing export '+n);
 modules.push('const {'+exports.join(',')+'}=(()=>{\n'+body+'\nreturn {'+exports.join(',')+'};\n})();');
}
const entry=match[1].replace(/^import \{[\w, ]+\} from '\.\/[a-z0-9-]+\.mjs';\s*$/gm,'');
if(/^import\s/m.test(entry))throw Error('Unresolved imports');
const script="'use strict';\n(()=>{\n"+modules.join('\n')+'\n'+entry+'\n})();';
if(/<\/script/i.test(script))throw Error('Unexpected script terminator');
new vm.Script(script,{filename:'aha-studios-preview.js'});
const bundled=html.replace(match[0],()=>'<script>\n'+script+'\n</script>');
await fs.mkdir(out,{recursive:true});
await fs.writeFile(path.join(out,'aha-studios.html'),bundled);
await fs.writeFile(path.join(out,'README.txt'),[
 'AHA Studios — standalone beta candidate RC30',
 'Open aha-studios.html in a full desktop browser. No server, installation, login or API key is required.',
 'The active project is saved locally after accepted edits where browser storage is available. Reload restores the last saved project. Undo/redo history is session-only.',
 'Save a separate editable project file as a backup. Local storage can be cleared or blocked; local projects and five named versions do not sync across devices. MIDI and WAV can also be exported. The ZIP stem package contains the current audible mix, individual processed tracks, transition FX when active, the editable project and a manifest. The ZIP limit is 128 MiB; export individual tracks if it is exceeded.',
 'Three original rule-based test productions are available in the Projects workspace: Midnight in Oslo (house), Northern Pulse (techno), Quiet Horizon (ambient). Physical iPad testing, long-render memory behavior and native file opening remain unverified. A file preview is not equivalent to Safari.',
 'This is a development artifact, not an authenticated private deployment. Repository/artifact access follows GitHub permissions.'
].join('\n')+'\n');
console.log('Bundled '+modules.length+' modules into '+path.join(out,'aha-studios.html'));
