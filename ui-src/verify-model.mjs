import assert from 'node:assert/strict';
import {review,packet,markdown} from './review-model.mjs';
import {claims,toyAlphas,toy} from './toy.mjs';
let count=0;
for(const alpha of toyAlphas)for(const score of [.55,.95])for(let mask=0;mask<32;mask++){
 const kept=claims.map((c,i)=>i).filter(i=>mask&(1<<i)),state={alpha,score,kept,notes:'manual review',verdict:'hold'},r=review(state);
 assert.equal(r.retained.length,kept.length);assert.equal(r.removed.length,5-kept.length);assert.equal(r.unresolved.length,kept.includes(2)?1:0);assert.equal(r.empty,mask===0);assert.deepEqual(r.policy_kept,toy(alpha,score).rows.map((r,i)=>r.kept?i:null).filter(i=>i!==null));
 for(const verdict of ['ready','hold','discard']){assert.equal(packet({...state,verdict},'sha').reviewer_disposition,verdict);assert.ok(markdown({...state,verdict},'sha').includes('## Unresolved authored support'));}count++;
}
assert.equal(toy(5,.95).kept,0);assert.equal(toy(20,.55).bad,0);assert.equal(toy(20,.95).bad,1);
for(const state of [{alpha:99,score:.55,kept:[]},{alpha:20,score:.9,kept:[]},{alpha:20,score:.55,kept:[1,1]}])assert.throws(()=>review(state));
assert.throws(()=>packet({alpha:20,score:.55,kept:[],verdict:null,notes:''},'sha'));
console.log(JSON.stringify({pass:true,editingStates:count,dispositionExports:count*3,invalidCases:4,emptyAndConfidentError:true}));
