import test from "node:test";
import assert from "node:assert/strict";
import {change,headline} from "../web/comparison.mjs";

test("police-reported Alberta property crime measures move in opposite directions",()=>{
  assert.equal(headline([175103,5827.17],[221298,4400.13]),"More incidents, lower rate");
  assert.equal(change(175103,221298),"+26.4%");
  assert.equal(change(5827.17,4400.13),"−24.5%");
});
test("missing values, unchanged counts and zero denominators stay distinct",()=>{
  assert.equal(change(null,1),"Unavailable");
  assert.equal(change(0,1),"From zero");
  assert.equal(change(0,0),"No change");
  assert.equal(change(1,0),"−100.0%");
  assert.equal(headline([3,0],[3,2]),"Same count, higher rate");
  assert.match(headline([1,null],[2,3]),/unavailable/);
});
