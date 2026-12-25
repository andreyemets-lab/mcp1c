#!/usr/bin/env python3
"""OpenAI-compatible server stub: checks filling of catalogs (docs/content.md) and prices of competitors
(docs/prices.md) without a model, a key and expenses.

Listens on localhost and answers POST <any path>/chat/completions. The answer is built from the prompt itself: the stub
reads the list of texts ("f1 - ...") or the sites and the currency from the instructions and the data of the elements
("### Елемент 1") from the request, so a correct answer passes the checks of the server (numbers, language, length). The
model name selects the behaviour:

  ok          correct texts; three offers with close prices
  numbers     a number that is not in the data; the correction request removes it
  stubborn    the same, but the correction does not help
  markup      HTML with a script, a foreign link and unclosed tags
  batch       not JSON when the request has several elements
  skip        leaves out the second element
  reject      HTTP 400 when the request has several elements
  reject-all  HTTP 400 for every request
  no-effort   HTTP 400 when the request sets the reasoning effort
  key         HTTP 401
  busy        HTTP 503
  slow        a correct answer after 5 seconds

Only prices (the shops are invented, so their pages do not open):

  spread      one of the offers is ten times cheaper than the others
  bad         offers that must not be taken into account: another product, currency, no stock, home and search pages
  none        no offers
  pages       existing pages of iana.org: one without a price and one that is missing

Usage: python tools/model_stub.py [--port 8391] [--log requests.jsonl]
In 1C: "Провайдери моделей", kind "OpenAI-сумісний", address http://localhost:8391/v1, model - one of the names above.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LATIN = dict(zip("абвгґдеєжзиіїйклмнопрстуфхцчшщьюяыэъё", [
    "a", "b", "v", "h", "g", "d", "e", "ie", "zh", "z", "y", "i", "i", "i", "k", "l", "m", "n", "o", "p", "r", "s", "t",
    "u", "f", "kh", "ts", "ch", "sh", "shch", "", "iu", "ia", "y", "e", "", "e"]))
RUSSIAN = str.maketrans("іїєґІЇЄҐ", "ииегИИЕГ")
UKRAINIAN = str.maketrans("ыэёъЫЭЁЪ", "иеє'ИЕЄ'")
FOREIGN_NUMBER = "98765"


def in_language(text: str, language: str) -> str:
    """The text without letters that the language does not have."""
    if language.startswith("рос"):
        return text.translate(RUSSIAN)
    if language.startswith("укр") or not language:
        return text.translate(UKRAINIAN)
    result = []
    for char in text:
        latin = LATIN.get(char.lower())
        result.append(char if latin is None else latin.capitalize() if char.isupper() else latin)
    return "".join(result)


def parse_texts(instructions: str) -> list[dict]:
    """The texts listed in the instructions: key, language, format, the field to translate and the length limit."""
    texts = []
    for line in instructions.splitlines():
        match = re.match(r"(f\d+) - (.*)", line)
        if match:
            rest = match.group(2)
            find = lambda pattern: (re.search(pattern, rest) or [None, ""])[1]
            texts.append({
                "key": match.group(1),
                "language": find(r"Мова: ([^.]+)\."),
                "html": "Формат: HTML" in rest,
                "field": find(r"Переклад поля «(.+?)»\."),
                "limit": int(find(r"до (\d+) символів") or 0),
            })
    return texts


def parse_elements(prompt: str) -> list[dict]:
    """Elements of the request: number and field values by their names."""
    elements = []
    for block in re.split(r"^### Елемент ", prompt, flags=re.M)[1:]:
        number, _, body = block.partition("\n")
        body = body.split("\nПопередні тексти:")[0]
        fields: dict[str, str] = {}
        name = ""
        for line in body.splitlines():
            match = re.match(r"([^:]{1,100}):(?: (.*))?$", line)
            if match and (match.group(2) is not None or not name):
                name = match.group(1)
                fields[name] = match.group(2) or ""
            elif match and match.group(2) is None:
                name = match.group(1)
                fields[name] = ""
            elif name:
                fields[name] = (fields[name] + "\n" + line).strip()
        elements.append({"n": int(number), "fields": fields})
    return elements


def compose(text: dict, element: dict, mode: str, correction: bool) -> str:
    fields = element["fields"]
    if text["field"]:
        result = in_language(fields.get(text["field"], ""), text["language"])
    else:
        lines = [f"{name}: {value}" for name, value in fields.items() if value and "\n" not in value]
        lines = [in_language(line, text["language"]) for line in lines] or ["-"]
        if not text["html"]:
            result = ". ".join(lines)
        elif mode == "markup":
            result = ('```html\n<h1>' + lines[0] + '</h1><script>alert(1)</script><p onclick="x()">' + lines[0]
                      + '<ul><li>' + "<li>".join(lines) + '</ul><a href="http://example.com">тут</a>\n```')
        else:
            result = f"<p>{lines[0]}</p>\n<ul>" + "".join(f"<li>{line}</li>" for line in lines) + "</ul>"
    if result and (mode == "stubborn" or mode == "numbers" and not correction):
        result += f"<p>{FOREIGN_NUMBER}</p>" if text["html"] else f" {FOREIGN_NUMBER}"
    if text["limit"] and not text["html"]:
        result = result[: text["limit"]]
    return result


def compose_offers(instructions: str, element: dict, mode: str) -> dict:
    """Offers of shops for one product: the sites of the task go first, the price depends on the element's number."""
    currency = (re.search(r"у валюті ([A-Z]{3})", instructions) or [None, "UAH"])[1]
    sites = (re.search(r"на цих сайтах: ([^ ]+(?:, [^ ]+)*)\.(?: |$)", instructions, flags=re.M) or [None, ""])[1]
    shops = [site for site in sites.split(", ") if site] + [f"shop-{letter}.example.com" for letter in "abc"]
    title = next((value for value in element["fields"].values() if value), "-")
    price = 1000 + 10 * element["n"]

    def offer(shop: str, value: float, **changes: object) -> dict:
        return {"url": f"https://{shop}/product/{element['n']}", "title": title, "price": value, "currency": currency,
                "in_stock": "yes", "match": "exact", **changes}

    if mode == "none":
        return {"offers": [], "comment": "Товару не знайдено"}
    if mode == "pages":
        return {"offers": [offer("www.iana.org", price, url="https://www.iana.org/domains/reserved"),
                           offer("www.iana.org", price, url="https://www.iana.org/missing-page-of-the-stub")],
                "comment": ""}
    offers = [offer(shop, round(price * (1 + index * 0.05), 2)) for index, shop in enumerate(shops[:3])]
    if mode == "spread":
        offers.append(offer("spare-parts.example.com", price / 10))
    elif mode == "bad":
        offers = [offer("similar.example.com", price, match="similar"),
                  offer("stock.example.com", price, in_stock="no"),
                  offer("currency.example.com", price, currency="USD"),
                  offer("home.example.com", price, url="https://home.example.com/"),
                  offer("search.example.com", price, url="https://search.example.com/search?q=1")]
    return {"offers": offers, "comment": ""}


def respond(body: dict) -> tuple[int, dict]:
    """HTTP code and the answer of the "model"."""
    mode = str(body.get("model", "ok"))
    messages = body.get("messages", [])
    instructions = "\n".join(str(m.get("content", "")) for m in messages if m.get("role") in ("system", "developer"))
    prompt = "\n".join(str(m.get("content", "")) for m in messages if m.get("role") == "user")
    elements = parse_elements(prompt)
    if mode == "key":
        return 401, {"error": {"message": "Incorrect API key provided", "type": "invalid_request_error"}}
    if mode == "busy":
        return 503, {"error": {"message": "The server is overloaded", "type": "server_error"}}
    if mode == "no-effort" and "reasoning_effort" in body:
        return 400, {"error": {"message": "This model does not support reasoning", "type": "invalid_request_error"}}
    if mode == "reject-all" or mode == "reject" and len(elements) > 1:
        return 400, {"error": {"message": "This request was rejected by the stub", "type": "invalid_request_error"}}
    if mode == "slow":
        time.sleep(5)
    texts = parse_texts(instructions)
    correction = prompt.startswith("Виправ тексти")
    items = []
    for index, element in enumerate(elements):
        if mode == "skip" and index == 1:
            continue
        if "offers" in instructions:
            items.append({"n": element["n"], **compose_offers(instructions, element, mode)})
        else:
            items.append({"n": element["n"], **{t["key"]: compose(t, element, mode, correction) for t in texts}})
    content = json.dumps({"items": items}, ensure_ascii=False)
    if mode == "batch" and len(elements) > 1:
        content = "Ось відповідь: " + content[:40]
    return 200, {
        "id": "stub", "object": "chat.completion", "model": mode,
        "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": (len(instructions) + len(prompt)) // 3, "completion_tokens": len(content) // 3},
    }


class Handler(BaseHTTPRequestHandler):
    log_path = ""

    def do_POST(self) -> None:  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if not self.path.endswith("/chat/completions"):
            self.reply(404, {"error": {"message": "Unknown path " + self.path}})
            return
        code, answer = respond(body)
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8") as log:
                log.write(json.dumps({"request": body, "code": code, "answer": answer}, ensure_ascii=False) + "\n")
        self.reply(code, answer)

    def reply(self, code: int, answer: dict) -> None:
        data = json.dumps(answer, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write("%s %s\n" % (self.log_date_time_string(), format % args))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8391)
    parser.add_argument("--log", default="", help="write requests and answers to this file, one JSON per line")
    args = parser.parse_args()
    Handler.log_path = args.log
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Model stub: http://localhost:{args.port}/v1", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
