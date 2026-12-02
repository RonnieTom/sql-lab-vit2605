const STORE_KEY = "sqllab-v2";
const LEVEL = { 1: "简单", 2: "普通", 3: "进阶" };
const LEVEL_CLASS = { 1: "easy", 2: "mid", 3: "hard" };
const CATEGORY_ORDER = ["select", "where", "sort", "agg", "group", "join", "sub", "fun", "insert", "update", "delete", "ddl", "constraint", "alter", "view", "index", "txn", "mix"];
const KEYWORDS = ["SELECT", "FROM", "WHERE", "GROUP", "BY", "ORDER", "HAVING", "INSERT", "INTO", "VALUES", "UPDATE", "SET", "DELETE", "CREATE", "TABLE", "ALTER", "DROP", "INDEX", "VIEW", "JOIN", "LEFT", "INNER", "RIGHT", "ON", "AND", "OR", "NOT", "NULL", "IS", "IN", "LIKE", "BETWEEN", "DISTINCT", "AS", "LIMIT", "PRIMARY", "KEY", "FOREIGN", "REFERENCES", "UNIQUE", "CHECK", "DEFAULT", "BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "COUNT", "SUM", "AVG", "MIN", "MAX", "ROUND", "IFNULL", "AUTOINCREMENT", "INTEGER", "TEXT", "REAL", "COLUMN", "RENAME", "ADD", "UNION", "CASE", "WHEN", "THEN", "ELSE", "END", "EXISTS", "ASC", "DESC", "WITH"];

const state = {
  bank: null,
  questions: [],
  filtered: [],
  current: null,
  editor: null,
  db: null,
  snapshot: null,
  schema: [],
  solved: new Set(),
  drafts: {},
  builds: {},
  hintLevel: {},
  showAnswer: {},
  autocomplete: true,
  mode: "type",
  problemTab: "desc",
  outcome: null,
  showExpected: false,
  activeTable: null,
  panel: "result",
  loading: false,
  buildPool: [],
  buildAnswer: [],
  dragId: null,
  theme: "dark",
  mobileView: "work",
  filterCategory: "all",
  overlayTimer: null,
};

function openOverlay(id) {
  const el = document.getElementById(id);
  if (!el) return;
  if (state.overlayTimer) {
    clearTimeout(state.overlayTimer);
    state.overlayTimer = null;
  }
  el.hidden = false;
  el.classList.add("is-animating");
  el.setAttribute("aria-hidden", "false");
  requestAnimationFrame(() => {
    requestAnimationFrame(() => el.classList.add("is-open"));
  });
  if (id === "picker") {
    const btn = document.getElementById("open-picker");
    if (btn) btn.setAttribute("aria-expanded", "true");
  }
}

function closeOverlay(id) {
  const el = document.getElementById(id);
  if (!el || el.hidden) return;
  el.classList.remove("is-open");
  el.setAttribute("aria-hidden", "true");
  if (id === "picker") {
    const btn = document.getElementById("open-picker");
    if (btn) btn.setAttribute("aria-expanded", "false");
  }
  const finish = () => {
    el.hidden = true;
    el.classList.remove("is-animating");
    state.overlayTimer = null;
  };
  if (state.overlayTimer) clearTimeout(state.overlayTimer);
  state.overlayTimer = setTimeout(finish, 280);
}

function currentTheme() {
  return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
}

function applyTheme(theme, persist) {
  state.theme = theme === "light" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", state.theme);
  const button = document.getElementById("theme-toggle");
  const label = button && button.querySelector(".theme-label");
  if (label) label.textContent = state.theme === "dark" ? "白昼" : "黑夜";
  else if (button) button.textContent = state.theme === "dark" ? "白昼" : "黑夜";
  if (window.monaco && state.editor) {
    monaco.editor.setTheme(state.theme === "dark" ? "vs-dark" : "vs");
  }
  if (persist !== false) {
    try { localStorage.setItem("sqllab-theme", state.theme); } catch (error) {}
    saveStore();
  }
}

function setThemeRevealOrigin(el) {
  const root = document.documentElement;
  const rect = el.getBoundingClientRect();
  const x = rect.left + rect.width / 2;
  const y = rect.top + rect.height / 2;
  const radius = Math.hypot(
    Math.max(x, window.innerWidth - x),
    Math.max(y, window.innerHeight - y)
  );
  root.style.setProperty("--theme-x", x.toFixed(1) + "px");
  root.style.setProperty("--theme-y", y.toFixed(1) + "px");
  root.style.setProperty("--theme-r", Math.ceil(radius) + "px");
}

function toggleThemeAnimated() {
  const next = currentTheme() === "dark" ? "light" : "dark";
  const button = document.getElementById("theme-toggle");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!button || reduce || typeof document.startViewTransition !== "function") {
    applyTheme(next);
    return;
  }
  setThemeRevealOrigin(button);
  const transition = document.startViewTransition(() => {
    applyTheme(next);
  });
  if (transition && transition.finished) {
    transition.finished.catch(() => {});
  }
}

function loadStore() {
  try {
    const raw = JSON.parse(localStorage.getItem(STORE_KEY) || localStorage.getItem("sqllab-v1") || "{}");
    state.solved = new Set(raw.solved || []);
    state.drafts = raw.drafts || {};
    state.builds = raw.builds || {};
    state.autocomplete = raw.autocomplete !== false;
    state.mode = raw.mode === "build" ? "build" : "type";
    state.currentId = raw.current || null;
    state.sidebarWidth = raw.sidebar || 400;
    state.panelHeight = raw.panel || 240;
    state.theme = raw.theme === "light" || raw.theme === "dark" ? raw.theme : currentTheme();
  } catch (error) {
    state.solved = new Set();
    state.drafts = {};
    state.builds = {};
    state.theme = currentTheme();
  }
}

function saveStore() {
  localStorage.setItem(STORE_KEY, JSON.stringify({
    solved: [...state.solved],
    drafts: state.drafts,
    builds: state.builds,
    autocomplete: state.autocomplete,
    mode: state.mode,
    theme: state.theme,
    current: state.current && state.current.id,
    sidebar: state.sidebarWidth,
    panel: state.panelHeight,
  }));
}

function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function promptHtml(text) {
  return esc(text)
    .split(/\n{2,}/)
    .map((block) => "<p>" + block.replace(/\n/g, "<br>") + "</p>")
    .join("")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}

function setupSql(question) {
  const base = state.bank.setups[question.setup] || "SELECT 1;";
  return question.extra ? base + "\n" + question.extra : base;
}

function bootFail(message) {
  document.getElementById("boot-text").textContent = message;
}

async function boot() {
  loadStore();
  if (location.protocol === "file:") {
    bootFail("请使用 start.bat 或打开 GitHub Pages 地址，不要直接双击 index.html。");
    return;
  }
  const params = new URLSearchParams(location.search);
  try {
    const [bank] = await Promise.all([
      fetch("data/questions.json").then((res) => {
        if (!res.ok) throw new Error("读不到题库");
        return res.json();
      }),
      SqlLab.init((file) => "vendor/sqljs/" + file),
    ]);
    state.bank = bank;
    state.questions = bank.questions;
    if (params.has("selftest")) {
      await selfTest();
      return;
    }
    await mountEditor();
    document.getElementById("boot").hidden = true;
    document.getElementById("app").hidden = false;
    document.getElementById("ac-toggle").checked = state.autocomplete;
    applyTheme(state.theme, false);
    fillFilters();
    bind();
    applyMode();
    applyResponsiveLayout();
    const initial = state.questions.find((q) => q.id === state.currentId) || state.questions[0];
    selectQuestion(initial.id);
  } catch (error) {
    bootFail("启动失败：" + error.message);
  }
}

function mountEditor() {
  return new Promise((resolve, reject) => {
    require.config({ paths: { vs: "vendor/monaco/min/vs" } });
    require(["vs/editor/editor.main"], () => {
      state.editor = monaco.editor.create(document.getElementById("editor"), {
        value: "",
        language: "sql",
        theme: currentTheme() === "dark" ? "vs-dark" : "vs",
        fontFamily: "Cascadia Mono, Consolas, Courier New, monospace",
        fontSize: 14,
        lineHeight: 22,
        minimap: { enabled: false },
        automaticLayout: true,
        tabSize: 2,
        glyphMargin: false,
        smoothScrolling: false,
        cursorBlinking: "solid",
        renderLineHighlight: "line",
        padding: { top: 8 },
        scrollBeyondLastLine: false,
        overviewRulerLanes: 0,
        hideCursorInOverviewRuler: true,
        tabCompletion: "on",
        quickSuggestions: true,
        suggestOnTriggerCharacters: true,
        wordBasedSuggestions: "currentDocument",
        acceptSuggestionOnEnter: "on",
      });
      monaco.languages.registerCompletionItemProvider("sql", {
        triggerCharacters: [".", " "],
        provideCompletionItems(model, position) {
          if (!state.autocomplete || state.mode !== "type") return { suggestions: [] };
          const word = model.getWordUntilPosition(position);
          const range = new monaco.Range(position.lineNumber, word.startColumn, position.lineNumber, word.endColumn);
          const seen = new Set();
          const suggestions = [];
          function add(label, kind, detail) {
            const key = label.toLowerCase();
            if (seen.has(key)) return;
            seen.add(key);
            suggestions.push({ label, kind, detail, insertText: label, range });
          }
          KEYWORDS.forEach((word) => add(word, monaco.languages.CompletionItemKind.Keyword, "关键字"));
          state.schema.forEach((table) => {
            add(table.name, monaco.languages.CompletionItemKind.Class, "资料表");
            table.columns.forEach((col) => add(col.name, monaco.languages.CompletionItemKind.Field, table.name));
          });
          return { suggestions };
        },
      });
      state.editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, runCode);
      state.editor.addCommand(monaco.KeyMod.Shift | monaco.KeyCode.Enter, runByShortcut);
      document.getElementById("editor").addEventListener("keydown", (event) => {
        if (event.key !== "Enter" || !event.shiftKey || event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return;
        event.preventDefault();
        event.stopPropagation();
        runByShortcut();
      }, true);
      document.addEventListener("keydown", (event) => {
        if (!event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.isComposing || event.code !== "KeyN") return;
        if (!state.current) return;
        event.preventDefault();
        move(1);
      }, true);
      state.editor.onDidChangeModelContent(() => {
        if (state.loading || !state.current || state.mode !== "type") return;
        state.drafts[state.current.id] = state.editor.getValue();
        saveStore();
      });
      state.editor.onDidChangeCursorPosition((event) => {
        document.getElementById("status-pos").textContent = "Ln " + event.position.lineNumber + ", Col " + event.position.column;
      });
      applyAutocomplete();
      resolve();
    }, reject);
  });
}

function applyAutocomplete() {
  const on = state.autocomplete;
  if (!state.editor) return;
  state.editor.updateOptions({
    tabCompletion: on ? "on" : "off",
    quickSuggestions: on,
    suggestOnTriggerCharacters: on,
    wordBasedSuggestions: on ? "currentDocument" : "off",
    acceptSuggestionOnEnter: on ? "on" : "off",
    parameterHints: { enabled: on },
  });
  document.getElementById("status-ac").textContent = "Tab 补全: " + (on ? "开" : "关");
}

function fillFilters() {
  const host = document.getElementById("filter-category");
  const labels = new Map(state.questions.map((q) => [q.category, q.categoryLabel]));
  const chips = [["all", "全部"]].concat(
    CATEGORY_ORDER.filter((key) => labels.has(key)).map((key) => {
      const count = state.questions.filter((q) => q.category === key).length;
      return [key, labels.get(key) + " " + count];
    })
  );
  host.innerHTML = chips.map(([value, label]) => `
    <button type="button" class="cat-chip ${state.filterCategory === value ? "active" : ""}" data-value="${value}" role="option" aria-selected="${state.filterCategory === value}">
      ${esc(label)}
    </button>`).join("");
  host.querySelectorAll(".cat-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      state.filterCategory = chip.dataset.value;
      host.querySelectorAll(".cat-chip").forEach((item) => {
        const on = item.dataset.value === state.filterCategory;
        item.classList.toggle("active", on);
        item.setAttribute("aria-selected", on ? "true" : "false");
      });
      renderList();
      chip.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" });
    });
  });
}

function bind() {
  document.getElementById("search").addEventListener("input", renderList);
  document.getElementById("filter-status").addEventListener("change", renderList);
  document.getElementById("filter-level").addEventListener("change", renderList);
  document.getElementById("run").addEventListener("click", runCode);
  document.getElementById("reset-db").addEventListener("click", () => {
    loadDatabase(state.current);
    document.getElementById("status-text").textContent = "资料库已重置";
  });
  document.getElementById("reset-code").addEventListener("click", () => {
    if (state.mode === "type") {
      delete state.drafts[state.current.id];
      setEditor(state.current.starter);
    } else {
      delete state.builds[state.current.id];
      initBuilder(true);
    }
    saveStore();
  });
  document.getElementById("next-todo").addEventListener("click", () => {
    const list = state.filtered.length ? state.filtered : state.questions;
    const index = Math.max(0, list.findIndex((q) => q.id === state.current.id));
    for (let step = 1; step <= list.length; step++) {
      const q = list[(index + step) % list.length];
      if (!state.solved.has(q.id)) {
        selectQuestion(q.id);
        return;
      }
    }
  });
  document.getElementById("ac-toggle").addEventListener("change", (event) => {
    state.autocomplete = event.target.checked;
    applyAutocomplete();
    saveStore();
  });
  document.getElementById("menu-help").addEventListener("click", () => openOverlay("help"));
  document.getElementById("close-help").addEventListener("click", () => closeOverlay("help"));
  document.getElementById("help").addEventListener("click", (event) => {
    if (event.target.id === "help") closeOverlay("help");
  });
  document.getElementById("theme-toggle").addEventListener("click", () => {
    toggleThemeAnimated();
  });
  document.getElementById("open-picker").setAttribute("aria-expanded", "false");
  document.getElementById("open-picker").addEventListener("click", () => {
    openOverlay("picker");
    renderList();
    setTimeout(() => document.getElementById("search").focus(), 40);
  });
  document.getElementById("close-picker").addEventListener("click", () => closeOverlay("picker"));
  document.getElementById("picker").addEventListener("click", (event) => {
    if (event.target.id === "picker") closeOverlay("picker");
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if (!document.getElementById("help").hidden) closeOverlay("help");
    else if (!document.getElementById("picker").hidden) closeOverlay("picker");
  });
  document.getElementById("prev").addEventListener("click", () => move(-1));
  document.getElementById("next").addEventListener("click", () => move(1));
  document.querySelectorAll(".ptab").forEach((button) => {
    button.addEventListener("click", () => showProblemTab(button.dataset.tab));
  });
  document.querySelectorAll(".mode-btn").forEach((button) => {
    button.addEventListener("click", () => setMode(button.dataset.mode));
  });
  document.getElementById("shuffle-tiles").addEventListener("click", () => initBuilder(true));
  document.getElementById("clear-tiles").addEventListener("click", () => {
    state.buildAnswer = [];
    persistBuild();
    renderBuilder();
  });
  document.querySelectorAll(".panel-tabs button").forEach((button) => {
    button.addEventListener("click", () => showPanel(button.dataset.panel));
  });
  document.querySelectorAll(".mobile-nav-btn").forEach((button) => {
    button.addEventListener("click", () => setMobileView(button.dataset.view));
  });
  installSash("sash", false, (width) => {
    if (isMobileLayout()) return;
    state.sidebarWidth = Math.min(620, Math.max(280, width));
    document.getElementById("sidebar").style.width = state.sidebarWidth + "px";
  });
  installSash("hsash", true, (height) => {
    if (isMobileLayout()) return;
    state.panelHeight = Math.min(520, Math.max(120, height));
    document.querySelector(".panel").style.height = state.panelHeight + "px";
  });
  window.addEventListener("resize", () => {
    applyResponsiveLayout();
    if (state.editor) state.editor.layout();
  });
  bindBuilderDnD();
}

function isMobileLayout() {
  return window.matchMedia("(max-width: 820px)").matches;
}

function setMobileView(view) {
  if (!["problem", "work", "output"].includes(view)) return;
  state.mobileView = view;
  const workbench = document.getElementById("workbench");
  if (workbench) workbench.setAttribute("data-mobile-view", view);
  document.querySelectorAll(".mobile-nav-btn").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === view);
  });
  if (view === "work" && state.editor) {
    requestAnimationFrame(() => state.editor.layout());
  }
}

function applyResponsiveLayout() {
  const sidebar = document.getElementById("sidebar");
  const panel = document.querySelector(".panel");
  const workbench = document.getElementById("workbench");
  if (!sidebar || !panel || !workbench) return;
  if (isMobileLayout()) {
    sidebar.style.width = "100%";
    sidebar.style.minWidth = "0";
    panel.style.height = "auto";
    panel.style.flex = "1";
    workbench.style.flexDirection = "column";
    setMobileView(state.mobileView || "work");
  } else {
    sidebar.style.width = state.sidebarWidth + "px";
    sidebar.style.minWidth = "";
    panel.style.height = state.panelHeight + "px";
    panel.style.flex = "";
    workbench.style.flexDirection = "";
    workbench.removeAttribute("data-mobile-view");
  }
  if (state.editor) requestAnimationFrame(() => state.editor.layout());
}

function installSash(id, vertical, write) {
  const sash = document.getElementById(id);
  sash.addEventListener("mousedown", (event) => {
    event.preventDefault();
    const start = vertical ? event.clientY : event.clientX;
    const origin = vertical ? state.panelHeight : state.sidebarWidth;
    function move(ev) {
      const delta = (vertical ? ev.clientY : ev.clientX) - start;
      write(vertical ? origin - delta : origin + delta);
    }
    function up() {
      document.removeEventListener("mousemove", move);
      document.removeEventListener("mouseup", up);
      saveStore();
    }
    document.addEventListener("mousemove", move);
    document.addEventListener("mouseup", up);
  });
}

function setMode(mode) {
  if (mode !== "type" && mode !== "build") return;
  if (state.current && state.mode === "type" && state.editor) {
    state.drafts[state.current.id] = state.editor.getValue();
  }
  if (state.current && state.mode === "build") persistBuild();
  state.mode = mode;
  applyMode();
  if (state.mode === "type") {
    setEditor(state.drafts[state.current.id] || state.current.starter);
  } else {
    initBuilder(false);
  }
  saveStore();
}

function applyMode() {
  const workbench = document.getElementById("workbench");
  const modeSwitch = document.querySelector(".mode-switch");
  if (workbench) workbench.dataset.mode = state.mode;
  if (modeSwitch) modeSwitch.dataset.mode = state.mode;

  document.querySelectorAll(".mode-btn").forEach((button) => {
    button.classList.toggle("active", button.dataset.mode === state.mode);
  });

  const editor = document.getElementById("editor");
  const builder = document.getElementById("builder");
  if (editor) {
    editor.setAttribute("aria-hidden", state.mode === "type" ? "false" : "true");
  }
  if (builder) {
    builder.hidden = false;
    builder.setAttribute("aria-hidden", state.mode === "build" ? "false" : "true");
  }

  document.querySelectorAll(".type-only").forEach((el) => {
    el.hidden = state.mode !== "type";
  });
  document.querySelectorAll(".build-only").forEach((el) => {
    el.hidden = state.mode !== "build";
  });
  document.getElementById("status-mode").textContent = state.mode === "build" ? "拼装模式" : "打字模式";
  document.getElementById("status-pos").hidden = state.mode !== "type";
  document.getElementById("status-ac").hidden = state.mode !== "type";
  if (state.mode === "type" && state.editor) {
    requestAnimationFrame(() => state.editor.layout());
    setTimeout(() => state.editor && state.editor.layout(), 340);
  }
}

function matches(question) {
  const q = document.getElementById("search").value.trim().toLowerCase();
  const category = state.filterCategory || "all";
  const status = document.getElementById("filter-status").value;
  const level = document.getElementById("filter-level").value;
  if (category !== "all" && question.category !== category) return false;
  if (level !== "all" && String(question.difficulty) !== level) return false;
  const done = state.solved.has(question.id);
  if (status === "todo" && done) return false;
  if (status === "done" && !done) return false;
  if (!q) return true;
  return (question.id + " " + question.title + " " + question.prompt + " " + question.categoryLabel).toLowerCase().includes(q);
}

function renderList() {
  const host = document.getElementById("q-list");
  state.filtered = state.questions.filter(matches);
  const groups = [];
  CATEGORY_ORDER.forEach((key) => {
    const items = state.filtered.filter((q) => q.category === key);
    if (items.length) groups.push([items[0].categoryLabel, items]);
  });
  host.innerHTML = groups.map(([label, items]) => `
    <div class="group-h">${esc(label)} · ${items.length}</div>
    ${items.map((q) => `
      <button class="q-item ${state.current && state.current.id === q.id ? "active" : ""}" data-id="${q.id}" type="button">
        <span class="mark">${state.solved.has(q.id) ? "✓" : ""}</span>
        <span><span class="id">${esc(q.id)}</span><br><span class="name">${esc(q.title)}</span></span>
        <span class="diff-dot d${q.difficulty}" title="${LEVEL[q.difficulty]}"></span>
      </button>`).join("")}
  `).join("") || '<div class="empty">没有符合的题目</div>';
  host.querySelectorAll(".q-item").forEach((button) => {
    button.addEventListener("click", () => {
      selectQuestion(button.dataset.id);
      closeOverlay("picker");
    });
  });
  document.getElementById("progress-label").textContent = state.solved.size + " / " + state.questions.length + " 已完成";
}

function selectQuestion(id) {
  const question = state.questions.find((item) => item.id === id);
  if (!question) return;
  if (state.current && state.editor && state.mode === "type") state.drafts[state.current.id] = state.editor.getValue();
  if (state.current && state.mode === "build") persistBuild();
  state.current = question;
  state.outcome = null;
  state.showExpected = false;
  state.currentId = id;
  loadDatabase(question);
  renderList();
  renderProblem();
  document.getElementById("picker-label").textContent = question.id + " · " + question.title;
  if (state.mode === "type") {
    setEditor(state.drafts[question.id] || question.starter);
  } else {
    initBuilder(false);
  }
  clearMarkers();
  showPanel("tables");
  document.getElementById("panel-result").innerHTML = '<div class="empty">写好或拼好 SQL 后运行。Shift+Enter 也可运行。</div>';
  document.getElementById("panel-problems").innerHTML = '<div class="empty">还没有问题。</div>';
  document.getElementById("problem-count").textContent = "";
  document.getElementById("status-text").textContent = question.id + " 已就绪";
  if (isMobileLayout()) setMobileView("problem");
  saveStore();
}

function setEditor(value) {
  if (!state.editor) return;
  state.loading = true;
  state.editor.setValue(value);
  state.loading = false;
}

function loadDatabase(question) {
  if (state.db) state.db.close();
  state.db = SqlLab.openDatabase(setupSql(question));
  state.snapshot = state.db.export();
  state.schema = SqlLab.readSchema(state.db);
  state.activeTable = state.schema.length ? state.schema[0].name : null;
  renderSchemaTab();
  renderTables();
}

function showProblemTab(name) {
  state.problemTab = name;
  document.querySelectorAll(".ptab").forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === name);
  });
  ["desc", "schema", "hints"].forEach((key) => {
    document.getElementById("tab-" + key).hidden = key !== name;
  });
}

function renderProblem() {
  const q = state.current;
  document.getElementById("tab-desc").innerHTML = `
    <div class="meta">
      <span class="pill">${esc(q.id)}</span>
      <span class="pill ${LEVEL_CLASS[q.difficulty] || ""}">${LEVEL[q.difficulty] || ""}</span>
      <span class="pill">${esc(q.categoryLabel)}</span>
      <span class="pill">${esc(q.chapter)}</span>
      ${q.source ? `<span class="pill">${esc(q.source)}</span>` : ""}
    </div>
    <h2 class="problem-title">${esc(q.title)}</h2>
    <div class="prompt">${promptHtml(q.prompt)}</div>
    <div class="action-row">
      <button class="ghost" id="answer" type="button">${state.showAnswer[q.id] ? "隐藏参考答案" : "查看参考答案"}</button>
    </div>
    ${state.showAnswer[q.id] ? `<div class="answer"><pre>${esc(q.solution)}</pre></div>` : ""}
  `;
  document.getElementById("answer").addEventListener("click", () => {
    state.showAnswer[q.id] = !state.showAnswer[q.id];
    renderProblem();
  });
  renderSchemaTab();
  renderHintsTab();
  showProblemTab(state.problemTab);
}

function renderSchemaTab() {
  const host = document.getElementById("tab-schema");
  if (!host) return;
  host.innerHTML = state.schema.length
    ? state.schema.map((table) => `
      <div class="schema-block">
        <h3>${esc(table.name)}</h3>
        <table><tbody>
          ${table.columns.map((col) => `<tr><td>${esc(col.name)}</td><td>${esc(col.type || "任意")}</td><td>${col.pk ? "主键" : col.notnull ? "非空" : ""}</td></tr>`).join("")}
        </tbody></table>
      </div>`).join("")
    : '<div class="empty">这题从空数据库开始，需要自己建立资料表。</div>';
}

function renderHintsTab() {
  const q = state.current;
  const shown = state.hintLevel[q.id] || 0;
  const hints = q.hints.slice(0, shown).map((hint, index) => `<div class="hint">提示 ${index + 1}：${promptHtml(hint)}</div>`).join("");
  document.getElementById("tab-hints").innerHTML = `
    <div class="action-row">
      <button class="ghost" id="hint" type="button">${shown >= q.hints.length ? "提示已全部显示" : "显示下一条提示 (" + shown + "/" + q.hints.length + ")"}</button>
    </div>
    <div class="hints">${hints || '<div class="empty">还没有打开提示。</div>'}</div>
  `;
  document.getElementById("hint").addEventListener("click", () => {
    state.hintLevel[q.id] = Math.min(q.hints.length, (state.hintLevel[q.id] || 0) + 1);
    renderHintsTab();
  });
}

function move(step) {
  const list = state.filtered.length ? state.filtered : state.questions;
  const index = list.findIndex((q) => q.id === state.current.id);
  const next = list[(index + step + list.length) % list.length];
  if (next) selectQuestion(next.id);
}

function initBuilder(force) {
  const q = state.current;
  const saved = !force && state.builds[q.id];
  if (saved && saved.pool && saved.answerIds) {
    state.buildPool = saved.pool;
    state.buildAnswer = saved.answerIds
      .map((id) => state.buildPool.find((tile) => tile.id === id))
      .filter(Boolean);
  } else {
    const puzzle = SqlBuilder.buildPuzzle(q.solution, state.schema);
    state.buildPool = puzzle.pool;
    state.buildAnswer = [];
  }
  persistBuild();
  renderBuilder();
}

function persistBuild() {
  if (!state.current) return;
  state.builds[state.current.id] = {
    pool: state.buildPool,
    answerIds: state.buildAnswer.map((tile) => tile.id),
  };
}

function renderBuilder() {
  const used = new Set(state.buildAnswer.map((tile) => tile.id));
  const tray = document.getElementById("answer-tray");
  const pool = document.getElementById("tile-pool");
  tray.innerHTML = state.buildAnswer.length
    ? state.buildAnswer.map(tileHtml).join("")
    : '<div class="empty">把词块拖到这里，或点词块添加</div>';
  pool.innerHTML = state.buildPool.filter((tile) => !used.has(tile.id)).map(tileHtml).join("")
    || '<div class="empty">词块已全部用完，可点「打乱词块」重新开始</div>';
  document.getElementById("build-sql").textContent = currentSql() || "（空）";
  tray.querySelectorAll(".tile").forEach((el) => wireTile(el, "answer"));
  pool.querySelectorAll(".tile").forEach((el) => wireTile(el, "pool"));
}

function tileHtml(tile) {
  return `<button class="tile ${tile.kind}" type="button" draggable="true" data-id="${tile.id}">${esc(tile.text)}</button>`;
}

function wireTile(el, from) {
  const id = el.dataset.id;
  el.addEventListener("click", () => {
    if (from === "pool") moveTileToAnswer(id);
    else removeTileFromAnswer(id);
  });
  el.addEventListener("dragstart", (event) => {
    state.dragId = id;
    event.dataTransfer.setData("text/plain", id);
    event.dataTransfer.effectAllowed = "move";
  });
  el.addEventListener("dragend", () => { state.dragId = null; });
}

function bindBuilderDnD() {
  const tray = document.getElementById("answer-tray");
  tray.addEventListener("dragover", (event) => {
    event.preventDefault();
    tray.classList.add("drag-over");
  });
  tray.addEventListener("dragleave", () => tray.classList.remove("drag-over"));
  tray.addEventListener("drop", (event) => {
    event.preventDefault();
    tray.classList.remove("drag-over");
    const id = event.dataTransfer.getData("text/plain") || state.dragId;
    if (!id) return;
    const afterId = event.target.closest(".tile") && event.target.closest(".tile").dataset.id;
    placeTile(id, afterId);
  });
  document.getElementById("tile-pool").addEventListener("dragover", (event) => event.preventDefault());
  document.getElementById("tile-pool").addEventListener("drop", (event) => {
    event.preventDefault();
    const id = event.dataTransfer.getData("text/plain") || state.dragId;
    if (id) removeTileFromAnswer(id);
  });
}

function moveTileToAnswer(id) {
  if (state.buildAnswer.some((tile) => tile.id === id)) return;
  const tile = state.buildPool.find((item) => item.id === id);
  if (!tile) return;
  state.buildAnswer.push(tile);
  persistBuild();
  renderBuilder();
  saveStore();
}

function removeTileFromAnswer(id) {
  state.buildAnswer = state.buildAnswer.filter((tile) => tile.id !== id);
  persistBuild();
  renderBuilder();
  saveStore();
}

function placeTile(id, afterId) {
  const tile = state.buildPool.find((item) => item.id === id);
  if (!tile) return;
  state.buildAnswer = state.buildAnswer.filter((item) => item.id !== id);
  if (afterId) {
    const index = state.buildAnswer.findIndex((item) => item.id === afterId);
    if (index >= 0) state.buildAnswer.splice(index, 0, tile);
    else state.buildAnswer.push(tile);
  } else {
    state.buildAnswer.push(tile);
  }
  persistBuild();
  renderBuilder();
  saveStore();
}

function currentSql() {
  if (state.mode === "build") {
    return SqlBuilder.joinTokens(state.buildAnswer.map((tile) => tile.text));
  }
  return state.editor ? state.editor.getValue() : "";
}

function runByShortcut() {
  if (state.shortcutLock) return;
  state.shortcutLock = true;
  runCode();
  setTimeout(() => { state.shortcutLock = false; }, 0);
}

function runCode() {
  if (!state.current) return;
  const sql = currentSql();
  const outcome = SqlLab.grade(state.current, sql, setupSql(state.current));
  if (state.db) state.db.close();
  if (outcome.db) {
    state.db = outcome.db;
    state.schema = SqlLab.readSchema(state.db);
  } else {
    state.db = SqlLab.restore(state.snapshot);
    state.schema = SqlLab.readSchema(state.db);
  }
  state.outcome = outcome;
  state.showExpected = false;
  if (outcome.ok) state.solved.add(state.current.id);
  paintOutcome();
  renderTables();
  renderList();
  saveStore();
}

function paintOutcome() {
  const outcome = state.outcome;
  const bannerClass = outcome.kind === "pass" ? "pass" : outcome.kind === "error" || outcome.kind === "empty" ? "error" : "wrong";
  const problems = outcome.problems || [];
  document.getElementById("problem-count").textContent = problems.length ? String(problems.length) : "";
  document.getElementById("status-text").textContent = outcome.ok ? "通过" : outcome.kind === "error" ? "执行错误" : "结果不正确";
  if (state.mode === "type") setMarkers(problems);
  else clearMarkers();
  const resultHost = document.getElementById("panel-result");
  let extra = "";
  if (outcome.userResult && outcome.userResult.columns) {
    extra += '<div class="grid-title">你的结果 · ' + outcome.userResult.values.length + " 行</div>" + gridHtml(outcome.userResult);
  }
  if (!outcome.ok && (outcome.expectedResult || (outcome.diffs && outcome.diffs.length))) {
    extra += '<button class="ghost" id="show-expected" type="button">显示预期结果</button>';
    if (state.showExpected && outcome.expectedResult) {
      extra += '<div class="grid-title">预期结果 · ' + outcome.expectedResult.values.length + " 行</div>" + gridHtml(outcome.expectedResult);
    }
    if (state.showExpected && outcome.diffs) {
      extra += outcome.diffs.map((diff) => `
        <div class="grid-title">${esc(diff.name)} · 你的资料</div>${gridHtml(diff.yours)}
        <div class="grid-title">${esc(diff.name)} · 预期资料</div>${gridHtml(diff.expected)}
      `).join("");
    }
  }
  const bannerText = outcome.ok ? outcome.message + " 按 Alt+N 进入下一题。" : outcome.message;
  resultHost.innerHTML = `<div class="banner ${bannerClass}">${esc(bannerText)}</div>` + extra;
  const button = document.getElementById("show-expected");
  if (button) button.addEventListener("click", () => {
    state.showExpected = true;
    paintOutcome();
  });
  document.getElementById("panel-problems").innerHTML = problems.length
    ? problems.map((problem, index) => `
      <div class="problem" data-index="${index}">
        <span class="sev-${problem.severity}">${problem.severity === "error" ? "✖" : "⚠"}</span>
        <span>query.sql</span>
        <span>${problem.line}:${problem.col}</span>
        <span>${esc(problem.message)}</span>
      </div>`).join("")
    : '<div class="empty">没有错误或警告。</div>';
  document.querySelectorAll(".problem").forEach((row) => {
    row.addEventListener("click", () => {
      if (state.mode !== "type" || !state.editor) return;
      const problem = problems[Number(row.dataset.index)];
      state.editor.setPosition({ lineNumber: problem.line, column: problem.col });
      state.editor.revealLineInCenter(problem.line);
      state.editor.focus();
    });
  });
  showPanel(outcome.kind === "error" ? "problems" : state.current.mode === "state" && outcome.ok ? "tables" : "result");
  if (isMobileLayout()) setMobileView("output");
}

function gridHtml(result) {
  if (!result || !result.columns || !result.columns.length) return '<div class="empty">没有表格结果</div>';
  const rows = result.values.slice(0, 200);
  return `<div class="grid-wrap"><table class="data"><thead><tr>${result.columns.map((col) => `<th>${esc(col)}</th>`).join("")}</tr></thead><tbody>
    ${rows.map((row) => `<tr>${row.map((cell) => `<td>${cell === null ? '<span class="null">NULL</span>' : esc(cell)}</td>`).join("")}</tr>`).join("")}
  </tbody></table></div>${result.values.length > 200 ? '<div class="empty">只显示前 200 行</div>' : ""}`;
}

function renderTables() {
  const host = document.getElementById("panel-tables");
  if (!state.schema.length) {
    host.innerHTML = '<div class="empty">当前数据库里还没有资料表。</div>';
    return;
  }
  if (!state.schema.some((table) => table.name === state.activeTable)) state.activeTable = state.schema[0].name;
  let grid = { columns: [], values: [] };
  try {
    grid = SqlLab.queryAll(state.db, "SELECT * FROM " + SqlLab.quoteIdent(state.activeTable));
  } catch (error) {
    grid = { columns: ["error"], values: [[error.message]] };
  }
  host.innerHTML = `<div class="table-layout"><div class="table-list">
    ${state.schema.map((table) => `<button type="button" data-table="${esc(table.name)}" class="${table.name === state.activeTable ? "active" : ""}">${esc(table.name)}</button>`).join("")}
  </div><div><div class="grid-title">${esc(state.activeTable)} · ${grid.values.length} 行</div>${gridHtml(grid)}</div></div>`;
  host.querySelectorAll("[data-table]").forEach((button) => {
    button.addEventListener("click", () => {
      state.activeTable = button.dataset.table;
      renderTables();
    });
  });
}

function showPanel(name) {
  state.panel = name;
  ["result", "tables", "problems"].forEach((key) => {
    document.getElementById("panel-" + key).hidden = key !== name;
  });
  document.querySelectorAll(".panel-tabs button").forEach((button) => {
    button.classList.toggle("active", button.dataset.panel === name);
  });
}

function setMarkers(problems) {
  if (!state.editor) return;
  const model = state.editor.getModel();
  monaco.editor.setModelMarkers(model, "sql", (problems || []).map((problem) => ({
    severity: problem.severity === "error" ? monaco.MarkerSeverity.Error : monaco.MarkerSeverity.Warning,
    message: problem.message,
    startLineNumber: problem.line,
    startColumn: problem.col,
    endLineNumber: problem.line,
    endColumn: problem.col + (problem.length || 1),
  })));
}

function clearMarkers() {
  if (state.editor) monaco.editor.setModelMarkers(state.editor.getModel(), "sql", []);
}

async function selfTest() {
  document.getElementById("boot").outerHTML = '<div id="selftest" style="padding:24px;color:#ccc;font-family:sans-serif"><h1>正在检查全部题目…</h1><pre id="log"></pre></div>';
  const log = document.getElementById("log");
  const fails = [];
  for (const question of state.questions) {
    try {
      const outcome = SqlLab.grade(question, question.solution, setupSql(question));
      if (outcome.db) outcome.db.close();
      if (!outcome.ok) fails.push(question.id + " " + question.title + "\n" + outcome.message);
    } catch (error) {
      fails.push(question.id + " " + error.message);
    }
  }
  log.textContent = fails.length
    ? "失败 " + fails.length + " / " + state.questions.length + "\n\n" + fails.join("\n\n")
    : "全部 " + state.questions.length + " 题的参考答案都通过了。";
}

boot();
