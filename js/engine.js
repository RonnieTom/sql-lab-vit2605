/* SQL Lab engine: SQLite in the browser, with a small Oracle-syntax compatibility layer. */
(function () {
  const FULLWIDTH = /[，。；：（）【】“”‘’、？！､　]/;

  function splitSql(sql) {
    const parts = [];
    let buf = "";
    let quote = null;
    for (let i = 0; i < sql.length; i++) {
      const c = sql[i];
      const n = sql[i + 1];
      if (quote) {
        buf += c;
        if (c === quote) {
          if (n === quote) {
            buf += n;
            i++;
            continue;
          }
          quote = null;
        }
        continue;
      }
      if (c === "'" || c === '"') {
        quote = c;
        buf += c;
        continue;
      }
      if (c === "-" && n === "-") {
        i += 2;
        while (i < sql.length && sql[i] !== "\n") i++;
        continue;
      }
      if (c === "/" && n === "*") {
        i += 2;
        while (i < sql.length - 1 && !(sql[i] === "*" && sql[i + 1] === "/")) i++;
        i++;
        continue;
      }
      if (c === ";") {
        if (buf.trim()) parts.push(buf.trim());
        buf = "";
        continue;
      }
      buf += c;
    }
    if (buf.trim()) parts.push(buf.trim());
    return parts;
  }

  function translate(sql) {
    let s = sql;
    s = s.replace(/\bnvarchar2\s*\(\s*\d+\s*\)/gi, "TEXT");
    s = s.replace(/\bvarchar2\s*\(\s*\d+\s*(?:\s*(?:byte|char))?\s*\)/gi, "TEXT");
    s = s.replace(/\bvarchar\s*\(\s*\d+\s*\)/gi, "TEXT");
    s = s.replace(/\bnchar\s*\(\s*\d+\s*\)/gi, "TEXT");
    s = s.replace(/\bchar\s*\(\s*\d+\s*\)/gi, "TEXT");
    s = s.replace(/\bclob\b/gi, "TEXT");
    s = s.replace(/\bnumber\s*\(\s*\d+\s*(?:\s*,\s*\d+\s*)?\)/gi, "REAL");
    s = s.replace(/\bnumber\b/gi, "REAL");
    s = s.replace(/\bsysdate\b/gi, "date('now')");
    s = s.replace(/\bnvl\s*\(/gi, "ifnull(");
    s = s.replace(/\btruncate\s+table\s+/gi, "DELETE FROM ");
    s = s.replace(
      /\badd\s*\(\s*([A-Za-z_][\w]*)\s+([A-Za-z_][\w()]*)\s*\)/gi,
      "ADD COLUMN $1 $2"
    );
    s = s.replace(/\)\s+where\s+rownum\s*<=\s*(\d+)/gi, ") LIMIT $1");
    if (!/\border\s+by\b/i.test(s)) {
      const rownum = s.match(/\brownum\s*<=\s*(\d+)/i);
      if (rownum) {
        s = s.replace(/\bwhere\s+rownum\s*<=\s*\d+/i, "");
        s = s.replace(/\brownum\s*<=\s*\d+/i, "");
        if (!/\blimit\b/i.test(s)) s += " LIMIT " + rownum[1];
      }
    }
    return s.trim();
  }

  function prepareParts(sql) {
    return splitSql(sql).map(translate).filter(Boolean);
  }

  function isQuery(sql) {
    const s = sql.trim().toLowerCase();
    if (/^(select|pragma|explain|values)\b/.test(s)) return true;
    if (/^with\b/.test(s)) return !/\b(insert|update|delete)\b/i.test(s);
    return false;
  }

  function quoteIdent(name) {
    if (!/^[_A-Za-z][_A-Za-z0-9]*$/.test(name)) {
      throw new Error("对象名无效：" + name);
    }
    return '"' + name + '"';
  }

  function queryAll(db, sql, params) {
    const stmt = db.prepare(sql);
    if (params) stmt.bind(params);
    const columns = stmt.getColumnNames();
    const values = [];
    while (stmt.step()) values.push(stmt.get());
    stmt.free();
    return { columns, values };
  }

  function runStatement(db, sql) {
    if (!isQuery(sql)) {
      db.run(sql);
      return null;
    }
    return queryAll(db, sql);
  }

  function runScript(db, sql) {
    let last = null;
    for (const part of prepareParts(sql)) last = runStatement(db, part);
    return last;
  }

  function normCell(value) {
    if (value === null || value === undefined) return null;
    if (typeof value === "number") {
      if (!Number.isFinite(value)) return null;
      return Math.round(value * 100) / 100;
    }
    if (typeof value === "bigint") return Number(value);
    return value;
  }

  function normRow(row) {
    return row.map(normCell);
  }

  function rowKey(row) {
    return JSON.stringify(row);
  }

  function normType(type) {
    const u = String(type || "").toUpperCase();
    if (/(CHAR|CLOB|TEXT|STRING)/.test(u)) return "TEXT";
    if (/(DATE|TIME)/.test(u)) return "TEXT";
    if (/INT/.test(u)) return "INT";
    if (/(REAL|FLOA|DOUB|NUM|DEC)/.test(u)) return "NUM";
    if (/BLOB/.test(u)) return "BLOB";
    return u || "BLANK";
  }

  function normDefault(value) {
    if (value == null) return null;
    let s = String(value).trim();
    while (s.startsWith("(") && s.endsWith(")")) s = s.slice(1, -1).trim();
    const low = s.toLowerCase();
    if (
      low === "date('now')" ||
      low === 'date("now")' ||
      low === "current_date" ||
      low === "sysdate"
    ) {
      return "today";
    }
    if ((s.startsWith("'") && s.endsWith("'")) || (s.startsWith('"') && s.endsWith('"'))) {
      s = s.slice(1, -1);
    }
    return s.toLowerCase();
  }

  function tableNames(db) {
    return queryAll(
      db,
      "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND lower(name) NOT IN ('dual', '_sequences') ORDER BY lower(name)"
    ).values.map((row) => row[0]);
  }

  function viewNames(db) {
    return queryAll(
      db,
      "SELECT name FROM sqlite_master WHERE type = 'view' ORDER BY lower(name)"
    ).values.map((row) => row[0]);
  }

  function tableSql(db, name) {
    const rows = queryAll(
      db,
      "SELECT sql FROM sqlite_master WHERE type = 'table' AND lower(name) = lower(?)",
      [name]
    ).values;
    return rows.length ? String(rows[0][0] || "") : "";
  }

  function columnSig(db, name) {
    return queryAll(db, "PRAGMA table_info(" + quoteIdent(name) + ")").values.map((col) => ({
      name: String(col[1]).toLowerCase(),
      type: normType(col[2]),
      notnull: col[3] ? 1 : 0,
      dflt: normDefault(col[4]),
      pk: col[5] || 0,
    }));
  }

  function fkSig(db, name) {
    return queryAll(db, "PRAGMA foreign_key_list(" + quoteIdent(name) + ")").values
      .map((row) => [String(row[3]).toLowerCase(), String(row[2]).toLowerCase(), String(row[4]).toLowerCase(), String(row[5] || ""), String(row[6] || "")])
      .sort()
      .map((row) => row.join("|"));
  }

  function indexSig(db, name) {
    const list = queryAll(db, "PRAGMA index_list(" + quoteIdent(name) + ")").values;
    const out = [];
    for (const row of list) {
      const indexName = row[1];
      const unique = row[2] ? 1 : 0;
      const origin = row[3] || "";
      const cols = queryAll(db, "PRAGMA index_info(" + quoteIdent(indexName) + ")").values.map((info) =>
        String(info[2]).toLowerCase()
      );
      out.push([origin, unique, cols.join(","), origin === "c" ? String(indexName).toLowerCase() : ""].join("|"));
    }
    out.sort();
    return out;
  }

  function dataSig(db, name) {
    const result = queryAll(db, "SELECT * FROM " + quoteIdent(name));
    const columns = result.columns.map((col) => col.toLowerCase());
    const values = result.values.map(normRow).sort((a, b) => rowKey(a).localeCompare(rowKey(b)));
    return { columns, values };
  }

  function explainError(message) {
    const tips = [message];
    if (/near/i.test(message)) tips.push("语法不完整。请检查关键字、括号、逗号和引号。");
    if (/no such table/i.test(message)) tips.push("资料表不存在。请核对表名，或先建立资料表。");
    if (/no such column/i.test(message)) tips.push("字段不存在。右侧「数据表」里可以查看每一列的名字。");
    if (/UNIQUE constraint/i.test(message)) tips.push("违反唯一约束：这个值已经存在。");
    if (/NOT NULL/i.test(message)) tips.push("违反非空约束：有必填字段没有给值。");
    if (/FOREIGN KEY/i.test(message)) tips.push("违反外键约束：引用的记录不存在，或仍有其他记录引用它。");
    if (/CHECK constraint/i.test(message)) tips.push("违反检查约束：写入的值不在允许范围内。");
    if (/syntax error/i.test(message)) tips.push("如果从讲义复制了语句，请确认没有全形符号。");
    return tips;
  }

  function locateNear(sql, message) {
    const near = message.match(/near "([^"]+)"/i);
    if (!near) return null;
    const token = near[1];
    const at = sql.toLowerCase().indexOf(token.toLowerCase());
    if (at < 0) return null;
    let line = 1;
    let col = 1;
    for (let i = 0; i < at; i++) {
      if (sql[i] === "\n") {
        line++;
        col = 1;
      } else col++;
    }
    return { line, col, length: token.length };
  }

  function compareResults(user, expected, ordered) {
    if (!user || !user.columns || !user.columns.length) {
      return { ok: false, reason: "这题要交出查询结果。请写 SELECT，不要只做插入或更新。" };
    }
    const uc = user.columns.map((col) => col.toLowerCase());
    const ec = expected.columns.map((col) => col.toLowerCase());
    if (uc.join("|") !== ec.join("|")) {
      return {
        ok: false,
        reason: "字段不正确。预期字段：" + expected.columns.join(", "),
      };
    }
    const uv = user.values.map(normRow);
    const ev = expected.values.map(normRow);
    if (ordered) {
      if (rowKey(uv) === rowKey(ev)) return { ok: true };
      const a = uv.slice().sort((x, y) => rowKey(x).localeCompare(rowKey(y)));
      const b = ev.slice().sort((x, y) => rowKey(x).localeCompare(rowKey(y)));
      if (rowKey(a) === rowKey(b)) return { ok: false, reason: "数据内容是对的，但排序和题目要求不一致。" };
    } else {
      const a = uv.slice().sort((x, y) => rowKey(x).localeCompare(rowKey(y)));
      const b = ev.slice().sort((x, y) => rowKey(x).localeCompare(rowKey(y)));
      if (rowKey(a) === rowKey(b)) return { ok: true };
    }
    if (uv.length !== ev.length) {
      return { ok: false, reason: "行数不对。你的结果 " + uv.length + " 行，预期 " + ev.length + " 行。" };
    }
    return { ok: false, reason: "结果和预期不一致。可以打开「预期结果」对照。" };
  }

  function compareState(userDb, solDb) {
    const yours = tableNames(userDb).map((name) => name.toLowerCase());
    const expected = tableNames(solDb).map((name) => name.toLowerCase());
    const ySet = new Set(yours);
    const eSet = new Set(expected);
    const notes = [];
    for (const name of expected) {
      if (!ySet.has(name)) notes.push("缺少资料表 " + name);
    }
    for (const name of yours) {
      if (!eSet.has(name)) notes.push("多了资料表 " + name);
    }
    const diffs = [];
    for (const name of expected) {
      if (!ySet.has(name)) continue;
      const actualName = tableNames(userDb).find((item) => item.toLowerCase() === name);
      const expectedName = tableNames(solDb).find((item) => item.toLowerCase() === name);
      const yCols = columnSig(userDb, actualName);
      const eCols = columnSig(solDb, expectedName);
      if (rowKey(yCols) !== rowKey(eCols)) {
        notes.push(name + " 的字段、类型、主键、非空或默认值不一致");
        diffs.push({ name, yours: dataSig(userDb, actualName), expected: dataSig(solDb, expectedName) });
        continue;
      }
      const ySql = tableSql(userDb, actualName).toLowerCase();
      const eSql = tableSql(solDb, expectedName).toLowerCase();
      if (eSql.includes("autoincrement") && !ySql.includes("autoincrement")) {
        notes.push(name + " 需要自动编号 AUTOINCREMENT");
      }
      if (rowKey(fkSig(userDb, actualName)) !== rowKey(fkSig(solDb, expectedName))) {
        notes.push(name + " 的外键不一致");
      }
      if (rowKey(indexSig(userDb, actualName)) !== rowKey(indexSig(solDb, expectedName))) {
        notes.push(name + " 的索引或唯一约束不一致");
      }
      const yData = dataSig(userDb, actualName);
      const eData = dataSig(solDb, expectedName);
      if (rowKey(yData.columns) !== rowKey(eData.columns) || rowKey(yData.values) !== rowKey(eData.values)) {
        notes.push(name + " 的资料不一致：你的 " + yData.values.length + " 行，预期 " + eData.values.length + " 行");
        diffs.push({ name, yours: yData, expected: eData });
      }
    }
    const yViews = viewNames(userDb).map((name) => name.toLowerCase());
    const eViews = viewNames(solDb).map((name) => name.toLowerCase());
    for (const name of eViews) {
      if (!yViews.includes(name)) notes.push("缺少视图 " + name);
    }
    for (const name of yViews) {
      if (!eViews.includes(name)) notes.push("多了视图 " + name);
    }
    for (const name of eViews) {
      if (!yViews.includes(name)) continue;
      const actualName = viewNames(userDb).find((item) => item.toLowerCase() === name);
      const expectedName = viewNames(solDb).find((item) => item.toLowerCase() === name);
      let yData;
      let eData;
      try {
        yData = dataSig(userDb, actualName);
        eData = dataSig(solDb, expectedName);
      } catch (error) {
        notes.push("视图 " + name + " 无法查询：" + error.message);
        continue;
      }
      if (rowKey(yData.columns) !== rowKey(eData.columns)) {
        notes.push("视图 " + name + " 的字段不一致。预期：" + eData.columns.join(", "));
      } else if (rowKey(yData.values) !== rowKey(eData.values)) {
        notes.push("视图 " + name + " 的资料不一致：你的 " + yData.values.length + " 行，预期 " + eData.values.length + " 行");
        diffs.push({ name, yours: yData, expected: eData });
      }
    }
    return { ok: notes.length === 0, notes, diffs };
  }

  function probesPass(db, probes) {
    for (const probe of probes || []) {
      db.run("SAVEPOINT sqllab_probe");
      let ok = true;
      try {
        for (const part of prepareParts(probe.sql)) runStatement(db, part);
      } catch (error) {
        ok = false;
      }
      try {
        db.run("ROLLBACK TO sqllab_probe");
        db.run("RELEASE sqllab_probe");
      } catch (error) {
        /* The probe already failed; keep checking the flag below. */
      }
      if (ok !== probe.ok) {
        return { ok: false, message: probe.message || "约束行为和预期不一致。" };
      }
    }
    return { ok: true };
  }

  function blocked(sql) {
    return /\b(attach|detach|load_extension)\b/i.test(sql);
  }

  function openDatabase(SQL, sqlText) {
    const db = new SQL.Database();
    db.run("PRAGMA foreign_keys = ON;");
    runScript(db, sqlText || "SELECT 1;");
    runScript(
      db,
      "CREATE TABLE IF NOT EXISTS dual (dummy TEXT); INSERT INTO dual SELECT 'X' WHERE NOT EXISTS (SELECT 1 FROM dual);"
    );
    return db;
  }

  function restore(SQL, bytes) {
    const db = new SQL.Database(bytes);
    db.run("PRAGMA foreign_keys = ON;");
    return db;
  }

  function grade(SQL, question, studentSql, setupSql) {
    const original = studentSql || "";
    if (!original.trim()) {
      return { ok: false, kind: "empty", message: "请先写 SQL。", problems: [], db: null };
    }
    const full = original.search(FULLWIDTH);
    if (full >= 0) {
      let line = 1;
      let col = 1;
      for (let i = 0; i < full; i++) {
        if (original[i] === "\n") {
          line++;
          col = 1;
        } else col++;
      }
      return {
        ok: false,
        kind: "error",
        message: "侦测到全形符号「" + original[full] + "」。讲义提醒：全形逗号、引号或括号会让 SQL 执行失败。请改成英文符号。",
        problems: [{ line, col, length: 1, severity: "error", message: "请把全形符号改成英文符号" }],
        db: null,
      };
    }
    if (blocked(original)) {
      return {
        ok: false,
        kind: "error",
        message: "这个练习环境不支持附加其他数据库。",
        problems: [{ line: 1, col: 1, length: 1, severity: "error", message: "不支持 ATTACH / load_extension" }],
        db: null,
      };
    }

    let db = null;
    try {
      db = openDatabase(SQL, setupSql);
      var userResult = runScript(db, original);
    } catch (error) {
      if (db) db.close();
      const spot = locateNear(original, error.message) || { line: 1, col: 1, length: 1 };
      return {
        ok: false,
        kind: "error",
        message: explainError(error.message).join(" "),
        problems: [{ line: spot.line, col: spot.col, length: spot.length || 1, severity: "error", message: error.message }],
        db: null,
      };
    }

    const missing = (question.mustContain || []).filter(
      (word) => !new RegExp("\\b" + word + "\\b", "i").test(original)
    );
    if (missing.length) {
      return {
        ok: false,
        kind: "wrong",
        message: "脚本还缺少题目要求的语句：" + missing.join("、") + "。",
        problems: [{ line: 1, col: 1, length: 1, severity: "warning", message: "缺少 " + missing.join(", ") }],
        db,
        userResult,
      };
    }

    let solDb = null;
    try {
      solDb = openDatabase(SQL, setupSql);
      const expectedResult = runScript(solDb, question.solution);
      if (question.mode === "query") {
        const ordered = /\border\s+by\b/i.test(question.solution);
        const cmp = compareResults(userResult, expectedResult, ordered);
        if (!cmp.ok) {
          return {
            ok: false,
            kind: "wrong",
            message: cmp.reason,
            problems: [{ line: 1, col: 1, length: 1, severity: "warning", message: cmp.reason }],
            db,
            userResult,
            expectedResult,
          };
        }
        return { ok: true, kind: "pass", message: "通过。查询结果与预期一致。", problems: [], db, userResult, expectedResult };
      }
      const state = compareState(db, solDb);
      if (!state.ok) {
        return {
          ok: false,
          kind: "wrong",
          message: state.notes.join("；") + "。",
          problems: state.notes.map((note) => ({ line: 1, col: 1, length: 1, severity: "warning", message: note })),
          db,
          userResult,
          diffs: state.diffs,
        };
      }
      const probed = probesPass(db, question.probes);
      if (!probed.ok) {
        return {
          ok: false,
          kind: "wrong",
          message: probed.message,
          problems: [{ line: 1, col: 1, length: 1, severity: "warning", message: probed.message }],
          db,
        };
      }
      return { ok: true, kind: "pass", message: "通过。资料表与预期一致。", problems: [], db, userResult };
    } catch (error) {
      return {
        ok: false,
        kind: "error",
        message: "判题时出现内部错误：" + error.message,
        problems: [{ line: 1, col: 1, length: 1, severity: "error", message: error.message }],
        db,
      };
    } finally {
      if (solDb) solDb.close();
    }
  }

  function readSchema(db) {
    return tableNames(db).map((name) => ({
      name,
      columns: queryAll(db, "PRAGMA table_info(" + quoteIdent(name) + ")").values.map((col) => ({
        name: col[1],
        type: col[2] || "",
        notnull: !!col[3],
        pk: !!col[5],
      })),
    }));
  }

  window.SqlLab = {
    init(locateFile) {
      return initSqlJs({ locateFile }).then((SQL) => {
        this.SQL = SQL;
        return SQL;
      });
    },
    openDatabase(sqlText) {
      return openDatabase(this.SQL, sqlText);
    },
    restore(bytes) {
      return restore(this.SQL, bytes);
    },
    grade(question, studentSql, setupSql) {
      return grade(this.SQL, question, studentSql, setupSql);
    },
    readSchema,
    queryAll,
    quoteIdent,
  };
})();
