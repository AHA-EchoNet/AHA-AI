"use strict";
// Fixed, original synthetic fixture. No user or chat input.
const {reasoningFixture}=require("./reasoning-fixture.cjs");
const {prepare}=require("./hypothesis-review.cjs");
const {reason}=require("./conditional-reasoning.cjs");
const {audit}=require("./reasoning-audit.cjs");
const root=process.argv[2];
if(!root||process.argv.length!==3)throw Error("Provide pinned upstream checkout");
const input=reasoningFixture();
const worksheet=prepare(root,input.review);
const reasoning=reason(root,input);
const check=audit(root,input,reasoning);
if(check.status!=="structurally_consistent"||reasoning.status!=="conditional_derivation"||
  check.truth_verified!==false||reasoning.truth!==null)throw Error("Synthetic preview audit failed");
console.log(JSON.stringify({format:"aha-chat-insight-demo-v1",mode:"synthetic",worksheet,reasoning,audit:check,
  canonical_write:false,model_called:false,review_required:true}));
