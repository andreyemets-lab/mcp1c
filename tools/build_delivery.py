#!/usr/bin/env python3
"""Builds the EDT project of the mcp1c delivery configuration (platform 8.3.6+) from the extension sources.

Old bases that cannot use extensions get mcp1c as a vendor configuration (.cf) to merge with their
configuration (Designer: Compare and merge with configuration from file, objects with the mcp1c_ prefix).
The extension objects borrow nothing from the configuration, so they are copied as they are; the script:

- turns the extension root (Configuration.mdo) into a configuration root with compatibility mode 8.3.6;
- replaces calls of platform functions newer than 8.3.6 with the compatibility module
  delivery/src/CommonModules/mcp1c_СовместимостьКлиентСервер (only in code, not in strings and comments);
- adds the files of delivery/src (the overlay) and checks that no forbidden platform API is left.

Usage: python tools/build_delivery.py [--out build/delivery/mcp1c]
Exit code 1 - API newer than 8.3.6 remains in the generated code.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTENSION = ROOT / "exts" / "mcp1c"
OVERLAY = ROOT / "delivery" / "src"
COMPATIBILITY_MODE = "8.3.6"
RUNTIME_VERSION = "8.3.22"
COMPAT = "mcp1c_СовместимостьКлиентСервер"
NAMESPACE = uuid.UUID("6b1d4f0e-3c55-4c1e-9a8e-6d2a0e1c8306")
WORD = r"[\wЁёІіЇїЄєҐґ]"

# Global context functions newer than 8.3.6 -> functions of the compatibility module.
FUNCTIONS = {
    "ПолучитьДвоичныеДанныеИзСтроки": "ДвоичныеДанныеИзСтроки",
    "ПолучитьСтрокуИзДвоичныхДанных": "СтрокаИзДвоичныхДанных",
    "ПолучитьHexСтрокуИзДвоичныхДанных": "HexСтрокаИзДвоичныхДанных",
    "ПолучитьДвоичныеДанныеИзHexСтроки": "ДвоичныеДанныеИзHexСтроки",
    "ПолучитьBase64СтрокуИзДвоичныхДанных": "Base64СтрокаИзДвоичныхДанных",
    "ПолучитьДвоичныеДанныеИзBase64Строки": "ДвоичныеДанныеИзBase64Строки",
    "СоединитьДвоичныеДанные": "ОбъединенныеДвоичныеДанные",
    "КраткоеПредставлениеОшибки": "ПредставлениеОшибкиКратко",
    "ПодробноеПредставлениеОшибки": "ПредставлениеОшибкиПодробно",
}
REWRITES = [
    # Size of a string in UTF-8 without building binary data.
    (re.compile(r"(?<![\w.])ПолучитьДвоичныеДанныеИзСтроки\(\s*([\w.]+)\s*,\s*КодировкаТекста\.UTF8\s*,\s*Ложь\s*\)"
                r"\.Размер\(\)"), COMPAT + r".РазмерUTF8(\1)"),
    (re.compile(r"(?<![\w.])Новый\s+СертификатыУдостоверяющихЦентровОС(\s*\(\s*\))?"),
     COMPAT + ".СертификатыУдостоверяющихЦентровОС()"),
] + [
    (re.compile(r"(?<![\w.])" + old + r"(?=\s*\()"), f"{COMPAT}.{new}") for old, new in FUNCTIONS.items()
]

# Platform API that 8.3.6 does not have (version where it appeared, from the platform syntax help).
FORBIDDEN_CALLS = {name: "8.3.10" for name in FUNCTIONS if not name.endswith("ПредставлениеОшибки")}
FORBIDDEN_CALLS.update({
    "КраткоеПредставлениеОшибки": "8.3.17",
    "ПодробноеПредставлениеОшибки": "8.3.17",
    "ПолучитьБуферДвоичныхДанныхИзДвоичныхДанных": "8.3.10",
    "ПолучитьДвоичныеДанныеИзБуфераДвоичныхДанных": "8.3.10",
    "ПолучитьБуферДвоичныхДанныхИзСтроки": "8.3.10",
    "ПолучитьБуферДвоичныхДанныхИзHexСтроки": "8.3.10",
    "ПолучитьБуферДвоичныхДанныхИзBase64Строки": "8.3.10",
    "СтрНайтиПоРегулярномуВыражению": "8.3.23",
    "СтрСоответствуетШаблону": "8.3.23",
    "СтрРазделитьПоРегулярномуВыражению": "8.3.23",
    "СтрЗаменитьПоРегулярномуВыражению": "8.3.23",
    "ОжидатьЗавершенияВыполнения": "8.3.13",
})
FORBIDDEN_TYPES = {
    "БуферДвоичныхДанных": "8.3.9",
    "ПотокВПамяти": "8.3.9",
    "ФайловыйПоток": "8.3.9",
    "ЧтениеДанных": "8.3.9",
    "ЗаписьДанных": "8.3.9",
    "СертификатыУдостоверяющихЦентровОС": "8.3.8",
    "СертификатыУдостоверяющихЦентровФайл": "8.3.8",
    "СертификатыУдостоверяющихЦентровWindows": "8.3.8",
}
FORBIDDEN_TYPES["ТокенДоступа"] = "8.3.21"
FORBIDDEN_WORDS = {"Асинх": "8.3.18", "Ждать": "8.3.18"}


def segments(text: str):
    """Splits a BSL module into (kind, text) parts: code, string (with multi-line | parts), comment."""
    result = []
    i, n, start, kind = 0, len(text), 0, "code"
    while i < n:
        c = text[i]
        if kind == "code":
            if c == '"' or c == "'":
                result.append(("code", text[start:i]))
                start, kind, quote = i, "string", c
            elif text.startswith("//", i):
                result.append(("code", text[start:i]))
                start, kind = i, "comment"
            i += 1
        elif kind == "string":
            if c == quote:
                if quote == '"' and text.startswith('""', i):
                    i += 2
                    continue
                i += 1
                result.append(("string", text[start:i]))
                start, kind = i, "code"
            else:
                i += 1
        else:  # comment till the end of the line
            if c == "\n":
                result.append(("comment", text[start:i]))
                start, kind = i, "code"
            i += 1
    result.append((kind if kind != "string" else "string", text[start:]))
    return result


def rewrite_module(text: str) -> tuple[str, int]:
    parts, count = [], 0
    for kind, part in segments(text):
        if kind == "code":
            for pattern, replacement in REWRITES:
                part, k = pattern.subn(replacement, part)
                count += k
        parts.append(part)
    return "".join(parts), count


def forbidden_in(text: str) -> list[str]:
    found = []
    code = "".join(part if kind == "code" else " " * len(part) for kind, part in segments(text))
    code = re.sub(r"(?<![\w.])(Функция|Процедура)\s+" + WORD + "+", " ", code)  # own method names
    for name, version in FORBIDDEN_CALLS.items():
        if re.search(r"(?<![\w.])" + name + r"\s*\(", code):
            found.append(f"{name}() ({version})")
    for name, version in FORBIDDEN_TYPES.items():
        # Новый("Тип") компилируется на любой версии: такой код сам проверяет версию платформы.
        if re.search(r"(?<![\w.])Новый\s+" + name + r"\b", code):
            found.append(f"Новый {name} ({version})")
    for name, version in FORBIDDEN_WORDS.items():
        if re.search(r"(?<![\w.])" + name + r"(?!" + WORD + ")", code):
            found.append(f"{name} ({version})")
    return found


def new_uuid(name: str) -> str:
    return str(uuid.uuid5(NAMESPACE, name))


def configuration_root(text: str) -> str:
    """Extension root -> configuration root with compatibility mode 8.3.6 and the compatibility module."""
    text = text.replace(' xmlns:mdclassExtension="http://g5.1c.ru/v8/dt/metadata/mdclass/extension"', "")
    text = re.sub(r'(<mdclass:Configuration [^>]*uuid=")[^"]+', lambda m: m.group(1) + new_uuid("root"), text, count=1)
    text = re.sub(r"\n\s*<objectBelonging>Adopted</objectBelonging>", "", text)
    text = re.sub(r'\n\s*<extension xsi:type="mdclassExtension:ConfigurationExtension"/>', "", text)
    text = re.sub(r'\n\s*<extension xsi:type="mdclassExtension:LanguageExtension">.*?</extension>', "", text, flags=re.S)
    text = re.sub(r"\n\s*<namePrefix>[^<]*</namePrefix>", "", text)
    text = re.sub(r"\n\s*<configurationExtensionPurpose>[^<]*</configurationExtensionPurpose>", "", text)
    text = re.sub(r'(<containedObjects classId="([^"]+)" objectId=")[^"]+',
                  lambda m: m.group(1) + new_uuid("contained:" + m.group(2)), text)
    text = re.sub(r"<configurationExtensionCompatibilityMode>[^<]*</configurationExtensionCompatibilityMode>",
                  f"<configurationExtensionCompatibilityMode>{COMPATIBILITY_MODE}</configurationExtensionCompatibilityMode>\n"
                  "  <defaultRunMode>ManagedApplication</defaultRunMode>\n"
                  "  <usePurposes>PersonalComputer</usePurposes>", text)
    text = re.sub(r"(<version>[^<]*</version>)", r"<vendor>mcp1c (github.com/andreyemets-lab/mcp1c)</vendor>\n  \1\n"
                  "  <useManagedFormInOrdinaryApplication>true</useManagedFormInOrdinaryApplication>\n"
                  "  <defaultLanguage>Language.Русский</defaultLanguage>\n"
                  "  <dataLockControlMode>Managed</dataLockControlMode>\n"
                  "  <objectAutonumerationMode>NotAutoFree</objectAutonumerationMode>\n"
                  "  <modalityUseMode>UseWithWarnings</modalityUseMode>\n"
                  f"  <compatibilityMode>{COMPATIBILITY_MODE}</compatibilityMode>", text, count=1)
    language = re.search(r'\n  <languages uuid="[^"]+">.*?</languages>', text, re.S)
    text = text.replace(language.group(0), f"""
  <languages uuid="{new_uuid('language:ru')}">
    <name>Русский</name>
    <synonym>
      <key>ru</key>
      <value>Русский</value>
    </synonym>
    <synonym>
      <key>uk</key>
      <value>Російська</value>
    </synonym>
    <languageCode>ru</languageCode>
  </languages>
  <languages uuid="{new_uuid('language:uk')}">
    <name>Украинский</name>
    <synonym>
      <key>ru</key>
      <value>Украинский</value>
    </synonym>
    <synonym>
      <key>uk</key>
      <value>Українська</value>
    </synonym>
    <languageCode>uk</languageCode>
  </languages>""")
    modules = re.findall(r"<commonModules>CommonModule\.([^<]+)</commonModules>", text)
    for name in sorted(p.name for p in (OVERLAY / "CommonModules").iterdir() if p.is_dir()):
        if name not in modules:
            anchor = next((m for m in sorted(modules) if m > name), None)
            line = f"<commonModules>CommonModule.{name}</commonModules>"
            if anchor:
                text = text.replace(f"<commonModules>CommonModule.{anchor}</commonModules>", f"{line}\n  "
                                    f"<commonModules>CommonModule.{anchor}</commonModules>", 1)
            else:
                last = f"<commonModules>CommonModule.{sorted(modules)[-1]}</commonModules>"
                text = text.replace(last, f"{last}\n  {line}", 1)
    if "mdclassExtension" in text or "Adopted" in text:
        raise SystemExit("Configuration.mdo: extension properties remain")
    return text


def build(out: Path) -> int:
    if out.exists():
        shutil.rmtree(out)
    src = out / "src"
    shutil.copytree(EXTENSION / "src", src, ignore=shutil.ignore_patterns("ConfigDumpInfo.xml"))
    root = src / "Configuration" / "Configuration.mdo"
    root.write_text(configuration_root(root.read_text(encoding="utf-8")), encoding="utf-8")

    replaced = 0
    for module in sorted(src.rglob("*.bsl")):
        text = module.read_text(encoding="utf-8-sig")
        new, count = rewrite_module(text)
        if count:
            module.write_text(new, encoding="utf-8")
            replaced += count
    shutil.copytree(OVERLAY, src, dirs_exist_ok=True)

    (out / "DT-INF").mkdir()
    (out / "DT-INF" / "PROJECT.PMF").write_text(f"Manifest-Version: 1.0\nRuntime-Version: {RUNTIME_VERSION}\n",
                                                encoding="utf-8")
    project = (EXTENSION / ".project").read_text(encoding="utf-8")
    project = project.replace("<name>mcp1c</name>", "<name>mcp1c-delivery</name>")
    project = project.replace("V8ExtensionNature", "V8ConfigurationNature")
    (out / ".project").write_text(project, encoding="utf-8")

    problems = []
    for module in sorted(src.rglob("*.bsl")):
        for item in forbidden_in(module.read_text(encoding="utf-8-sig")):
            problems.append(f"{module.relative_to(src)}: {item}")
    version = re.search(r"<version>([^<]+)</version>", root.read_text(encoding="utf-8")).group(1)
    print(f"{out}: mcp1c {version}, compatibility mode {COMPATIBILITY_MODE}, {replaced} call(s) replaced")
    for problem in problems:
        print(f"  newer than {COMPATIBILITY_MODE}: {problem}")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "delivery" / "mcp1c")
    args = parser.parse_args()
    return build(args.out.resolve())


if __name__ == "__main__":
    sys.exit(main())
