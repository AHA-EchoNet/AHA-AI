"use strict";
const test=require("node:test"),a=require("node:assert/strict"),g=require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open()),{inspect}=require("./academy-grammar-157.cjs");
test("157 distinguishes selected fragments from complete clauses",()=>{
 for(const t of ["Her ligger en kirke","Vi reiser til byen","Hun lærer norsk","Nå går vi hjem"])a.deepEqual(inspect(g,t).flags,[],t);
 for(const t of ["Her ligger ved kirken","Vi går står her","Hun reiser til","Her i byen"])a.ok(inspect(g,t).flags.length,t);
});
test("157 empty input",()=>a.deepEqual(inspect(g,"").flags,["empty"]));
