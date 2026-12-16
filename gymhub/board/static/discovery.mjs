// Used by both offline request triage and local goal search. No learner data leaves the page.
const filler = new Set(("a an about and are as at be better by can could did do does for from get help how i " +
  "in into is it learn learning like me my of on or paper papers please practice read show study tell that " +
  "the their this to understand want what when where which why with would").split(" "));

export function terms(text) {
  const words = text.toLowerCase().replace(/\bmachine learning\b/g, "ml").match(/[\p{L}\p{N}]+/gu) || [];
  return [...new Set(words.filter(w => !filler.has(w)).map(w => w.replace(/ies$/, "y").replace(/(ch|sh|ss|x)es$/, "$1").replace(/([^sui])s$/, "$1")))];
}

export function rank(query, documents) {
  const words = terms(query);
  if (!words.length) return [];
  const key = words.join(" ");
  const hits = [];
  for (const doc of documents) {
    const direct = new Set(doc.primary);
    const extra = new Set(doc.extra);
    const exact = terms(doc.title).join(" ") === key || doc.arxiv === query.trim();
    let score = exact ? 120 : 0;
    for (const alias of doc.aliases || []) {
      const tokens = terms(alias);
      if (tokens.join(" ") === key) score = Math.max(score, 110);
      else if (tokens.every(t => words.includes(t)) && tokens.length >= words.length * .6)
        score = Math.max(score, 90);
      // Match paraphrases against one alias at a time, without joining unrelated phrases.
      const n = words.filter(t => tokens.includes(t)).length;
      if (n >= 2 && n >= .75 * words.length && n >= .6 * tokens.length)
        score = Math.max(score, 70 + n / words.length);
    }
    const primary = words.filter(t => direct.has(t)).length;
    const secondary = words.filter(t => !direct.has(t) && extra.has(t)).length;
    if (primary + secondary >= Math.ceil(.65 * words.length) && (primary || secondary >= 2))
      score = Math.max(score, (primary * 60 + secondary * 30) / words.length);
    if (score) hits.push({doc, score});
  }
  return hits.sort((a,b) => b.score - a.score || a.doc.id.localeCompare(b.doc.id));
}

// Selection uses the first prediction, never a retry. Give due work priority and
// prefer topics with unresolved misses. Shrink small samples toward neutral so
// one mistake does not eclipse every other topic. Delayed checks weigh more.
export function choose(deck, history, now = Date.now(), shown = new Set()) {
  const available = deck.filter(d => d.prediction && !shown.has(d.id));
  const due = available.filter(d => history[d.id]?.due <= now)
    .sort((a,b) => history[a.id].due - history[b.id].due)[0];
  if (due) return {doc:due, reason:"Recall due"};
  const fresh = available.filter(d => !history[d.id]);
  const topics = new Map();
  for (const d of deck) {
    const r = history[d.id];
    if (!r) continue;
    const weight = (r.stage ? 2 : 1) / (1 + Math.max(0, now - r.at) / (7 * day));
    for (const tag of d.topics) {
      const stat = topics.get(tag) || {miss:1, total:2};
      stat.total += weight;
      if (!r.ok) stat.miss += weight;
      topics.set(tag, stat);
    }
  }
  function need(d) {
    const scores = d.topics.map(tag => topics.get(tag)).filter(Boolean);
    return scores.length ? Math.max(...scores.map(t => t.miss / t.total)) : .5;
  }
  const doc = fresh.sort((a,b) => need(b) - need(a))[0];
  return {doc, reason:doc && need(doc) > .5 ? "Try a related case" : "Predict the result"};
}

const day = 86400000;

// A fresh prediction starts the review clock. Early practice cannot advance it.
// Lock the first outcome until the next deadline, including across tabs.
export function update(previous, ok, recall, now = Date.now()) {
  if (previous && !(recall && previous.due <= now)) return previous;
  const stage = previous && ok ? Math.min(3, previous.stage + 1) : 0;
  return {at:now, first:previous?.first ?? ok, ok, stage, due:now + [1,3,7,14][stage] * day};
}
