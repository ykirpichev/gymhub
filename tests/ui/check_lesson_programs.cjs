// Run and edit the whole programs in C++ lessons. Run against a board seeded with the C++ course. No job reaches a machine.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");

const run = printed => `sum_input [cpp]  run mode: every case, outputs shown, nothing recorded\n\n── case 1/1: case 1\n  inputs:   text=''\n${printed}`;
const answers = [
  {ok:false, output:run("  stdout:\n  | 42\n  |   two  words\n  output:   '42'\n  expected: 'no numbers'\n  FAIL\n    the program printed '42'\n")},
  {ok:false, output:run("  stdout:\n  | before\n  CRASH\n    solution.cpp:4:5: runtime error: division by zero\n\n  The program stopped here; later cases did not run.\n")},
  {ok:false, output:"sum_input [cpp]  run mode: every case, outputs shown, nothing recorded\nsum_input  [cpp]  compile error\n  solution.cpp:1:20: error: 'x' was not declared\n"},
  {ok:false, output:"sum_input [cpp]  run mode: every case, outputs shown, nothing recorded\nsum_input  [cpp]  compile error\n  solution.cpp:1:10: fatal error: meta: No such file or directory\n"},
];

(async () => {
  const base = process.argv[2];
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(8000);
    const errors = [], sent = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.route("**/api/jobs", route => {
      sent.push(route.request().postDataJSON());
      return route.fulfill({json:{id:"program-" + sent.length}});
    });
    await page.route("**/api/jobs/program-*/events", route => {
      const event = JSON.stringify({action:"run", status:"done", ...answers[sent.length - 1]});
      return route.fulfill({contentType:"text/event-stream", body:`data: ${event}\n\n`});
    });
    await page.goto(base + "/#/gym/cpp/cpp_files");
    const program = page.locator(".lesson-program");
    await program.waitFor();
    assert.equal(await program.count(), 1); // fragments without a main have no buttons
    const original = await page.locator(".q-statement pre:has(+ .lesson-program)").textContent();
    const status = program.getByRole("status"), output = program.locator(".lp-output");
    const button = name => program.getByRole("button", {name, exact:true});

    await button("Run").click();
    await status.getByText("Output").waitFor();
    assert.equal(await output.textContent(), "42\n  two  words");
    assert.deepEqual(sent[0], {gym:"cpp", slug:"sum_input", lang:"cpp", action:"run", code:original,
      options:{cases:[{text:""}], only_custom:true}});

    await button("Edit").click();
    const editor = program.getByRole("textbox", {name:"Program"});
    assert.equal(await editor.inputValue(), original);
    await editor.fill("int main() { return 1 / 0; }");
    await editor.press("Control+Enter");
    await status.getByText("The program failed").waitFor();
    assert.equal(sent[1].code, "int main() { return 1 / 0; }");
    assert.equal(await output.textContent(), "before\n\nsolution.cpp:4:5: runtime error: division by zero");
    await button("Run").click();
    await output.getByText("'x' was not declared").waitFor();
    assert.equal(await output.textContent(), "solution.cpp:1:20: error: 'x' was not declared");
    await status.getByText("did not compile").waitFor();
    await button("Reset").click();
    assert.equal(await editor.inputValue(), original);
    assert.ok(await button("Reset").isHidden() && await output.isHidden());
    await button("Run").click();
    await status.getByText("needs a newer compiler").waitFor();

    await page.goto(base + "/#/gym/cpp/cpp_routes"); // a lesson without a program
    await page.getByText("Choose a route").waitFor();
    assert.equal(await program.count(), 0);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
