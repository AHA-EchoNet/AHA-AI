"use strict";
const {words}=require("./academy-lm-150.cjs"),g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open());
const {topics}=require("./academy-eval-152.cjs"),lm=require("./academy-paragraph-158.cjs"),gr=require("./academy-grammar-157.cjs");
function evaluate(){
 const result={attempts:0,three:0,allTheme:0,thirdTheme:0,thirdLink:0,flagged:0};
 for(const [topic,rx]of topics)for(let seed=1700;seed<1710;seed++){
   result.attempts++;const r=lm.generate(g,"stedet",seed,topic);
   if(r.lines?.length!==3)continue;
   result.three++;
   const w=r.lines.map(t=>words(t).slice(1));
   result.allTheme+=Number(w.every(x=>x.some(t=>rx.test(t))));
   result.thirdTheme+=Number(w[2].some(t=>rx.test(t)));
   result.thirdLink+=Number(w[1].some(x=>w[2].some(y=>g.graph.get(g.m.ids.get(x))?.has(g.m.ids.get(y)))));
   result.flagged+=Number(r.lines.some(t=>gr.inspect(g,t).flags.length));
 }
 return result;
}
if(require.main===module)console.log(JSON.stringify(evaluate(),null,2));
module.exports={evaluate};
