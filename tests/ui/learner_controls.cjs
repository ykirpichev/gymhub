// The same learner actions are available in the compact and full layouts.
async function feedback(page, action = "Report a problem") {
  const launch = page.getByRole("button", {name:"Feedback", exact:true});
  if (!await launch.isVisible()) await page.locator(".user-menu summary").click();
  await launch.click();
  await page.locator(".feedback-choice").getByRole("button", {name:action}).click();
}

async function openRefresher(page) {
  const button = page.locator("[data-quick-refresher]");
  await button.waitFor({state:"attached"});
  if (await page.locator("#more-menu [data-quick-refresher]").count()) {
    await page.locator("#more-menu summary").click();
  }
  await page.getByRole("button", {name:"Quick refresher", exact:true}).click();
}

module.exports = {feedback, openRefresher};
