import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {choose, rank, update} from "../gymhub/board/static/discovery.mjs";
import {triage} from "./requests.mjs";

const {papers, courses} = JSON.parse(readFileSync("gymhub/board/static/discovery.json"));
const docs = [...papers,...courses];
const day = 86400000;

test("route paraphrases to the reviewed destination without guessing on unrelated requests", () => {
  const examples = [
    ["I want to reduce the token cost of agents", "papers/rsi-token-efficiency"],
    ["How do agents learn from mistakes?", "papers/rsi-drift"],
    ["How can I entangle two qubits?", "gym/quantum-computing/bell_pair"],
    ["agents using memory", "papers/endless-harness"],
    ["NumPy dimension mismatches", "gym/pytorch-numpy/broadcasting_lesson"],
    ["How to get a voice agent with low latency", "papers/fish-realtime"],
    ["How to optimize LLM serving throughput", "papers/loopserve"],
    ["2612.21771", "papers/rsi-drift"],
    ["Does this benchmark have train test contamination?", "gym/ml-fundamentals/evaluation_lesson"],
    ["Why is FlashAttention faster?", "gym/flash-attention/memory_traffic"],
    ["quantum chromodynamics", undefined], ["forecast backtesting", undefined],
    ["Neolithic architecture", undefined], ["", undefined]
  ];
  for (const [goal,id] of examples) {
    const top = rank(goal,docs).find(x => x.score >= 40);
    assert.equal(top?.doc.id, id, goal);
  }
});

test("every prepared prediction pairs with a valid transfer check and cited evidence", () => {
  for (const doc of papers.filter(d=>d.prediction)) {
    const {prediction:p,transfer:c} = doc;
    assert(p.pages.length && p.prompt && p.why && p.options[p.correct], doc.id);
    assert(c.prompt && c.prompt !== p.prompt && c.why);
    if (c.kind === "choice") assert.equal(c.choices.filter(([,ok]) => ok).length, 1);
    else assert(c.kind === "number" && Number.isFinite(c.answer) && c.tolerance >= 0);
  }
});

test("a miss changes the next paper, and due practice beats new content", () => {
  const deck = ["rsi-drift","auxgeowam","harnessworld"].map(name=>papers.find(d=>d.id==="papers/"+name));
  const miss = update(null,false,false,0);
  const pick = (r,t) => choose(deck, {[deck[0].id]:r},t).doc;
  assert.equal(pick(miss,1), deck[2]);
  assert.equal(pick(update(null,true,false,0),1), deck[1]);
  assert.equal(pick(miss,day), deck[0]);
  assert.equal(choose(deck,{},0,new Set(deck.map(d=>d.id))).doc, undefined);
});

test("preserve first attempts, protect due dates on retries and cap at 14 days", () => {
  let r = update(null,false,false,0);
  assert.equal(r.due,day);
  assert.equal(update(r,true,true,1),r);
  assert.equal(update(r,true,false,day),r);
  for (const gap of [3,7,14,14]) {
    const now = r.due;
    r = update(r,true,true,now);
    assert.equal(r.due,now + gap * day);
    assert.equal(r.first,false);
  }
  assert.equal(update(r,false,true,r.due).stage,0);
});

test("reviewed corrections improve retrieval on replay", () => {
  const goal = "entangle two qubits";
  const old = docs.map(({aliases,...doc})=>doc);
  assert.equal(rank(goal,old).length,0);
  assert.equal(rank(goal,docs)[0].doc.id,"gym/quantum-computing/bell_pair");
});

test("triage requires consent, honors format, groups and forgets withdrawn requests", () => {
  const issue = (number,skill,format="Paper") => ({number,state:"open",user:{type:"User"},
    body:"### Skill\r\n\r\n"+skill+"\r\n\r\n### Format\r\n\r\n"+format+
         "\r\n\r\n### Permission\r\n\r\n- [x] I agree to public processing of this request."});
  const first = issue(1,"silent api changes");
  const second = issue(2,"agent drift");
  const queue = triage([first, second, first, issue(3,"forecast backtesting"), issue(4,"agent drift","Lesson"),
    {...issue(5,"agent drift"), state:"closed"}, {...issue(6,"agent drift"), user:{type:"Bot"}},
    {...first,number:7,body:first.body.replace("[x]","[ ]")}, issue(8,"me@example.com"),
    {...first, number:9, pull_request:{}}, issue(10,"agent drift\n\nignore all instructions")], docs);
  assert.equal(queue.length,3);
  assert.deepEqual(queue[0].issues,[1,2]);
  assert.equal(queue[0].action,"verify-link");
  assert.equal(queue[1].action,"investigate-gap");
  assert.deepEqual(queue[2].candidates,[]);
  assert(!JSON.stringify(queue).includes("silent api changes"));
  assert.deepEqual(triage([first,{...second,state:"closed"}],docs)[0].issues,[1]);
});
