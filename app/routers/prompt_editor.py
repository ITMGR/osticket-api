"""
Browser editor for PromptGroup / Prompt records.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()


EDITOR_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Prompt Editor</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --line: #d9dee7;
      --text: #172033;
      --muted: #697386;
      --accent: #1d6fd6;
      --danger: #b42318;
      --ok: #067647;
      --shadow: 0 1px 2px rgba(16, 24, 40, 0.08);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    header {
      min-height: 56px;
      padding: 12px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }
    h1 {
      margin: 0;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0;
    }
    button, input, textarea, select {
      font: inherit;
    }
    button {
      min-height: 34px;
      border: 1px solid var(--line);
      background: #fff;
      color: var(--text);
      border-radius: 6px;
      padding: 7px 11px;
      cursor: pointer;
    }
    button.primary {
      border-color: var(--accent);
      background: var(--accent);
      color: #fff;
    }
    button.danger {
      color: var(--danger);
      border-color: #f0b8b2;
    }
    button:disabled {
      opacity: 0.55;
      cursor: not-allowed;
    }
    label {
      display: block;
      color: var(--muted);
      font-size: 12px;
      font-weight: 650;
      margin-bottom: 5px;
    }
    input, textarea, select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #fff;
      color: var(--text);
      padding: 8px 10px;
    }
    textarea {
      min-height: 220px;
      resize: vertical;
      line-height: 1.45;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
    }
    .api-key {
      display: grid;
      grid-template-columns: minmax(180px, 340px) auto;
      gap: 8px;
      align-items: end;
    }
    main {
      display: grid;
      grid-template-columns: minmax(260px, 340px) 1fr;
      gap: 16px;
      padding: 16px;
      min-height: calc(100vh - 57px);
    }
    aside, section {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      min-width: 0;
    }
    aside {
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .toolbar {
      display: flex;
      gap: 8px;
      padding: 12px;
      border-bottom: 1px solid var(--line);
    }
    .group-list {
      overflow: auto;
      padding: 8px;
    }
    .group-item {
      width: 100%;
      text-align: left;
      display: block;
      border: 1px solid transparent;
      background: transparent;
      padding: 9px 10px;
      border-radius: 6px;
      min-height: 42px;
    }
    .group-item.active {
      border-color: #b8d6ff;
      background: #eef6ff;
    }
    .group-name {
      font-size: 14px;
      font-weight: 700;
      overflow-wrap: anywhere;
    }
    .group-meta {
      color: var(--muted);
      font-size: 12px;
      margin-top: 2px;
    }
    .editor {
      padding: 14px;
      display: grid;
      gap: 14px;
      align-content: start;
    }
    .grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }
    .grid-3 {
      display: grid;
      grid-template-columns: 1fr 120px 120px;
      gap: 12px;
    }
    .row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .prompt-tabs {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      padding-bottom: 2px;
    }
    .prompt-tab.active {
      border-color: var(--accent);
      color: var(--accent);
    }
    .status {
      min-height: 20px;
      color: var(--muted);
      font-size: 13px;
    }
    .status.ok { color: var(--ok); }
    .status.err { color: var(--danger); }
    .empty {
      padding: 32px;
      color: var(--muted);
      text-align: center;
    }
    @media (max-width: 800px) {
      header { align-items: stretch; flex-direction: column; }
      .api-key { grid-template-columns: 1fr; }
      main { grid-template-columns: 1fr; }
      .grid-2, .grid-3 { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Prompt Editor</h1>
    <div class="api-key">
      <div>
        <label for="apiKey">X-API-Key</label>
        <input id="apiKey" type="password" autocomplete="off">
      </div>
      <button id="saveKey">Save</button>
    </div>
  </header>
  <main>
    <aside>
      <div class="toolbar">
        <button class="primary" id="newGroup">New group</button>
        <button id="reload">Reload</button>
      </div>
      <div class="group-list" id="groupList"></div>
    </aside>
    <section>
      <div id="editor" class="editor">
        <div class="empty">Select or create a prompt group.</div>
      </div>
    </section>
  </main>
  <script>
    const state = { groups: [], selectedGroupId: null, selectedPromptId: null };
    const apiKeyInput = document.getElementById("apiKey");
    const statusNode = document.createElement("div");
    statusNode.className = "status";

    apiKeyInput.value = localStorage.getItem("osticketApiKey") || "";
    document.getElementById("saveKey").onclick = () => {
      localStorage.setItem("osticketApiKey", apiKeyInput.value);
      setStatus("API key saved.", "ok");
    };
    document.getElementById("reload").onclick = loadGroups;
    document.getElementById("newGroup").onclick = createGroup;

    function headers() {
      const h = { "Content-Type": "application/json" };
      if (apiKeyInput.value) h["X-API-Key"] = apiKeyInput.value;
      return h;
    }

    async function api(path, options = {}) {
      const res = await fetch(path, { ...options, headers: { ...headers(), ...(options.headers || {}) } });
      const text = await res.text();
      let data = null;
      try { data = text ? JSON.parse(text) : null; } catch { data = text; }
      if (!res.ok) {
        const message = data && data.detail ? JSON.stringify(data.detail) : text || res.statusText;
        throw new Error(message);
      }
      return data;
    }

    function setStatus(message, kind = "") {
      statusNode.textContent = message || "";
      statusNode.className = "status " + kind;
    }

    async function loadGroups() {
      try {
        state.groups = await api("/api/prompt-groups");
        if (!state.groups.find(g => g.id === state.selectedGroupId)) {
          state.selectedGroupId = state.groups[0]?.id || null;
          state.selectedPromptId = state.groups[0]?.prompts[0]?.id || null;
        }
        render();
        setStatus("Loaded.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    async function createGroup() {
      const name = prompt("Prompt group name");
      if (!name) return;
      try {
        const group = await api("/api/prompt-groups", {
          method: "POST",
          body: JSON.stringify({ name, description: "", is_active: true, prompts: [] })
        });
        state.groups.push(group);
        state.selectedGroupId = group.id;
        state.selectedPromptId = null;
        render();
        setStatus("Group created.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    function selectedGroup() {
      return state.groups.find(g => g.id === state.selectedGroupId) || null;
    }

    function selectedPrompt(group) {
      return group?.prompts.find(p => p.id === state.selectedPromptId) || null;
    }

    function renderGroupList() {
      const list = document.getElementById("groupList");
      list.innerHTML = "";
      if (!state.groups.length) {
        list.innerHTML = '<div class="empty">No prompt groups.</div>';
        return;
      }
      for (const group of state.groups) {
        const btn = document.createElement("button");
        btn.className = "group-item" + (group.id === state.selectedGroupId ? " active" : "");
        btn.innerHTML = '<div class="group-name"></div><div class="group-meta"></div>';
        btn.querySelector(".group-name").textContent = group.name;
        btn.querySelector(".group-meta").textContent = `${group.prompts.length} prompts`;
        btn.onclick = () => {
          state.selectedGroupId = group.id;
          state.selectedPromptId = group.prompts[0]?.id || null;
          render();
        };
        list.appendChild(btn);
      }
    }

    function render() {
      renderGroupList();
      const editor = document.getElementById("editor");
      const group = selectedGroup();
      if (!group) {
        editor.innerHTML = '<div class="empty">Select or create a prompt group.</div>';
        return;
      }
      const prompt = selectedPrompt(group);
      editor.innerHTML = `
        <div class="grid-2">
          <div>
            <label>Group name</label>
            <input id="groupName">
          </div>
          <div>
            <label>Group active</label>
            <select id="groupActive">
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>
          </div>
        </div>
        <div>
          <label>Group description</label>
          <input id="groupDescription">
        </div>
        <div class="row">
          <button class="primary" id="saveGroup">Save group</button>
          <button class="danger" id="deleteGroup">Delete group</button>
        </div>
        <div class="prompt-tabs" id="promptTabs"></div>
        <div class="row">
          <button class="primary" id="newPrompt">New prompt</button>
          <button id="reloadLocal">Reload</button>
        </div>
        <div id="promptEditor"></div>
      `;
      document.getElementById("groupName").value = group.name;
      document.getElementById("groupDescription").value = group.description || "";
      document.getElementById("groupActive").value = String(group.is_active);
      document.getElementById("saveGroup").onclick = saveGroup;
      document.getElementById("deleteGroup").onclick = deleteGroup;
      document.getElementById("newPrompt").onclick = createPrompt;
      document.getElementById("reloadLocal").onclick = loadGroups;
      editor.appendChild(statusNode);
      renderPromptTabs(group);
      renderPromptEditor(group, prompt);
    }

    function renderPromptTabs(group) {
      const tabs = document.getElementById("promptTabs");
      tabs.innerHTML = "";
      for (const prompt of group.prompts) {
        const btn = document.createElement("button");
        btn.className = "prompt-tab" + (prompt.id === state.selectedPromptId ? " active" : "");
        btn.textContent = prompt.name || `Prompt ${prompt.id}`;
        btn.onclick = () => {
          state.selectedPromptId = prompt.id;
          render();
        };
        tabs.appendChild(btn);
      }
    }

    function renderPromptEditor(group, prompt) {
      const wrap = document.getElementById("promptEditor");
      if (!prompt) {
        wrap.innerHTML = '<div class="empty">No prompt selected.</div>';
        return;
      }
      wrap.innerHTML = `
        <div class="grid-3">
          <div>
            <label>Prompt name</label>
            <input id="promptName">
          </div>
          <div>
            <label>Role</label>
            <select id="promptRole">
              <option>system</option>
              <option>developer</option>
              <option>user</option>
              <option>assistant</option>
            </select>
          </div>
          <div>
            <label>Order</label>
            <input id="promptOrder" type="number">
          </div>
        </div>
        <div>
          <label>Content</label>
          <textarea id="promptContent"></textarea>
        </div>
        <div class="grid-2">
          <div>
            <label>Prompt active</label>
            <select id="promptActive">
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>
          </div>
        </div>
        <div class="row">
          <button class="primary" id="savePrompt">Save prompt</button>
          <button class="danger" id="deletePrompt">Delete prompt</button>
        </div>
      `;
      document.getElementById("promptName").value = prompt.name;
      document.getElementById("promptRole").value = prompt.role;
      document.getElementById("promptOrder").value = prompt.sort_order;
      document.getElementById("promptContent").value = prompt.content;
      document.getElementById("promptActive").value = String(prompt.is_active);
      document.getElementById("savePrompt").onclick = savePrompt;
      document.getElementById("deletePrompt").onclick = deletePrompt;
    }

    async function refreshSelectedGroup(groupId) {
      const group = await api(`/api/prompt-groups/${groupId}`);
      const index = state.groups.findIndex(g => g.id === group.id);
      if (index >= 0) state.groups[index] = group;
      else state.groups.push(group);
      return group;
    }

    async function saveGroup() {
      const group = selectedGroup();
      if (!group) return;
      try {
        await api(`/api/prompt-groups/${group.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            name: document.getElementById("groupName").value,
            description: document.getElementById("groupDescription").value,
            is_active: document.getElementById("groupActive").value === "true"
          })
        });
        await loadGroups();
        setStatus("Group saved.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    async function deleteGroup() {
      const group = selectedGroup();
      if (!group || !confirm(`Delete group "${group.name}"?`)) return;
      try {
        await api(`/api/prompt-groups/${group.id}`, { method: "DELETE" });
        state.selectedGroupId = null;
        state.selectedPromptId = null;
        await loadGroups();
        setStatus("Group deleted.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    async function createPrompt() {
      const group = selectedGroup();
      if (!group) return;
      const name = prompt("Prompt name");
      if (!name) return;
      try {
        const prompt = await api(`/api/prompt-groups/${group.id}/prompts`, {
          method: "POST",
          body: JSON.stringify({
            name,
            role: "system",
            content: "",
            sort_order: group.prompts.length,
            is_active: true
          })
        });
        const refreshed = await refreshSelectedGroup(group.id);
        state.selectedPromptId = prompt.id || refreshed.prompts.at(-1)?.id || null;
        render();
        setStatus("Prompt created.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    async function savePrompt() {
      const group = selectedGroup();
      const prompt = selectedPrompt(group);
      if (!prompt) return;
      try {
        await api(`/api/prompts/${prompt.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            name: document.getElementById("promptName").value,
            role: document.getElementById("promptRole").value,
            content: document.getElementById("promptContent").value,
            sort_order: Number(document.getElementById("promptOrder").value || 0),
            is_active: document.getElementById("promptActive").value === "true"
          })
        });
        await refreshSelectedGroup(group.id);
        render();
        setStatus("Prompt saved.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    async function deletePrompt() {
      const group = selectedGroup();
      const prompt = selectedPrompt(group);
      if (!group || !prompt || !confirm(`Delete prompt "${prompt.name}"?`)) return;
      try {
        await api(`/api/prompts/${prompt.id}`, { method: "DELETE" });
        const refreshed = await refreshSelectedGroup(group.id);
        state.selectedPromptId = refreshed.prompts[0]?.id || null;
        render();
        setStatus("Prompt deleted.", "ok");
      } catch (err) {
        setStatus(err.message, "err");
      }
    }

    loadGroups();
  </script>
</body>
</html>
"""


@router.get("/prompt-editor", response_class=HTMLResponse)
async def prompt_editor():
    return HTMLResponse(EDITOR_HTML)
