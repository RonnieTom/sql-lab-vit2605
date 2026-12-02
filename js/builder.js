/* Duolingo-style SQL tile builder */
(function () {
  const DISTRACTORS = [
    "SELECT", "FROM", "WHERE", "AND", "OR", "NOT", "IN", "LIKE", "BETWEEN",
    "ORDER", "BY", "GROUP", "HAVING", "JOIN", "LEFT", "INNER", "ON", "AS",
    "INSERT", "INTO", "VALUES", "UPDATE", "SET", "DELETE", "CREATE", "TABLE",
    "ALTER", "DROP", "INDEX", "VIEW", "DISTINCT", "NULL", "IS", "LIMIT",
    "COUNT", "SUM", "AVG", "MIN", "MAX", "ROUND", "ASC", "DESC", "*", ",",
    "=", ">", "<", ">=", "<=", "<>", "(", ")", ";", "PRIMARY", "KEY",
  ];

  function tokenize(sql) {
    const src = String(sql || "").trim();
    const tokens = [];
    let i = 0;
    while (i < src.length) {
      const c = src[i];
      if (/\s/.test(c)) {
        i++;
        continue;
      }
      if (c === "'" || c === '"') {
        const quote = c;
        let j = i + 1;
        let out = c;
        while (j < src.length) {
          out += src[j];
          if (src[j] === quote) {
            if (src[j + 1] === quote) {
              out += src[j + 1];
              j += 2;
              continue;
            }
            j++;
            break;
          }
          j++;
        }
        tokens.push(out);
        i = j;
        continue;
      }
      if (/[A-Za-z_]/.test(c)) {
        let j = i + 1;
        while (j < src.length && /[A-Za-z0-9_.$]/.test(src[j])) j++;
        tokens.push(src.slice(i, j));
        i = j;
        continue;
      }
      if (/[0-9]/.test(c) || (c === "." && /[0-9]/.test(src[i + 1] || ""))) {
        let j = i + 1;
        while (j < src.length && /[0-9.]/.test(src[j])) j++;
        tokens.push(src.slice(i, j));
        i = j;
        continue;
      }
      if ((c === "<" || c === ">" || c === "!" || c === "=") && src[i + 1] === "=") {
        tokens.push(src.slice(i, i + 2));
        i += 2;
        continue;
      }
      if (c === "<" && src[i + 1] === ">") {
        tokens.push("<>");
        i += 2;
        continue;
      }
      if (c === "|" && src[i + 1] === "|") {
        tokens.push("||");
        i += 2;
        continue;
      }
      tokens.push(c);
      i++;
    }
    return tokens;
  }

  function kindOf(token) {
    if (/^'.*'$/.test(token) || /^".*"$/.test(token)) return "str";
    if (/^[A-Za-z_][A-Za-z0-9_.$]*$/.test(token) && DISTRACTORS.includes(token.toUpperCase())) return "kw";
    if (/^[=<>!]+$/.test(token) || token === "*" || token === "," || token === "(" || token === ")" || token === ";" || token === "||") return "op";
    if (/^[A-Za-z_]/.test(token)) return "kw";
    return "op";
  }

  function joinTokens(tokens) {
    let out = "";
    for (let i = 0; i < tokens.length; i++) {
      const t = tokens[i];
      const prev = tokens[i - 1];
      const noSpaceBefore = !prev || prev === "(" || t === ")" || t === "," || t === ";" || prev === ".";
      const noSpaceAfterDot = prev === ".";
      if (i === 0 || noSpaceBefore || noSpaceAfterDot || t === ".") out += t;
      else out += " " + t;
    }
    return out.trim();
  }

  function shuffle(list) {
    const arr = list.slice();
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = arr[i];
      arr[i] = arr[j];
      arr[j] = tmp;
    }
    return arr;
  }

  function uniquePush(list, seen, value) {
    const key = value;
    if (!value || seen.has(key)) return;
    seen.add(key);
    list.push(value);
  }

  function buildPuzzle(solution, schema) {
    const answer = tokenize(solution);
    if (!answer.length) return { answer: [], pool: [] };

    const pool = answer.slice();
    const seen = new Set(pool);
    const extras = DISTRACTORS.slice();
    (schema || []).forEach((table) => {
      extras.push(table.name);
      (table.columns || []).forEach((col) => extras.push(col.name));
    });

    let guard = 0;
    while (pool.length < Math.min(answer.length + 8, answer.length * 2 + 4) && guard < 80) {
      const pick = extras[Math.floor(Math.random() * extras.length)];
      uniquePush(pool, seen, pick);
      guard++;
    }

    return {
      answer,
      pool: shuffle(pool).map((text, index) => ({
        id: "t" + index + "_" + Math.random().toString(36).slice(2, 7),
        text,
        kind: kindOf(text),
      })),
    };
  }

  window.SqlBuilder = { tokenize, joinTokens, buildPuzzle, kindOf };
})();
