const IA_STORE = "sqllab-ia-v1";

const state = {
  bank: null,
  view: "hub",
  hubTab: "papers",
  paper: null,
  partId: null,
  qIndex: 0,
  answers: {},
  editor: null,
  theme: "dark",
};

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function currentTheme() {
  return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
}

function applyTheme(theme) {
  state.theme = theme === "light" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", state.theme);
  const label = document.querySelector(".theme-label");
  if (label) label.textContent = state.theme === "dark" ? "白昼" : "黑夜";
  if (window.monaco && state.editor) {
    monaco.editor.setTheme(state.theme === "dark" ? "vs-dark" : "vs");
  }
  try { localStorage.setItem("sqllab-theme", state.theme); } catch (e) {}
}

function setThemeRevealOrigin(el) {
  const root = document.documentElement;
  const rect = el.getBoundingClientRect();
  const x = rect.left + rect.width / 2;
  const y = rect.top + rect.height / 2;
  const radius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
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
  document.startViewTransition(() => applyTheme(next));
}

function loadAnswers(paperId) {
  try {
    const raw = JSON.parse(localStorage.getItem(IA_STORE) || "{}");
    return raw[paperId] || {};
  } catch (e) {
    return {};
  }
}

function saveAnswers() {
  if (!state.paper) return;
  try {
    const raw = JSON.parse(localStorage.getItem(IA_STORE) || "{}");
    raw[state.paper.id] = state.answers;
    localStorage.setItem(IA_STORE, JSON.stringify(raw));
  } catch (e) {}
}

function answerKey(partId, qId) {
  return partId + "::" + qId;
}

function currentPart() {
  if (!state.paper) return null;
  return state.paper.parts.find((p) => p.id === state.partId) || state.paper.parts[0];
}

function currentQuestion() {
  const part = currentPart();
  if (!part) return null;
  return part.questions[state.qIndex] || part.questions[0];
}

function setupSql(part, question) {
  const base = (state.bank.setups && state.bank.setups[part.setup || question.setup || "empty"]) || state.bank.setups.empty;
  const extra = question.extra || "";
  return extra ? base + "\n" + extra : base;
}

function bootFail(msg) {
  document.getElementById("boot-text").textContent = msg;
}

async function boot() {
  if (location.protocol === "file:") {
    bootFail("请用 start.bat 或 GitHub Pages 打开，不要直接双击 ia.html。");
    return;
  }
  try {
    const res = await fetch("data/ia.json");
    if (!res.ok) throw new Error("题库加载失败");
    state.bank = await res.json();
    await initSql();
    renderHub();
    bindGlobal();
    document.getElementById("boot").hidden = true;
    document.getElementById("ia-app").hidden = false;
    applyTheme(currentTheme());
  } catch (e) {
    bootFail(e.message || "加载失败");
  }
}

function initSql() {
  return SqlLab.init((file) => "vendor/sqljs/" + file);
}

function bindGlobal() {
  document.getElementById("theme-toggle").addEventListener("click", toggleThemeAnimated);
  document.querySelectorAll("#ia-hub-nav .ia-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.hubTab = btn.dataset.iaTab;
      renderHub();
    });
  });
}

function showHub() {
  state.view = "hub";
  state.paper = null;
  document.getElementById("ia-hub-nav").hidden = false;
  document.getElementById("ia-hub").hidden = false;
  document.getElementById("ia-exam").hidden = true;
  document.getElementById("ia-report").hidden = true;
  renderHub();
}

function renderHub() {
  document.getElementById("ia-course").textContent = state.bank.course || "IA";
  document.querySelectorAll("#ia-hub-nav .ia-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.iaTab === state.hubTab);
  });
  ["papers", "reference", "rubric"].forEach((id) => {
    document.getElementById("panel-" + id).hidden = state.hubTab !== id;
  });

  if (state.hubTab === "papers") {
    const host = document.getElementById("panel-papers");
    host.innerHTML = `<p style="color:var(--muted);margin:0 0 12px">${esc(state.bank.rubric.summary)}</p>
    <div class="ia-cards">${state.bank.papers.map((p) => `
      <button type="button" class="ia-card" data-paper="${esc(p.id)}">
        <h3>${esc(p.title)}</h3>
        <p>${esc(p.subtitle || "")}</p>
        <span class="meta">${p.durationMin ? "建议 " + p.durationMin + " 分钟 · " : ""}${p.parts.length} 部分</span>
      </button>`).join("")}</div>`;
    host.querySelectorAll("[data-paper]").forEach((btn) => {
      btn.addEventListener("click", () => startPaper(btn.dataset.paper));
    });
  }

  if (state.hubTab === "reference") {
    const host = document.getElementById("panel-reference");
    host.innerHTML = (state.bank.reference || []).map((block) => `
      <article class="ia-ref-block">
        <h3>${esc(block.title)}</h3>
        ${block.body ? `<p>${esc(block.body)}</p>` : ""}
        ${block.code ? `<pre>${esc(block.code)}</pre>` : ""}
      </article>`).join("");
  }

  if (state.hubTab === "rubric") {
    const r = state.bank.rubric;
    const host = document.getElementById("panel-rubric");
    host.innerHTML = `<p class="ia-ref-block" style="margin-bottom:12px">${esc(r.summary)}</p>
    ${(r.parts || []).map((part) => `
      <article class="ia-rubric-part">
        <h3>${esc(part.name)}<span class="pts">${part.points} 分</span></h3>
        <p style="margin:0;color:var(--text)">${esc(part.desc)}</p>
        <ul>${(part.tips || []).map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
      </article>`).join("")}`;
  }
}

function startPaper(paperId) {
  const paper = state.bank.papers.find((p) => p.id === paperId);
  if (!paper) return;
  state.paper = paper;
  state.answers = loadAnswers(paperId);
  state.partId = paper.parts[0].id;
  state.qIndex = 0;
  state.view = "exam";
  document.getElementById("ia-hub-nav").hidden = true;
  document.getElementById("ia-hub").hidden = true;
  document.getElementById("ia-report").hidden = true;
  document.getElementById("ia-exam").hidden = false;
  renderExam();
}

function renderExam() {
  const paper = state.paper;
  const part = currentPart();
  const q = currentQuestion();
  if (!paper || !part || !q) return;

  document.getElementById("ia-exam-head").innerHTML = `
    <h2>${esc(paper.title)}</h2>
    <button class="ghost" type="button" id="ia-back-hub">返回列表</button>
    <button class="primary" type="button" id="ia-submit">交卷评分</button>`;

  document.getElementById("ia-back-hub").addEventListener("click", () => {
    saveAnswers();
    if (state.editor) {
      persistSqlAnswer();
    }
    showHub();
  });
  document.getElementById("ia-submit").addEventListener("click", submitPaper);

  const nav = document.getElementById("ia-part-nav");
  nav.innerHTML = paper.parts.map((p) => {
    const pts = p.questions.reduce((s, item) => s + item.points, 0);
    return `<button type="button" class="ia-part-btn ${p.id === state.partId ? "active" : ""}" data-part="${esc(p.id)}">${esc(p.title)}<br><span style="color:var(--muted);font-size:11px">${pts} 分</span></button>`;
  }).join("") + `<div class="ia-q-nav">${part.questions.map((item, i) => {
    const key = answerKey(part.id, item.id);
    const done = state.answers[key] != null && state.answers[key] !== "";
    return `<button type="button" class="ia-q-chip ${i === state.qIndex ? "active" : ""} ${done ? "done" : ""}" data-q="${i}">${i + 1}</button>`;
  }).join("")}</div>`;

  nav.querySelectorAll("[data-part]").forEach((btn) => {
    btn.addEventListener("click", () => {
      switchPart(btn.dataset.part);
    });
  });
  nav.querySelectorAll("[data-q]").forEach((btn) => {
    btn.addEventListener("click", () => {
      goQuestion(parseInt(btn.dataset.q, 10));
    });
  });

  document.getElementById("ia-prompt").innerHTML = `
    <h3>${esc(part.title)} · 第 ${state.qIndex + 1} 题（${q.points} 分）</h3>
    <div class="text">${esc(q.prompt)}</div>`;

  const host = document.getElementById("ia-answer");
  const key = answerKey(part.id, q.id);

  if (part.type === "mc") {
    disposeEditor();
    const picked = state.answers[key];
    host.innerHTML = q.options.map((opt, i) => `
      <label class="ia-mc-opt ${picked === i ? "selected" : ""}">
        <input type="radio" name="mc" value="${i}" ${picked === i ? "checked" : ""}>
        <span>${String.fromCharCode(65 + i)}. ${esc(opt)}</span>
      </label>`).join("");
    host.querySelectorAll(".ia-mc-opt").forEach((label) => {
      label.addEventListener("click", () => {
        const input = label.querySelector("input");
        input.checked = true;
        state.answers[key] = parseInt(input.value, 10);
        saveAnswers();
        host.querySelectorAll(".ia-mc-opt").forEach((el) => el.classList.remove("selected"));
        label.classList.add("selected");
        renderExamNavChipsOnly();
      });
    });
  } else {
    host.innerHTML = '<div id="ia-editor"></div>';
    ensureEditor(q.starter || "", state.answers[key] || q.starter || "");
  }

  document.getElementById("ia-foot").innerHTML = `
    <button class="ghost" type="button" id="ia-prev" ${state.qIndex <= 0 ? "disabled" : ""}>上一题</button>
    <button class="ghost" type="button" id="ia-next" ${state.qIndex >= part.questions.length - 1 ? "disabled" : ""}>下一题</button>
    ${part.type === "sql" ? '<button class="primary" type="button" id="ia-run">运行检查</button>' : ""}
    <span id="ia-status" style="color:var(--muted);font-size:12px;margin-left:auto"></span>`;

  document.getElementById("ia-prev").addEventListener("click", () => goQuestion(state.qIndex - 1));
  document.getElementById("ia-next").addEventListener("click", () => goQuestion(state.qIndex + 1));
  const runBtn = document.getElementById("ia-run");
  if (runBtn) runBtn.addEventListener("click", runCheck);
}

function renderExamNavChipsOnly() {
  const part = currentPart();
  if (!part) return;
  part.questions.forEach((item, i) => {
    const chip = document.querySelector(`.ia-q-chip[data-q="${i}"]`);
    if (!chip) return;
    const key = answerKey(part.id, item.id);
    const done = state.answers[key] != null && state.answers[key] !== "";
    chip.classList.toggle("done", done);
  });
}

function switchPart(partId) {
  persistSqlAnswer();
  state.partId = partId;
  state.qIndex = 0;
  renderExam();
}

function goQuestion(index) {
  const part = currentPart();
  if (!part || index < 0 || index >= part.questions.length) return;
  persistSqlAnswer();
  state.qIndex = index;
  renderExam();
}

function persistSqlAnswer() {
  if (!state.editor || !state.paper) return;
  const part = currentPart();
  const q = currentQuestion();
  if (!part || part.type !== "sql" || !q) return;
  state.answers[answerKey(part.id, q.id)] = state.editor.getValue();
  saveAnswers();
}

function disposeEditor() {
  if (state.editor) {
    state.editor.dispose();
    state.editor = null;
  }
}

function ensureEditor(defaultVal, initial) {
  const start = initial != null && initial !== "" ? initial : defaultVal;
  if (state.editor) {
    state.editor.setValue(start);
    requestAnimationFrame(() => state.editor.layout());
    return;
  }
  require.config({ paths: { vs: "vendor/monaco/min/vs" } });
  require(["vs/editor/editor.main"], () => {
    state.editor = monaco.editor.create(document.getElementById("ia-editor"), {
      value: start,
      language: "sql",
      theme: currentTheme() === "dark" ? "vs-dark" : "vs",
      minimap: { enabled: false },
      fontSize: 14,
      lineNumbers: "on",
      scrollBeyondLastLine: false,
      automaticLayout: true,
    });
    state.editor.onDidChangeModelContent(() => {
      persistSqlAnswer();
    });
  });
}

function runCheck() {
  persistSqlAnswer();
  const part = currentPart();
  const q = currentQuestion();
  const status = document.getElementById("ia-status");
  if (!part || part.type !== "sql" || !q) return;
  const sql = state.editor ? state.editor.getValue() : "";
  const setup = setupSql(part, q);
  const graded = SqlLab.grade(q, sql, setup);
  if (graded.ok) {
    status.textContent = "通过：与参考答案一致。";
    status.style.color = "var(--ok-text)";
  } else {
    status.textContent = graded.message || "未通过";
    status.style.color = "var(--err-text)";
  }
  if (graded.db) graded.db.close();
}

function submitPaper() {
  persistSqlAnswer();
  const paper = state.paper;
  let totalEarned = 0;
  let totalMax = 0;
  const rows = [];

  paper.parts.forEach((part) => {
    let partEarned = 0;
    let partMax = 0;
    part.questions.forEach((q) => {
      partMax += q.points;
      totalMax += q.points;
      const key = answerKey(part.id, q.id);
      if (part.type === "mc") {
        const ans = state.answers[key];
        const ok = ans === q.answer;
        if (ok) {
          partEarned += q.points;
          totalEarned += q.points;
        }
        rows.push({ part: part.title, id: q.id, points: q.points, earned: ok ? q.points : 0, note: ok ? "正确" : "错误" });
      } else {
        const sql = state.answers[key] || "";
        const setup = setupSql(part, q);
        const graded = SqlLab.grade(q, sql, setup);
        const ok = graded.ok;
        if (graded.db) graded.db.close();
        if (ok) {
          partEarned += q.points;
          totalEarned += q.points;
        }
        rows.push({
          part: part.title,
          id: q.id,
          points: q.points,
          earned: ok ? q.points : 0,
          note: ok ? "通过" : (graded.message || "未通过"),
        });
      }
    });
    rows.push({ part: part.title, id: "—", points: partMax, earned: partEarned, note: "小计", subtotal: true });
  });

  saveAnswers();
  state.view = "report";
  document.getElementById("ia-exam").hidden = true;
  document.getElementById("ia-hub").hidden = true;
  document.getElementById("ia-hub-nav").hidden = false;
  const host = document.getElementById("ia-report");
  host.hidden = false;
  host.innerHTML = `
    <h2>评分结果 · ${esc(paper.title)}</h2>
    <p style="color:var(--muted)">选择题与 SQL 题为自动批改；可将得分与评语对照「评分标准」自评是否达到考试要求。</p>
    <div class="ia-score-total">总分：${totalEarned} / ${totalMax}</div>
    ${rows.map((r) => r.subtotal
      ? `<div class="ia-score-row" style="font-weight:600"><strong>${esc(r.part)} 小计</strong><span>${r.earned} / ${r.points}</span></div>`
      : `<div class="ia-score-row"><span>${esc(r.part)} · ${esc(r.id)}（${r.points} 分）</span><span>${r.earned} 分 · ${esc(r.note)}</span></div>`).join("")}
    <div style="margin-top:16px;display:flex;gap:8px;flex-wrap:wrap">
      <button class="primary" type="button" id="ia-report-back">返回模拟卷</button>
      <button class="ghost" type="button" id="ia-report-retry">重考本卷</button>
    </div>`;
  document.getElementById("ia-report-back").addEventListener("click", () => {
    host.hidden = true;
    showHub();
  });
  document.getElementById("ia-report-retry").addEventListener("click", () => {
    host.hidden = true;
    startPaper(paper.id);
  });
}

boot();