"""
Browser runner for /api/ai-agent.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()


RUNNER_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AI Agent Runner</title>
  <style>
    :root {
      --bg: #f6f7f9;
      --panel: #fff;
      --line: #d9dee7;
      --text: #172033;
      --muted: #697386;
      --accent: #1d6fd6;
      --danger: #b42318;
      --ok: #067647;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    header {
      padding: 12px 20px;
      min-height: 56px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }
    h1 { margin: 0; font-size: 18px; letter-spacing: 0; }
    main {
      display: grid;
      grid-template-columns: minmax(280px, 390px) 1fr;
      gap: 16px;
      padding: 16px;
    }
    section, aside {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      min-width: 0;
    }
    .panel { padding: 14px; display: grid; gap: 12px; }
    label {
      display: block;
      color: var(--muted);
      font-size: 12px;
      font-weight: 650;
      margin-bottom: 5px;
    }
    input, textarea, button {
      font: inherit;
    }
    input, textarea {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 8px 10px;
    }
    textarea {
      min-height: 120px;
      resize: vertical;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
      line-height: 1.45;
    }
    button {
      min-height: 34px;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #fff;
      padding: 7px 11px;
      cursor: pointer;
    }
    button.primary {
      border-color: var(--accent);
      background: var(--accent);
      color: #fff;
    }
    .key-row {
      display: grid;
      grid-template-columns: minmax(180px, 340px) auto;
      gap: 8px;
      align-items: end;
    }
    .group {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
      display: grid;
      gap: 6px;
    }
    .group-title {
      display: flex;
      gap: 8px;
      align-items: center;
      font-weight: 700;
    }
    .prompt-list {
      margin: 0;
      padding-left: 24px;
      color: var(--muted);
      font-size: 13px;
    }
    .prompt-list li {
      margin: 4px 0;
    }
    .prompt-choice {
      display: inline-flex;
      gap: 6px;
      align-items: center;
      color: var(--muted);
    }
    .prompt-choice input {
      width: auto;
    }
    .row {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    .status {
      min-height: 20px;
      color: var(--muted);
      font-size: 13px;
    }
    .status.ok { color: var(--ok); }
    .status.err { color: var(--danger); }
    .step {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
      margin-bottom: 10px;
    }
    .step h3 {
      font-size: 14px;
      margin: 0 0 8px;
      letter-spacing: 0;
    }
    .output {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      background: #fff;
      overflow: auto;
    }
    @media (max-width: 850px) {
      header { align-items: stretch; flex-direction: column; }
      main { grid-template-columns: 1fr; }
      .key-row { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>AI Agent Runner</h1>
    <div class="key-row">
      <div>
        <label for="apiKey">X-API-Key</label>
        <input id="apiKey" type="password" autocomplete="off">
      </div>
      <button id="saveKey">Save</button>
    </div>
  </header>
  <main>
    <aside class="panel">
      <div>
        <label for="ticketId">Ticket ID</label>
        <input id="ticketId" type="number" min="1" placeholder="2">
      </div>
      <div>
        <label for="extraInstruction">Extra instruction</label>
        <textarea id="extraInstruction" placeholder="Optional instruction appended only when no group is selected."></textarea>
      </div>
      <div class="row">
        <label class="row"><input id="execute" type="checkbox"> Write final reply to ticket</label>
      </div>
      <div class="row">
        <button class="primary" id="run">Run agent</button>
        <button id="reload">Reload groups</button>
      </div>
      <div class="status" id="status"></div>
    </aside>
    <section class="panel">
      <div>
        <label>Active instruction groups</label>
        <div id="groups"></div>
        <div class="status">Final reply uses the selected prompt output. If none is selected, API uses the last executed prompt.</div>
      </div>
      <div>
        <label>Final output</label>
        <div class="output" id="finalOutput"></div>
      </div>
      <div>
        <label>Steps</label>
        <div id="steps"></div>
      </div>
    </section>
  </main>
  <script>
    const apiKey = document.getElementById("apiKey");
    const statusNode = document.getElementById("status");
    const groupsNode = document.getElementById("groups");
    const stepsNode = document.getElementById("steps");
    const finalNode = document.getElementById("finalOutput");
    let groups = [];

    apiKey.value = localStorage.getItem("osticketApiKey") || "";
    document.getElementById("saveKey").onclick = () => {
      localStorage.setItem("osticketApiKey", apiKey.value);
      setStatus("API key saved.", "ok");
    };
    document.getElementById("reload").onclick = loadGroups;
    document.getElementById("run").onclick = runAgent;

    function setStatus(message, kind = "") {
      statusNode.textContent = message || "";
      statusNode.className = "status " + kind;
    }

    function headers() {
      const h = { "Content-Type": "application/json" };
      if (apiKey.value) h["X-API-Key"] = apiKey.value;
      return h;
    }

    async function api(path, options = {}) {
      const res = await fetch(path, { ...options, headers: { ...headers(), ...(options.headers || {}) } });
      const text = await res.text();
      let data = null;
      try { data = text ? JSON.parse(text) : null; } catch { data = text; }
      if (!res.ok) {
        const detail = data && data.detail ? JSON.stringify(data.detail) : text || res.statusText;
        throw new Error(detail);
      }
      return data;
    }

    async function loadGroups() {
      try {
        groups = (await api("/api/prompt-groups")).filter(group => group.is_active);
        renderGroups();
        setStatus("Groups loaded.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    function renderGroups() {
      groupsNode.innerHTML = "";
      if (!groups.length) {
        groupsNode.innerHTML = '<div class="status">No active groups.</div>';
        return;
      }
      for (const group of groups) {
        const activePrompts = group.prompts.filter(prompt => prompt.is_active);
        const div = document.createElement("div");
        div.className = "group";
        div.innerHTML = `
          <div class="group-title">
            <input type="checkbox" value="${group.id}">
            <span></span>
          </div>
          <ol class="prompt-list"></ol>
        `;
        div.querySelector("span").textContent = group.name;
        const list = div.querySelector("ol");
        for (const prompt of activePrompts) {
          const item = document.createElement("li");
          const label = document.createElement("label");
          label.className = "prompt-choice";
          const radio = document.createElement("input");
          radio.type = "radio";
          radio.name = "finalPrompt";
          radio.value = prompt.id;
          const text = document.createElement("span");
          text.textContent = `${prompt.sort_order}: ${prompt.name} (${prompt.role})`;
          label.appendChild(radio);
          label.appendChild(text);
          item.appendChild(label);
          list.appendChild(item);
        }
        if (!activePrompts.length) {
          const item = document.createElement("li");
          item.textContent = "No active prompts";
          list.appendChild(item);
        }
        groupsNode.appendChild(div);
      }
    }

    function selectedGroupIds() {
      return [...groupsNode.querySelectorAll("input[type=checkbox]:checked")]
        .map(input => Number(input.value));
    }

    function selectedFinalPromptId(groupIds) {
      const radio = groupsNode.querySelector("input[name=finalPrompt]:checked");
      if (!radio) return null;
      const promptId = Number(radio.value);
      for (const group of groups) {
        if (!groupIds.includes(group.id)) continue;
        if (group.prompts.some(prompt => prompt.id === promptId && prompt.is_active)) {
          return promptId;
        }
      }
      return null;
    }

    async function runAgent() {
      const ticketId = Number(document.getElementById("ticketId").value);
      if (!ticketId) {
        setStatus("Ticket ID is required.", "err");
        return;
      }
      const groupIds = selectedGroupIds();
      const payload = {
        ticket_id: ticketId,
        execute: document.getElementById("execute").checked,
        prompt_group_ids: groupIds,
        final_prompt_id: selectedFinalPromptId(groupIds),
        instruction: document.getElementById("extraInstruction").value || null
      };
      setStatus("Running...", "");
      finalNode.innerHTML = "";
      stepsNode.innerHTML = "";
      try {
        const result = await api("/api/ai-agent", {
          method: "POST",
          body: JSON.stringify(payload)
        });
        finalNode.innerHTML = result.body;
        stepsNode.innerHTML = "";
        for (const step of result.steps || []) {
          const div = document.createElement("div");
          div.className = "step";
          div.innerHTML = `<h3></h3><div class="output"></div>`;
          div.querySelector("h3").textContent =
            `${step.group_name || "default"} / ${step.prompt_name} (${step.role})`;
          div.querySelector(".output").innerHTML = step.output;
          stepsNode.appendChild(div);
        }
        setStatus(
          result.executed ? `Written to ticket as entry ${result.entry_id}.` : "Preview generated.",
          "ok"
        );
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    loadGroups();
  </script>
</body>
</html>
"""


@router.get("/ai-agent-runner", response_class=HTMLResponse)
async def ai_agent_runner():
    return HTMLResponse(RUNNER_HTML)
