"""Describes an mcp1c settings pack and turns it into an mcp1c.settings document (see build.py).

The query text of a check (<tool name>.sdbl) consists of two parts:

    // @issues   batch queries that put the rows with problems into a temporary table (Check.issues)
    // @result   the last queries of the batch: what the model sees

The @issues parts of all checks make up the query of the summary tool: it counts the same rows that the
separate tools show, so the summary never disagrees with the details. Other tools have no markers.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

BUILT_IN = {
    "get_context", "list_objects", "describe_object", "find_objects", "get_object", "query_records", "get_balances",
    "get_turnovers", "get_slice", "list_reports", "describe_report", "run_report", "execute_query", "fulltext_search",
}
TOOL_NAME = re.compile(r"[a-z][a-z0-9_]{2,63}")
TOKEN = re.compile(r'//[^\n]*|"(?:[^"]|"")*"|&[^\W\d]\w*|[^\W\d]\w*|\d+(?:\.\d+)?|\S')
LATIN = re.compile(r"[A-Za-z]")
CYRILLIC = re.compile(r"[А-Яа-яЁёІіЇїЄєҐґ]")
# The tool descriptions go into every request to the model, so they have to stay short.
MAX_DESCRIPTION = 350


@dataclass
class Param:
    """Tool parameter: the model sees name, the query uses &query."""

    name: str
    query: str
    types: str
    description: str
    required: bool = False
    default: object = None
    allowed: list | None = None

    def document(self) -> dict:
        return {
            "name": self.name,
            "queryParameter": self.query,
            "types": self.types,
            "description": self.description,
            "required": self.required,
            "list": False,
            "default": "" if self.default is None else json.dumps(self.default, ensure_ascii=False),
            "allowed": "" if self.allowed is None else json.dumps(self.allowed, ensure_ascii=False),
            "profileParameter": "",
        }


@dataclass
class Tool:
    """Custom query tool; Pack reads its text from <name>.sdbl."""

    name: str
    title: str
    description: str
    params: list[Param]
    row_limit: int = 100
    text: str = ""

    def query(self) -> str:
        return strip_markers(self.text)


@dataclass
class Check(Tool):
    """Tool that looks for problems; the summary tool counts the rows of its issues table, and the daily controller
    (docs/controller.md) runs the check itself and compares its rows with the previous report."""

    issues: str = ""  # temporary table created by the @issues part
    amount: str = ""  # its field to sum up; empty - the check has no amount
    advice: str = ""  # what to do: a column of the summary
    keys: list[str] = field(default_factory=list)  # columns that identify a row in the next report
    show: list[str] = field(default_factory=list)  # columns in a message; "?" - only when the values differ
    total: list[str] = field(default_factory=list)  # number columns whose sum the report shows
    arguments: dict = field(default_factory=dict)  # constant arguments of the controller

    def controller(self) -> dict:
        return {"arguments": self.arguments, "keys": self.keys, "show": self.show, "total": self.total,
                "advice": self.advice}

    def issues_text(self) -> str:
        return section(self.text, "issues")


@dataclass
class Summary(Tool):
    """Tool whose query is composed of the @issues parts of the checks: one row per check."""

    checks: list[Check] = field(default_factory=list)
    replace: dict[str, str] = field(default_factory=dict)  # query parameter of a check -> of the summary

    def query(self) -> str:
        parts, rows = [], []
        for number, check in enumerate(self.checks, 1):
            text = check.issues_text()
            for old, new in self.replace.items():
                text = re.sub(rf"&{old}\b", f"&{new}", text)
            parts.append(f"// {check.title}\n{text}")
            amount = f"ЕСТЬNULL(СУММА(Таблица{number}.{check.amount}), 0)" if check.amount else "НЕОПРЕДЕЛЕНО"
            values = [
                (str(number), "Номер"),
                (literal(check.title), "Перевірка"),
                ("КОЛИЧЕСТВО(*)", "Знайдено"),
                (amount, "Сума"),
                (literal(check.name), "Інструмент"),
                (literal(check.advice), "ЩоРобити"),
            ]
            columns = ",\n".join(f"\t{value} КАК {alias}" if number == 1 else f"\t{value}" for value, alias in values)
            rows.append(f"ВЫБРАТЬ\n{columns}\nИЗ\n\t{check.issues} КАК Таблица{number}")
        parts.append("\n\nОБЪЕДИНИТЬ ВСЕ\n\n".join(rows) + "\n\nУПОРЯДОЧИТЬ ПО\n\tНомер")
        return "\n;\n\n".join(parts) + "\n"


@dataclass
class Prompt:
    name: str
    title: str
    description: str
    text: str
    arguments: list[dict] = field(default_factory=list)


@dataclass
class Pack:
    """Pack: a profile with the tools and prompts assigned to it."""

    file: str
    folder: Path
    doc: Path  # description of the pack for people: it has to mention every tool and prompt
    profile: dict
    tools: list[Tool]
    prompts: list[Prompt] = field(default_factory=list)

    def __post_init__(self) -> None:
        for tool in self.tools:
            if not isinstance(tool, Summary):
                tool.text = (self.folder / f"{tool.name}.sdbl").read_text(encoding="utf-8")

    def document(self) -> dict:
        profiles = [self.profile["name"]]
        return {
            "format": "mcp1c.settings",
            "formatVersion": 1,
            "profiles": [self.profile],
            "tools": [
                {
                    "name": tool.name,
                    "title": tool.title,
                    "kind": "query",
                    "description": tool.description,
                    "query": tool.query(),
                    "rowLimit": tool.row_limit,
                    **({"check": tool.controller()} if isinstance(tool, Check) else {}),
                    "parameters": [param.document() for param in tool.params],
                    "profiles": profiles,
                }
                for tool in self.tools
            ],
            "prompts": [
                {
                    "name": prompt.name,
                    "title": prompt.title,
                    "description": prompt.description,
                    "text": prompt.text,
                    "arguments": prompt.arguments,
                    "profiles": profiles,
                }
                for prompt in self.prompts
            ],
        }

    def problems(self) -> list[str]:
        """Mistakes that otherwise only an import into a base would show."""
        found: list[str] = []
        names = [tool.name for tool in self.tools]
        for name in sorted({name for name in names if names.count(name) > 1}):
            found.append(f"{name}: duplicate tool name")
        for tool in self.tools:
            found.extend(f"{tool.name}: {text}" for text in tool_problems(tool))
        for path in sorted(self.folder.glob("*.sdbl")):
            if path.stem not in names:
                found.append(f"{path.name}: there is no tool with this name")
        doc = self.doc.read_text(encoding="utf-8")
        for name in names + [prompt.name for prompt in self.prompts]:
            if f"`{name}`" not in doc:
                found.append(f"{name}: is not mentioned in {self.doc.name}")
        texts = {f"tool {tool.name}": tool.description for tool in self.tools}
        texts.update({f"prompt {prompt.name}": prompt.text for prompt in self.prompts})
        for owner, text in texts.items():
            for name in re.findall(r"\b((?:check|account)_[a-z_]+)\b", text):
                if name not in names:
                    found.append(f"{owner}: refers to unknown tool {name}")
        for prompt in self.prompts:
            arguments = {item["name"] for item in prompt.arguments}
            for name in sorted(set(re.findall(r"{{(\w+)}}", prompt.text)) ^ arguments):
                found.append(f"prompt {prompt.name}: argument {name} is not described or not used")
        return found


def literal(text: str) -> str:
    """String literal of the query language."""
    return '"' + text.replace('"', '""') + '"'


def section(text: str, name: str) -> str:
    """Part of a query file after the marker // @name, without the final semicolon."""
    match = re.search(rf"^// @{name}[ \t]*\n(.*?)(?=^// @\w|\Z)", text, re.DOTALL | re.MULTILINE)
    return match.group(1).strip().rstrip(";").rstrip() if match else ""


def strip_markers(text: str) -> str:
    """Query text without the part markers and the header comment of the file."""
    issues, result = section(text, "issues"), section(text, "result")
    if issues and result:
        return f"{issues}\n;\n\n{result}\n"
    return re.sub(r"\A(?://[^\n]*\n)+", "", text).strip() + "\n"


def tokens(text: str) -> list[str]:
    return [token for token in TOKEN.findall(text) if not token.startswith("//")]


def tool_problems(tool: Tool) -> list[str]:
    found: list[str] = []
    if not TOOL_NAME.fullmatch(tool.name) or tool.name in BUILT_IN:
        found.append("invalid tool name")
    if not 0 < len(tool.title) <= 100:
        found.append("the title must have 1 to 100 characters")
    if not 0 < len(tool.description) <= MAX_DESCRIPTION:
        found.append(f"the description has {len(tool.description)} characters, the limit is {MAX_DESCRIPTION}")
    for param in tool.params:
        if len(param.description) > 500 or len(param.types) > 500:
            found.append(f"parameter {param.name}: description or types longer than 500 characters")
        if param.allowed is not None and param.default is not None and param.default not in param.allowed:
            found.append(f"parameter {param.name}: the default value is not allowed")

    query = tool.query()
    words = tokens(query)
    used = {word[1:] for word in words if word.startswith("&")}
    described = {param.query for param in tool.params}
    found.extend(f"query parameter &{name} is not described" for name in sorted(used - described))
    found.extend(f"parameter &{name} is not used in the query" for name in sorted(described - used))
    for word in dict.fromkeys(words):
        if not word.startswith('"') and LATIN.search(word) and CYRILLIC.search(word) and word.upper() != "ЕСТЬNULL":
            found.append(f"mixed alphabets in «{word}»")
    tables = [after for word, after in zip(words, words[1:]) if word.upper() == "ПОМЕСТИТЬ"]
    found.extend(f"temporary table {name} is created twice" for name in sorted({t for t in tables if tables.count(t) > 1}))
    if tables and "ПОМЕСТИТЬ" in tokens(query.rsplit(";", 1)[-1]):
        found.append("the last query of the batch must return rows")
    if isinstance(tool, Check):
        if tool.issues not in tables or tool.issues not in tokens(tool.issues_text()):
            found.append(f"the @issues part does not create the table {tool.issues or '?'}")
        if not tool.advice:
            found.append("no advice for the summary")
        if not tool.keys or not tool.show:
            found.append("no key columns or columns of a message for the controller")
        if bool(tool.amount) != bool(tool.total):
            found.append("the summary and the controller must both have an amount or both have none")
        columns = set(re.findall(r"\bКАК\s+(\w+)", section(tool.text, "result")))
        for name in [*tool.keys, *tool.show, *tool.total]:
            if name.rstrip("?") not in columns:
                found.append(f"the controller uses unknown column {name}")
        for name in tool.arguments:
            if name not in {param.name for param in tool.params}:
                found.append(f"the controller passes unknown argument {name}")
    return found
