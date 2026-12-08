"use strict";
importScripts("./micro-runtime.js","./micro-weights.js");
const model=globalThis.AHA_MICRO_CREATE(globalThis.AHA_MICRO_WEIGHTS);
self.onmessage=event=>{
  try{self.postMessage({ok:true,result:model.generate(event.data.prompt,16)});}
  catch{self.postMessage({ok:false});}
};
