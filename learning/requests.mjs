import {rank, terms} from "../gymhub/board/static/discovery.mjs";

// Rebuild from the current snapshot. No request text or identity in the output.
// The issue number links reviewers back to the original request and consent.
const form = /^### Skill\s+([^\r\n]{3,180})\s+### Format\s+(Lesson|Exercise|Paper|Any)\s+### Permission\s+- \[[xX]\] I agree to public processing of this request\.$/;

export function triage(issues, docs, research = []) {
  const groups = new Map();
  const seen = new Set();
  for (const issue of issues) {
    if (issue.state !== "open" || issue.pull_request || issue.user?.type !== "User" ||
        !Number.isSafeInteger(issue.number) || seen.has(issue.number) ||
        typeof issue.body !== "string" || issue.body.length > 512) continue;
    const match = form.exec(issue.body.trim());
    if (!match || !/^[\p{L}\p{N} .,+?'-]+$/u.test(match[1]) || /(?:\d[ -]?){7}|https?|www\.|\w{36}/i.test(match[1])) continue;
    const [,goal,format] = match;
    const words = terms(goal);
    if (!words.length) continue;
    seen.add(issue.number);
    const pool = docs.filter(d => format === "Any" || format === d.format);
    const candidates = rank(goal, pool).slice(0,3).map(({doc,score}) => ({id:doc.id, score}));
    const verified = candidates[0]?.score >= 110 && candidates[0].score !== candidates[1]?.score;
    const action = verified ? "verify-link" : candidates.length ? "review-match" : "investigate-gap";
    // Different phrasings of an approved resolution share a group. A weak
    // match must never hide an unresolved goal in an existing course.
    const key = (verified ? candidates[0].id : words.sort().join(" ")) + "/" + format;
    if (!groups.has(key)) {
      const group = {format, action, candidates, issues:[]};
      if (!verified && research.length)
        group.relatedPapers = rank(goal, research).slice(0,3).map(({doc}) => doc.arxiv);
      groups.set(key, group);
    }
    groups.get(key).issues.push(issue.number);
  }
  return [...groups.values()].sort((a,b) => b.issues.length - a.issues.length);
}
