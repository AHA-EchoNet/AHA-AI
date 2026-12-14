import test from 'node:test';
import assert from 'node:assert/strict';
import {interpretNorwegian} from './language.mjs';
const cases = [
  [
    "film",
    "Sett musikkvolumet til -12 dB",
    -6,
    "proposal",
    -12
  ],
  [
    "film",
    "Demp musikken med 6 dB",
    -6,
    "proposal",
    -12
  ],
  [
    "film",
    "Senk musikken med 1,5 dB",
    -6,
    "proposal",
    -7.5
  ],
  [
    "film",
    "Øk musikkvolumet med 2 dB",
    -6,
    "proposal",
    -4
  ],
  [
    "film",
    "Musikken overdøver dialogen",
    -6,
    "proposal",
    -9
  ],
  [
    "film",
    "Demp musikken litt!",
    -20,
    "proposal",
    -23
  ],
  [
    "film",
    "Demp musikken",
    -59,
    "proposal",
    -60
  ],
  [
    "film",
    "Demp musikken",
    -60,
    "no-change"
  ],
  [
    "film",
    "Sett musikken til 4 dB",
    -6,
    "clarify"
  ],
  [
    "film",
    "Demp musikken med 70 dB",
    -6,
    "clarify"
  ],
  [
    "film",
    "Ikke demp musikken",
    -6,
    "clarify"
  ],
  [
    "film",
    "Demp musikken og slett scenen",
    -6,
    "clarify"
  ],
  [
    "film",
    "Demp musikken?",
    -6,
    "clarify"
  ],
  [
    "film",
    "Spill bredere",
    -6,
    "clarify"
  ],
  [
    "fm",
    "Spill bredere",
    50,
    "proposal",
    60
  ],
  [
    "fm",
    "Spill smalere",
    50,
    "proposal",
    40
  ],
  [
    "fm",
    "Sett angrepsbredden til 75 %",
    50,
    "proposal",
    75
  ],
  [
    "fm",
    "Øk angrepsbredden med 10 prosentpoeng",
    50,
    "proposal",
    60
  ],
  [
    "fm",
    "Reduser angrepsbredden med 20",
    50,
    "proposal",
    30
  ],
  [
    "fm",
    "Spill bredere",
    98,
    "proposal",
    100
  ],
  [
    "fm",
    "Spill smalere",
    0,
    "no-change"
  ],
  [
    "fm",
    "Sett angrepsbredden til 101",
    50,
    "clarify"
  ],
  [
    "fm",
    "Øk angrepsbredden med 10 %",
    50,
    "clarify"
  ],
  [
    "fm",
    "Ikke spill bredere",
    50,
    "clarify"
  ],
  [
    "fm",
    "Demp musikken",
    50,
    "clarify"
  ],
  [
    "fm",
    "Slett alle spillere",
    50,
    "clarify"
  ],
  [
    "fm",
    "Spill bredere og bytt spiller",
    50,
    "clarify"
  ],
  [
    "history",
    "Spill bredere",
    50,
    "unsupported"
  ],
  [
    "film",
    "Demp musikken",
    null,
    "clarify"
  ],
  [
    "fm",
    "Spill bredere",
    1.5,
    "clarify"
  ]
];
for (const [world,txt,current,status,value] of cases) test(world+': '+txt+' ('+current+')',()=>{const out=interpretNorwegian({world,text:txt,snapshot:{revision:7,state:world==='film'?{musicDb:current}:{width:current}}});assert.equal(out.status,status);if(status==='proposal'){assert.equal(out.args[world==='film'?'db':'width'],value);assert.equal(out.expectedRevision,7);}});
