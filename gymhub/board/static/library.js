"use strict";

// Keep the HTML readable if the optional math and diagram libraries don't load.
if (window.marked && window.DOMPurify && typeof md === "function") {
  for (const block of document.querySelectorAll("[data-markdown]")) {
    block.innerHTML = md(block.dataset.markdown);
  }
}
if (typeof drawDiagrams === "function") drawDiagrams();

const search = document.querySelector(".public-library input[type=search]");
if (search) {
  const cards = Array.from(document.querySelectorAll("[data-search]"));
  search.hidden = false;
  search.oninput = () => {
    const words = search.value.trim().toLowerCase().split(/\s+/);
    for (const card of cards) {
      const text = card.textContent.toLowerCase();
      card.hidden = !words.every(word => text.includes(word));
    }
    search.nextElementSibling.hidden = cards.some(card => !card.hidden);
  };
  search.oninput();
}
