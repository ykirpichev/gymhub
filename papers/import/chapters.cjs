// Extract the pinned PDFs locally. No remote fetches or inference.
const fs = require("node:fs");
const path = require("node:path");
const {createHash} = require("node:crypto");
const {outline, extract} = require("../../gymhub/board/static/paper-chapters.js");

async function prepare(pdfjs, root, file) {
  const version = path.basename(file, ".pdf");
  if (!/^\d{4}\.\d{4,5}v[1-9]\d*$/.test(version)) throw Error("Expected a revision in "+file);
  const target = path.join(root, version+".json");
  const data = new Uint8Array(fs.readFileSync(file));
  const sha256 = createHash("sha256").update(data).digest("hex");
  if (fs.existsSync(target)) {
    if (JSON.parse(fs.readFileSync(target)).sha256 !== sha256) throw Error("Changed PDF "+version);
    return;
  }
  const task = pdfjs.getDocument({data, isEvalSupported:false, verbosity:0});
  try {
    const doc = await task.promise;
    const tree = await outline(doc);
    const sections = [];
    // Decode each page only once, even for sections sharing a page.
    const pages = new Map();
    const reader = {numPages:doc.numPages, async getPage(i) {
      if (!pages.has(i)) {
        const page = await doc.getPage(i), content = await page.getTextContent();
        pages.set(i, {getViewport:opts=>page.getViewport(opts), getTextContent:()=>content});
      }
      return pages.get(i);
    }};
    async function visit(nodes, boundary) {
      for (const [i,item] of nodes.entries()) {
        const end = nodes[i+1] || boundary;
        const {excerpt} = await extract(reader,item,end);
        sections.push(excerpt.toWellFormed());
        await visit(item.children,end);
      }
    }
    await visit(tree);
    fs.writeFileSync(target, JSON.stringify({version,sha256,tree,sections}), {flag:"wx"});
    console.log(version, doc.numPages, "pages,", sections.length, "sections");
  } finally { await task.destroy(); }
}

async function main() {
  const [root,...files] = process.argv.slice(2);
  if (!files.length) throw Error("Usage: node chapters.cjs RUN/sources PDF...");
  const pdfjs = await import(require.resolve("pdfjs-dist/legacy/build/pdf.mjs"));
  if (pdfjs.version!=="5.4.624") throw Error("Use the same PDF.js version as paper-scroll.js");
  fs.mkdirSync(root, {recursive:true,mode:0o700});
  for (const file of files) {
    try { await prepare(pdfjs,root,file); }
    catch (e) { console.error(file,e); process.exitCode=1; }
  }
}
main().catch(e=>{ console.error(e); process.exitCode=1; });
