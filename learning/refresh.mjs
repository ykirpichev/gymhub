import {execFileSync} from "node:child_process";
import {existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync} from "node:fs";
import {setTimeout as wait} from "node:timers/promises";
import {terms} from "../gymhub/board/static/discovery.mjs";
import {triage} from "./requests.mjs";
import {topics} from "./practice.mjs";

const day = 86400000;
const iso = ms => new Date(ms).toISOString().slice(0,10);
const normalize = text => text.toLowerCase().replace(/[^a-z0-9]+/g," ");
const clean = text => text.replace(/[\p{C}\s]+/gu," ").trim();
const arxiv = /^\d{4}\.\d{4,5}$/;
const source = id => "https://arxiv.org/pdf/" + id;

export function candidates(rows, excluded, now) {
  const papers = new Map();
  for (const row of rows) {
    const p = row?.paper;
    if (typeof p?.id !== "string" || !arxiv.test(p.id) || excluded.has(p.id) || papers.has(p.id) ||
        typeof p.title !== "string" || !clean(p.title) || p.title.length > 500 ||
        typeof p.publishedAt !== "string" || !(Date.parse(p.publishedAt) >= now - 30*day &&
          Date.parse(p.publishedAt) <= now)) continue;
    const title = clean(p.title);
    const keywords = Array.isArray(p.ai_keywords) ? p.ai_keywords.slice(0,15)
      .filter(k => typeof k === "string" && /^[a-zA-Z][a-zA-Z0-9 -]{4,55}$/.test(k))
      .map(k => normalize(k).trim()).filter(k => k.includes(" ")) : [];
    const primary = terms(title);
    const extra = terms(keywords.join(" "));
    papers.set(p.id,{id:p.id,arxiv:p.id,title,primary,extra,keywords,
      published:iso(Date.parse(p.publishedAt))});
  }
  return [...papers.values()];
}

// Use the same catalog for requests and coverage. Counts are leads for reviewers.
export function plan(docs, issues, papers, previous, now) {
  const window = Math.floor(now / (day/4));
  const history = previous.filter(h => h.window > window - 28 && h.window < window);
  const seen = new Set(history.flatMap(h => h.papers));
  const review = triage(issues, docs, papers);
  const requested = new Set(review.flatMap(g => g.relatedPapers || []));
  const catalog = docs.map(d => ({...d, text:normalize([d.title,...d.primary,...(d.aliases || [])].join(" "))}));
  const coverage = topics.map(({name,match}) => {
    const hits = catalog.filter(d => match.test(d.text));
    const related = papers.filter(p => match.test(normalize([p.title,...p.keywords].join(" "))));
    return {name, papers:hits.filter(d => d.format === "Paper").length,
      practice:hits.filter(d => d.format === "Exercise" || d.transfer).length,
      lessons:hits.filter(d => d.format === "Lesson").length,
      recent:related.map(p => p.id)};
  });
  // Surface emerging phrases even when no exercise template exists for them.
  const clusters = new Map();
  for (const p of papers) for (const k of new Set(p.keywords)) {
    if (!clusters.has(k)) clusters.set(k,[]);
    clusters.get(k).push(p.id);
  }
  const emerging = [...clusters].filter(([phrase,ids]) => ids.length >= 2 &&
    !catalog.some(d => d.text.includes(phrase) || terms(phrase).every(w => d.primary.includes(w)))).map(([phrase,ids]) => ({phrase,ids}))
    .sort((a,b) => b.ids.length - a.ids.length || a.phrase.localeCompare(b.phrase)).slice(0,12);

  const ranked = papers.filter(p => !seen.has(p.id)).map(p => {
    const matches = coverage.filter(t => t.recent.includes(p.id));
    const topic = matches.find(t => topics.find(x => x.name === t.name).match.test(normalize(p.title))) || matches[0];
    const emergingTopic = emerging.find(e => e.ids.includes(p.id))?.phrase;
    const priority = 100*Number(requested.has(p.id)) + (topic ? 12 + (!topic.practice ? 12 : 0) +
      (!topic.papers ? 8 : 0) : 0) + (emergingTopic ? 5 : 0);
    return {id:p.id,title:p.title,published:p.published,topic:topic?.name || emergingTopic,
      requested:requested.has(p.id),priority};
  }).filter(p => p.priority).sort((a,b) => b.priority - a.priority ||
    b.published.localeCompare(a.published) || a.id.localeCompare(b.id));
  const queue = [];
  for (const p of ranked) {
    if (!p.requested && queue.some(q => q.topic === p.topic)) continue;
    queue.push(p);
    if (queue.length === 4) break;
  }
  const exercises = [];
  const used = new Set(history.flatMap(h => h.exercises));
  const order = coverage.map(t => {
    const paper = queue.find(p => p.topic === t.name);
    const last = history.filter(h => h.exercises.some(key => key.startsWith(t.name + "/"))).at(-1);
    return {t,paper,last:last?.window ?? -1};
  }).sort((a,b) => Number(!!b.paper) - Number(!!a.paper) || a.last - b.last ||
    a.t.practice - b.t.practice || b.t.recent.length - a.t.recent.length);
  for (const {t,paper} of order) {
    for (let n = 2; n <= 13; n++) {
      const key = t.name + "/" + n;
      if (used.has(key)) continue;
      const check = topics.find(x => x.name === t.name).draft(n);
      if (!Number.isFinite(check.answer) || !check.hint || !check.why) throw Error("Invalid exercise " + key);
      exercises.push({key, topic:t.name, relatedPaper:paper?.id, check});
      break;
    }
    if (exercises.length === 3) break;
  }
  const state = [...history,{window,papers:queue.map(p => p.id),exercises:exercises.map(e => e.key)}];
  return {coverage, emerging, review, queue, exercises, state};
}

export function pageMap(text) {
  const headings = [];
  for (const [i,page] of text.split("\f").entries()) {
    if (i === 0) continue;
    const lines = page.split("\n").map(s => s.trim()).filter(Boolean);
    for (const [j,line] of lines.entries()) {
      const heading = line.replace(/^\d+[\d.]*\s+/, "");
      if (heading.length >= 52 || /[.,:;!?]/.test(heading)) continue;
      // Often the section number is on its own line. Bare "Method" and
      // "Architecture" are also common table columns, so require a number.
      const numbered = heading !== line || /^\d+[\d.]*$/.test(lines[j-1]);
      if (!numbered && (/^(?:method|architecture)$/i.test(heading) || heading.split(/\s+/).length > 3)) continue;
      headings.push({heading,page:i+1});
    }
  }
  const result = {};
  for (const [section,patterns] of Object.entries({
    method:[/^(?:methods?|methodology|approach|architecture|framework|proposed method)\b/i],
    results:[/^(?:main |experimental )?results\b/i,/^(?:experiments?|evaluation|ablations?)\b/i],
    limits:[/^(?:limitations?|failure cases)\b/i],
    conclusion:[/^conclusions?\b/i]
  })) {
    for (const pattern of patterns) {
      const hit = headings.find(h => pattern.test(h.heading));
      if (hit) {
        result[section] = hit.page;
        break;
      }
    }
  }
  return result;
}

function indexPaper(id) {
  if (!arxiv.test(id)) throw Error("Invalid arXiv id");
  const options = {timeout:30000, maxBuffer:32*1024*1024, stdio:["pipe","pipe","ignore"]};
  const input = execFileSync("curl", ["-fsS","--max-time","25","--max-filesize","33554432",source(id)], options);
  const text = execFileSync("pdftotext", ["-l","32","-","-"], {...options,input,encoding:"utf8"});
  return pageMap(text);
}

async function get(url) {
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const response = await fetch(url,{signal:AbortSignal.timeout(12000)});
      if (!response.ok) throw Error("Source unavailable");
      return await response.json();
    } catch {
      if (!attempt) await wait(2000);
    }
  }
}

export async function refresh(docs, repairs, issues, out, prior) {
  const now = Date.now();
  docs = [...docs];
  const previous = prior && existsSync(prior) ? JSON.parse(readFileSync(prior)) : [];
  const excluded = new Set(["2205.14135", ...docs.map(d => d.arxiv),
    ...readdirSync("papers/import/drafts").map(f => f.split(".json")[0]),
    ...(readFileSync("papers/import/QUEUE","utf8").match(/\b\d{4}\.\d{4,5}\b/g) || [])]);
  const live = await get("https://gymhub.dev/api/guest/papers");
  const catalogOK = Array.isArray(live?.papers) && live.papers.length > 0;
  if (catalogOK) for (const p of live.papers) {
    if (!excluded.has(p.arxiv) && arxiv.test(p.arxiv) && /^[a-z0-9-]+$/.test(p.id)) {
      docs.push({id:"papers/" + p.id, arxiv:p.arxiv, format:"Paper", title:p.title,
        primary:terms([p.title,p.full,p.topic,...(p.tags || [])].join(" ")),
        extra:terms(p.blurb || ""), transfer:p.prediction === true});
    }
    excluded.add(p.arxiv);
  }
  const rows = [], failed = [];
  for (let i = 0; i < 4; i++) {
    const date = iso(now - i*day);
    const feed = await get("https://huggingface.co/api/daily_papers?date=" + date);
    if (!Array.isArray(feed)) failed.push(date);
    else rows.push(...feed.slice(0,200));
  }
  if (failed.length) console.log("::warning::Missing feed days " + failed.join(", "));
  const papers = catalogOK ? candidates(rows,excluded,now) : [];
  const result = plan(docs,issues,papers,previous,now);
  const {queue,coverage,emerging,review,exercises,state} = result;
  for (const p of queue) {
    try { p.pages = indexPaper(p.id); }
    catch { console.log("::warning::PDF index unavailable for " + p.id); }
    await wait(3100);
  }
  mkdirSync(out,{recursive:true});
  const save = (name,value) => writeFileSync(out + "/" + name, value + "\n");
  const gaps = {coverage,emerging,repairs};
  for (const [name,data] of Object.entries({review,gaps,exercises,state,papers:queue}))
    save(name + ".json", JSON.stringify(data,null,2));
  save("QUEUE",queue.map(p => p.id).join("\n"));
  const summary = [
    "## GymHub learning review", "",
    (4-failed.length) + "/4 feed days · " + papers.length + " unpublished papers scanned · " +
      review.length + " request groups · " + repairs.length + " paths need work", "",
    "### Paper shortlist", "",
    ...queue.map(p => "- [" + p.id + "](" + source(p.id) + ") " +
      p.title.replace(/[^\p{L}\p{N} ,.-]/gu," ") + (p.requested ? " (request match)" : "") +
      Object.entries(p.pages || {}).map(([k,n]) => " · [" + k + "](" + source(p.id) + "#page=" + n + ")").join("")),
    ...(queue.length ? [] : ["No new selections this cycle."]), "",
    "### Topics with recent papers and no matching practice", "",
    ...coverage.filter(t => t.recent.length && !t.practice).map(t => "- " + t.name + " (" + t.recent.length + ")"),
    "", "### Transfer exercises", "", "Hypothetical examples for review. Page links are estimates.", "",
    ...exercises.map(e => "**" + e.topic + "** " + e.check.prompt +
      "\n\n<details><summary>Check answer</summary>\n\n" + e.check.answer + " — " + e.check.why + "\n\n</details>\n"),
    "Download learning-review for the import queue, gap analysis, step numbers, hints and request matches."
  ];
  if (!catalogOK || failed.length === 4) summary.push("", "**Paper discovery unavailable. Check upstream sources.**");
  save("summary.md",summary.join("\n"));
  console.log(queue.length, "papers selected,", exercises.length, "draft exercises");
  if (!catalogOK || failed.length === 4) process.exitCode = 1;
}
