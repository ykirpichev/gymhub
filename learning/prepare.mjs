// Offline, reproducible catalog build and read-only triage. Run from repo root.
import {readFileSync, readdirSync, writeFileSync} from "node:fs";
import {topics as families} from "./practice.mjs";
import {triage} from "./requests.mjs";
import {rank, terms} from "../gymhub/board/static/discovery.mjs";

const read = file => JSON.parse(readFileSync(file, "utf8"));
const board = "gymhub/board";
const routes = read("learning/routes.json");
const evidence = read("learning/evidence.json");
const papers = [];
const repairs = [];
const courses = [];
const words = text => terms(text).filter(word => word.length > 2 && !/^\d+$/.test(word));
const topics = {rsi:"recursive self improvement", harnesses:"agent harnesses", reports:"model training reports",
  "ai-infra":"ai infrastructure", llm:"large language models", vision:"computer vision", audio:"audio speech"};

for (const file of readdirSync(board + "/paper_paths").filter(name => name.endsWith(".json")).sort()) {
  const p = read(board + "/paper_paths/" + file);
  const id = "papers/" + p.id;
  if (!/^[a-z0-9-]+$/.test(p.id) || file !== p.id + ".json") throw Error("Unexpected path " + file);
  const tags = [p.topic, ...(p.tags || [])];
  const prediction = p.steps.find(s => s.prediction);
  const transfer = p.steps.find(s => s.recall);
  if (prediction && (!transfer || !prediction.read?.length || !/^\d{4}\.\d{4,5}$/.test(p.arxiv) ||
      !prediction.read.every(([,n]) => Number.isSafeInteger(n) && n > 0))) throw Error("Incomplete challenge " + file);
  const missingHints = p.steps.flatMap((s,i) => s.check.hint?.trim() ? [] : [i+1]);
  if (!prediction || !transfer || missingHints.length)
    repairs.push({id, missingPrediction:!prediction, missingRecall:!transfer, missingHints});
  const metrics = evidence[p.id];
  if (metrics) {
    for (const [,value] of metrics.slice(1)) {
      if (!prediction?.aid.toLowerCase().includes(value.toLowerCase().replace(/^[+−]/,"")))
        throw Error("Check the evidence in " + file + " for " + value);
    }
  }
  const primary = terms([p.title, p.full, p.arxiv, ...tags, ...tags.map(t => topics[t])].join(" "));
  // Do not index answers, raw quotes, distractors or unpublished import drafts.
  const extra = words([p.blurb, ...p.steps.flatMap(s => [s.title, s.prediction?.prompt, s.check.prompt])].join(" "));
  papers.push({id, format:"Paper", title:p.title, arxiv:p.arxiv, topics:tags, aliases:routes[id], primary, extra,
    minutes:p.steps.reduce((sum,s) => sum + s.minutes, 0),
    metrics, prediction:prediction && {...prediction.prediction, pages:[...new Set(prediction.read.map(([,n])=>n))]},
    transfer:prediction && transfer.check});
}
for (const [gym, data] of Object.entries(read(board + "/guest-index.json"))) {
  for (const step of data.steps) {
    const id = "gym/" + gym + "/" + step.slug;
    courses.push({id, format:step.kind === "lesson" ? "Lesson" : "Exercise", title:step.title, aliases:routes[id], primary:terms(step.title + " " + step.slug),
      extra:terms(gym + " " + (step.track || ""))});
  }
}
const docs = [...papers, ...courses];
const ids = new Set(docs.map(d => d.id));
if (ids.size !== docs.length) throw Error("Duplicate activity");
const aliases = new Set();
for (const [id, phrases] of Object.entries(routes)) {
  if (!ids.has(id)) throw Error("Stale route " + id);
  for (const phrase of phrases) {
    const key = terms(phrase).join(" ");
    if (!key || aliases.has(key) || rank(phrase, docs)[0]?.doc.id !== id)
      throw Error("Ambiguous or shadowed alias: " + phrase);
    aliases.add(key);
  }
}
// Ship only aliases for courses. The browser must intersect them with the visible catalog.
const index = {papers, courses:courses.filter(d => d.aliases).map(({id,title,aliases}) =>
  ({id,title,aliases,primary:[],extra:[]}))};
const output = board + "/static/discovery.json";
// One record per line keeps future imports easy to review.
const rows = list => list.map(d => JSON.stringify(d)).join(",\n");
const bytes = '{"papers":[\n' + rows(index.papers) + '\n],"courses":[\n' + rows(index.courses) + '\n]}\n';
const bank = families.flatMap(({name, draft}) => Array.from({length:12}, (_, i) =>
  ({key:name + "/" + (i+2), topic:name, check:draft(i+2)})));
const practice = board + "/practice.json";
const practiceBytes = "[\n" + rows(bank) + "\n]\n";
if (process.argv.includes("--refresh") || process.argv.includes("--check") || process.argv.includes("--issues")) {
  if (readFileSync(output, "utf8") !== bytes || readFileSync(practice, "utf8") !== practiceBytes) throw Error("Run node learning/prepare.mjs and review the diff");
} else {
  writeFileSync(output, bytes);
  writeFileSync(practice, practiceBytes);
}
console.log(papers.length, "papers,", papers.filter(p=>p.prediction).length, "prediction pairs,",
  courses.length, "course activities,", aliases.size, "reviewed phrases");

if (process.argv[2] === "--issues") {
  const queue = triage(read(process.argv[3]), docs);
  writeFileSync("review.json", JSON.stringify(queue, null, 2) + "\n");
  console.log(queue.length, "review groups");
}

if (process.argv[2] === "--refresh") {
  const {refresh} = await import("./refresh.mjs");
  await refresh(docs, repairs, read(process.argv[3]), process.argv[4], process.argv[5]);
}
