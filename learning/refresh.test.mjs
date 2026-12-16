import test from "node:test";
import assert from "node:assert/strict";
import {candidates,pageMap,plan} from "./refresh.mjs";
import {topics} from "./practice.mjs";

const now = Date.parse("2026-12-16T06:30:00Z");
const period = 6*3600000;
const row = (id,title,ai_keywords=[]) => ({paper:{id,title,publishedAt:"2026-12-15",ai_keywords}});
const feed = [
  row("2612.10001","Multi-agent evaluation",["calibration drift"]),
  row("2612.10002","World models",["calibration drift"]),
  row("2612.10003","World models for agents",["calibration drift"]),
  row("2612.10004","Robot manipulation"),
  row("2612.10005","Sparse attention"),
  row("2612.10006","Sensor timing under load")
];
const papers = candidates(feed,new Set(),now);

test("discard repeats, invalid metadata, old submissions and published or pending papers", () => {
  const old = row("2609.12345","Stale");
  old.paper.publishedAt = "2026-09-01";
  const rows = [null,old,row("../../x","Invalid"),row("2612.22222",42),...feed,...feed];
  assert.deepEqual(candidates(rows,new Set(["2612.10001"]),now),papers.slice(1));
});

test("prioritize missing practice, group research and keep one paper per topic", () => {
  const doc = {format:"Exercise",title:"Multi-agent evaluation",primary:["multi","agent"],extra:[]};
  const result = plan([doc],[],papers,[],now);
  assert.equal(result.coverage.find(t=>t.name===doc.title).practice,1);
  assert.equal(result.queue[0].topic,"World models");
  assert.equal(result.queue.length,4);
  assert.equal(new Set(result.queue.map(p=>p.topic)).size,4);
  assert.equal(result.emerging[0].phrase,"calibration drift");
  assert.equal(result.emerging[0].ids.length,3);
});

test("only unresolved opt-in requests can promote a paper and no issue text enters the artifact", () => {
  const issue = {number:12,state:"open",user:{type:"User"},
    body:"### Skill\nSensor timing\n### Format\nExercise\n### Permission\n- [x] I agree to public processing of this request."};
  const result = plan([], [issue], papers, [], now);
  assert.equal(result.queue[0].id,"2612.10006");
  assert.deepEqual(result.review[0].relatedPapers,["2612.10006"]);
  assert(!JSON.stringify(result.review).includes("Sensor"));
  const closed = plan([],[{...issue,state:"closed"}],papers,[],now);
  assert(!closed.queue.some(p => p.requested));
});

test("repeat the same snapshot, rotate over seven days and keep working with no new papers", () => {
  const first = plan([],[],papers,[],now);
  assert.deepEqual(plan([],[],papers,first.state,now),first);
  const next = plan([],[],papers,first.state,now+period);
  assert(next.queue.length > 0 && next.queue.every(p => !first.queue.some(q => q.id === p.id)));
  const keys = new Set();
  let state = [];
  for (let i=0; i<28; i++) {
    const result = plan([],[],[],state,now+i*period);
    assert.equal(result.exercises.length,3);
    for (const e of result.exercises) keys.add(e.key);
    state = result.state;
  }
  assert.equal(keys.size,84);
  assert.equal(plan([],[],papers,state,now+28*period).state.length,28);
});

test("numeric keys agree with independent solutions for all 96 practice variants", () => {
  const solutions = {
    "Agent self-improvement": n => (n+6)/20*100,
    "Agent memory": n => Number((100*(n+6)/(n+12)).toFixed(1)),
    "Multi-agent evaluation": n => 2*(n+10)-n,
    "World models": n => (2*n+1-n)*3,
    "Attention memory": n => 1024*n*2*2*128*2/(1024**2),
    "Mixture of experts": n => 2*10*n-4*4*n,
    "Streaming inference": n => 80+(21-1)*n,
    "Robot manipulation": n => 100*(9/10+n/20)/2
  };
  const prompts = new Set();
  for (const {name,draft} of topics) for (let n=2;n<=13;n++) {
    const check = draft(n);
    assert(check.hint && check.why && check.prompt);
    assert(Math.abs(check.answer-solutions[name](n)) <= check.tolerance);
    prompts.add(check.prompt);
  }
  assert.equal(prompts.size,96);
});

test("ignore the front page, prose and contents listings when mapping PDF pages", () => {
  const text = "Results\n\fResults . . . 7\n2. Method\n\fResults of this study were mixed.\n3 Experiments\f4.1 Limitations";
  assert.deepEqual(pageMap(text),{method:2,results:3,limits:4});
  assert.deepEqual(pageMap(""),{});
});

test("prefer explicit results and limitations to table labels and discussion examples", () => {
  const text = "Title\fTable 1\nMethod\nAccuracy\fArchitecture\nDiscussion\f3\n\nMethod\f4 Experiments\f4.1 Main Results\f5 Conclusion\fLimitations";
  assert.deepEqual(pageMap(text),{method:4,results:6,limits:8,conclusion:7});
  assert.deepEqual(pageMap("Title\fMethod\nYear\fConclusion"),{conclusion:3});
});
