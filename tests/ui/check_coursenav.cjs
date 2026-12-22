// Course navigation on exercise pages (gymhub/board/static/coursenav.js), in headless Chromium.
//
//   node tests/ui/check_coursenav.cjs <base url> <gym id> <first slug> <second slug> <third slug>
//
// Opens the second exercise and checks: Prev and Next name the first and third, "]" and "[" step
// along the course, the Contents drawer lists the exercises with the current one marked, and picking
// one there opens it and closes the drawer. Prints one JSON object {"problems": [...]}; exit code 2
// when the browser could not run.

const { chromium } = require("playwright");

async function main() {
  const [base, gym, first, second, third] = process.argv.slice(2);
  const problems = [];
  const browser = await chromium.launch();
  const page = await browser.newPage();
  page.on("pageerror", (error) => problems.push(`page error: ${error.message}`));
  page.on("console", (message) => message.type() === "error" && problems.push(`console error: ${message.text()}`));
  const href = (slug) => `#/gym/${encodeURIComponent(gym)}/${encodeURIComponent(slug)}`;
  // The bar of this exercise's page, not the one of the page before it.
  const nav = (slug) => page.waitForFunction((want) => document.querySelector(".course-nav.cn-top") && location.hash === want
    && document.querySelector("#course-toc .toc-item.current")?.getAttribute("href") === want, href(slug), { timeout: 15000 });
  const at = (slug, what) => nav(slug).catch(() => problems.push(`${what}: not on ${slug} with its course navigation`));
  const notTyping = () => page.evaluate(() => document.activeElement?.blur());

  await page.goto(`${base}/${href(second)}`, { waitUntil: "load" });
  await at(second, "opening the page");
  const opening = page.locator(".chapter-opening");
  if (await opening.count()) problems.push("deep link repeats the chapter introduction");
  const links = await page.evaluate(() => ({
    prev: document.querySelector(".cn-top .cn-prev")?.getAttribute("href"),
    next: document.querySelector(".cn-top .cn-next")?.getAttribute("href"),
    where: document.querySelector(".cn-where")?.textContent || "",
  }));
  if (links.prev !== href(first)) problems.push(`Previous goes to ${links.prev}, not ${href(first)}`);
  if (links.next !== href(third)) problems.push(`Next goes to ${links.next}, not ${href(third)}`);
  if (!/\b2 of \d+/.test(links.where)) problems.push(`position reads "${links.where}"`);

  await notTyping();
  await page.keyboard.press("]");
  await at(third, "]");
  if (gym === "ml-fundamentals" && await opening.count()) problems.push("opening repeated on the next question");
  await notTyping();
  await page.keyboard.press("[");
  await at(second, "[");

  await page.click(".cn-toc-button");
  const toc = await page.evaluate(() => {
    const drawer = document.querySelector("#course-toc");
    const box = drawer?.getBoundingClientRect();
    return {
      shown: Boolean(drawer && !drawer.classList.contains("hidden") && box.width > 0),
      items: [...document.querySelectorAll("#course-toc .toc-item")].map((item) => item.getAttribute("href")),
      current: document.querySelector("#course-toc .toc-item.current")?.getAttribute("href"),
    };
  });
  if (!toc.shown) problems.push("Contents did not open");
  for (const slug of [first, second, third]) if (!toc.items.includes(href(slug))) problems.push(`Contents does not list ${slug}`);
  if (toc.current !== href(second)) problems.push(`Contents marks ${toc.current} as current`);
  await page.click(`#course-toc .toc-item[href="${href(first)}"]`).catch(() => problems.push("could not pick an exercise in Contents"));
  await at(first, "Contents");
  const prevOnFirst = await page.$(".cn-top .cn-prev[href]");
  if (prevOnFirst) problems.push("the first exercise has a Previous link");
  const drawerOpen = await page.evaluate(() => !document.querySelector("#course-toc")?.classList.contains("hidden"));
  if (drawerOpen) problems.push("Contents stayed open after picking an exercise");

  if (gym === "ml-fundamentals") {
    if (!await page.locator(".toc-track[open] .track-summary").count()) problems.push("chapter context missing in Contents");
    const last = toc.items.at(-1).split("/").pop();
    await page.goto(`${base}/${href(last)}`);
    await at(last, "closing the course");
    if (!await page.locator(".course-reflection").isVisible()) problems.push("final reflection is missing");
  }

  await browser.close();
  console.log(JSON.stringify({ problems }));
}

main().catch((error) => {
  console.error(error);
  process.exit(2);
});
