// Синтаксична перевірка текстів запитів граматикою tree-sitter-bsl (SDBL) без платформи 1С.
// Імен таблиць і полів не перевіряє: для цього - tools/check_queries.ps1 на базі.
//
// Використання: node check-queries.mjs <файл.json> [...]
//   файл - результат tools/query_texts.py ([{file, line, text, partial}]) або документ mcp1c.settings
//   з користувацькими інструментами (deploy/packs/*.json).
import { readFileSync } from "node:fs";
import { basename } from "node:path";
import Parser from "tree-sitter";
import languages from "tree-sitter-bsl";

const parser = new Parser();
parser.setLanguage(languages.sdbl);

// Граматика знає лише російські літери, а платформа дозволяє в іменах і українські: перед розбором
// вони замінюються схожими, довжина тексту не змінюється.
const LETTERS = { і: "и", І: "И", ї: "и", Ї: "И", є: "е", Є: "Е", ґ: "г", Ґ: "Г" };

// Пропущений параметр віртуальної таблиці - «Остатки(&Дата, , , Умова)» - граматика розбирає не завжди,
// тож на його місце підставляється НЕОПРЕДЕЛЕНО. Рядкові літерали й коментарі не змінюються.
function normalize(text) {
  const parts = text.replace(/[іІїЇєЄґҐ]/g, (letter) => LETTERS[letter]).split(/("(?:[^"]|"")*"|\/\/[^\n]*)/);
  let previous = "";
  return parts
    .map((part, index) => {
      if (index % 2 === 1) {
        if (part.startsWith('"')) previous = '"';
        return part;
      }
      let result = "";
      for (const symbol of part) {
        if ((symbol === "," || symbol === ")") && (previous === "," || (previous === "(" && symbol === ","))) {
          result += "НЕОПРЕДЕЛЕНО";
        }
        if (/\S/.test(symbol)) previous = symbol;
        result += symbol;
      }
      return result;
    })
    .join("");
}

function syntaxErrors(text) {
  const source = normalize(text);
  const tree = parser.parse((offset) => source.slice(offset, offset + 4096));
  const errors = [];
  const visit = (node) => {
    if (node.isError || node.isMissing) {
      errors.push({ row: node.startPosition.row, what: node.isMissing ? `expected ${node.type}` : "syntax error" });
      if (node.isError) return;
    }
    for (const child of node.children) if (child.hasError || child.isMissing) visit(child);
  };
  if (tree.rootNode.hasError) visit(tree.rootNode);
  return errors;
}

function queries(path) {
  const document = JSON.parse(readFileSync(path, "utf8"));
  if (Array.isArray(document)) return document.filter((item) => !item.partial);
  return (document.tools ?? [])
    .filter((tool) => tool.kind === "query")
    .map((tool) => ({ file: `${basename(path)}: ${tool.name}`, line: 1, text: tool.query }));
}

const files = process.argv.slice(2);
if (files.length === 0) {
  console.error("usage: node check-queries.mjs <file.json> [...]");
  process.exit(2);
}

let total = 0;
let count = 0;
for (const path of files) {
  for (const { file, line, text } of queries(path)) {
    count += 1;
    for (const { row, what } of syntaxErrors(text)) {
      console.log(`${file}:${line + row}: ${what} near: ${text.split("\n")[row].trim().slice(0, 100)}`);
      total += 1;
    }
  }
}
console.log(`${count} query text(s), ${total} syntax error(s)`);
process.exit(total > 0 ? 1 : 0);
