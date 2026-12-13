# SQL Lab · VIT2605

在线地址：https://ronnietom.github.io/sql-lab-vit2605/

浏览器里刷 SQL 的练习站，覆盖查询、写入、更改、删除、建表、约束、视图、索引和事务。

## 功能

- **打字模式**：VS Code 风格编辑器，Tab 自动补全，`Shift+Enter` 运行
- **拼装模式**：多邻国式拖拽/点击词块，拼出完整 SQL 再提交
- 题库 300+ 题，按分类筛选，进度保存在本地浏览器
- **IA 模考**（`ia.html`）：模拟卷、参考 IA、评分标准，答卷保存在本地
- 左侧题目区参考主流刷题站：题库抽屉 + 题目 / 表结构 / 提示分栏

## 本地运行

```bash
# Windows
start.bat

# 或任意环境
python -m http.server 8765
```

打开 <http://127.0.0.1:8765/>

## 快捷键

| 快捷键 | 作用 |
| --- | --- |
| `Shift+Enter` | 运行当前 SQL |
| `Alt+N` | 下一题 |

## 技术

纯前端：Monaco Editor + sql.js（SQLite WASM）。对讲义中常见 Oracle 写法做了兼容转换。
