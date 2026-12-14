"use strict";

const roundCoach = (() => {
  function mount(form, input) {
    const tools = document.createElement("div");
    tools.className = "viz-controls";
    const note = document.createElement("p");
    note.className = "small muted";
    note.setAttribute("aria-live", "polite");
    input.before(tools, note);
    const actions = [
      ["Guiding question", "Ask me one question that helps me find the first step. Wait for my answer."],
      ["Smaller example", "Show the idea with a smaller example using different values. Leave the original question for me."],
      ["One hint", "Give me just one hint about the next step. Leave out the answer and solution code."],
      ["Preview my code", "Review my code. Point to one possible bug or edge case and ask how I would test it. Leave the fix to me."]
    ];
    for (const [label, prompt] of actions) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.onclick = () => {
        if (input.readOnly) return;
        const code = label === "Preview my code";
        const draft = input.value.trim();
        const snippet = code ? state.editor?.getValue() || "" : "";
        const text = [prompt, draft, snippet].filter(Boolean).join("\n\n");
        if (text.length > input.maxLength) {
          note.textContent = "Too long to add. Paste a shorter excerpt into the message (2,000 characters total).";
        } else {
          input.value = text;
          input.rows = code ? 8 : 4;
          note.textContent = code ? (snippet ? "Review the copy below. " : "Paste your code below. ") +
            "Remove secrets and personal information before sending." : "Edit the prompt or add what you’ve tried.";
        }
        input.focus();
      };
      tools.append(button);
    }
    const stop = document.createElement("button");
    stop.type = "button";
    stop.textContent = "Stop reply";
    stop.hidden = true;
    form.querySelector(".scratch-bar").append(stop);
    let request;
    state.disposers.push(() => request?.abort());
    stop.onclick = () => request?.abort();
    return {
      start() {
        note.textContent = "";
        tools.hidden = true;
        stop.hidden = false;
        request = new AbortController();
        return request.signal;
      },
      finish() {
        request = null;
        stop.hidden = true;
        tools.hidden = false;
      }
    };
  }
  return {mount};
})();
