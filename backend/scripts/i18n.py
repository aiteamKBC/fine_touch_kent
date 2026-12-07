"""
Project translations without GNU gettext (not installed on Windows dev machines or in the image).

    python scripts/i18n.py extract   # collect msgids from apps/, config/, templates/ into the .po
    python scripts/i18n.py compile   # write the .mo next to it (commit both)
    python scripts/i18n.py check     # exit 1 if a msgid has no Arabic translation

`extract` keeps existing translations, adds new msgids empty and marks ones no longer used as
obsolete. Arabic plural forms follow Django's own catalog (6 forms).

django-unfold ships no translations, so the strings of the Unfold parts this project uses are
collected too, minus those Django's own Arabic catalogs already translate.
"""

import ast
import re
import sys
from pathlib import Path

import django
import polib
import unfold

ROOT = Path(__file__).resolve().parent.parent
PO_PATH = ROOT / "locale" / "ar" / "LC_MESSAGES" / "django.po"
SOURCES = ("apps", "config", "templates")
UNFOLD = Path(unfold.__file__).resolve().parent
UNFOLD_CONTRIB_USED = {"filters", "forms"}
PLURAL_FORMS = (
    "nplurals=6; plural=n==0 ? 0 : n==1 ? 1 : n==2 ? 2 : "
    "n%100>=3 && n%100<=10 ? 3 : n%100>=11 && n%100<=99 ? 4 : 5;"
)

SINGULAR_FUNCS = {"_", "gettext", "gettext_lazy", "gettext_noop"}
PLURAL_FUNCS = {"ngettext", "ngettext_lazy"}
CONTEXT_FUNCS = {"pgettext", "pgettext_lazy"}

TRANSLATE_TAG = re.compile(
    r"""{%\s*(?:translate|trans)\s+(?P<q>["'])(?P<text>.*?)(?P=q)(?:\s+context\s+(?P<cq>["'])(?P<ctx>.*?)(?P=cq))?[^%]*%}"""
)
BLOCK_TAG = re.compile(
    r"{%\s*blocktrans(?:late)?(?P<args>[^%]*)%}(?P<body>.*?){%\s*endblocktrans(?:late)?\s*%}",
    re.S,
)
TEMPLATE_VAR = re.compile(r"{{\s*(\w+)\s*}}")


def _const(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _func_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def from_python(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _func_name(node.func)
        args = node.args
        if name in SINGULAR_FUNCS and args and _const(args[0]):
            yield None, _const(args[0]), None, node.lineno
        elif name in PLURAL_FUNCS and len(args) >= 2 and _const(args[0]) and _const(args[1]):
            yield None, _const(args[0]), _const(args[1]), node.lineno
        elif name in CONTEXT_FUNCS and len(args) >= 2 and _const(args[0]) and _const(args[1]):
            yield _const(args[0]), _const(args[1]), None, node.lineno


def _block_text(text):
    return TEMPLATE_VAR.sub(lambda m: f"%({m.group(1)})s", text.replace("%", "%%"))


def from_template(path):
    source = path.read_text(encoding="utf-8")

    def line(pos):
        return source.count("\n", 0, pos) + 1

    for m in TRANSLATE_TAG.finditer(source):
        yield m.group("ctx"), m.group("text"), None, line(m.start())
    for m in BLOCK_TAG.finditer(source):
        args, body = m.group("args"), m.group("body")
        if "trimmed" in args.split():
            body = " ".join(part.strip() for part in body.splitlines() if part.strip())
        context = re.search(r"""context\s+(["'])(.*?)\1""", args)
        singular, _sep, plural = body.partition("{% plural %}")
        yield (
            context.group(2) if context else None,
            _block_text(singular),
            _block_text(plural) if _sep else None,
            line(m.start()),
        )


def _messages(base, folder, skip=lambda path: False):
    for path in sorted((base / folder).rglob("*")):
        if "migrations" in path.parts or "__pycache__" in path.parts or skip(path):
            continue
        if path.suffix == ".py":
            items = from_python(path)
        elif path.suffix in {".html", ".txt"}:
            items = from_template(path)
        else:
            continue
        rel = path.relative_to(base.parent if base == UNFOLD else base).as_posix()
        for ctx, msgid, plural, lineno in items:
            yield (ctx, msgid), plural, (rel, str(lineno))


def _django_translated():
    keys = set()
    for mo in Path(django.__file__).resolve().parent.glob("**/locale/ar/LC_MESSAGES/*.mo"):
        keys.update(
            (e.msgctxt, e.msgid)
            for e in polib.mofile(str(mo))
            if e.msgstr or any(e.msgstr_plural.values())
        )
    return keys


def _unfold_skip(path):
    parts = path.relative_to(UNFOLD).parts
    return parts[0] == "contrib" and len(parts) > 1 and parts[1] not in UNFOLD_CONTRIB_USED


def collect():
    found = {}

    def add(key, plural, ref):
        entry = found.setdefault(key, {"plural": plural, "refs": []})
        entry["plural"] = entry["plural"] or plural
        entry["refs"].append(ref)

    for folder in SOURCES:
        for key, plural, ref in _messages(ROOT, folder):
            add(key, plural, ref)
    covered = _django_translated()
    for key, plural, ref in _messages(UNFOLD, ".", _unfold_skip):
        if key not in covered or key in found:
            add(key, plural, ref)
    return found


def load():
    if PO_PATH.exists():
        return polib.pofile(str(PO_PATH), wrapwidth=0)
    po = polib.POFile(wrapwidth=0)
    po.metadata = {
        "Project-Id-Version": "kent-fine-touch",
        "Language": "ar",
        "MIME-Version": "1.0",
        "Content-Type": "text/plain; charset=UTF-8",
        "Content-Transfer-Encoding": "8bit",
        "Plural-Forms": PLURAL_FORMS,
    }
    return po


def extract():
    po = load()
    found = collect()
    existing = {(e.msgctxt, e.msgid): e for e in po}
    for key, data in found.items():
        entry = existing.get(key)
        if entry is None:
            entry = polib.POEntry(msgctxt=key[0], msgid=key[1])
            if data["plural"]:
                entry.msgid_plural = data["plural"]
                entry.msgstr_plural = dict.fromkeys(range(6), "")
            po.append(entry)
        entry.obsolete = False
        entry.occurrences = data["refs"][:3]
    for key, entry in existing.items():
        if key not in found:
            entry.obsolete = True
    po.sort(key=lambda e: (e.obsolete, e.occurrences[0] if e.occurrences else ("", "")))
    PO_PATH.parent.mkdir(parents=True, exist_ok=True)
    po.save(str(PO_PATH))
    missing = [e for e in po if not e.obsolete and not e.translated()]
    print(
        f"{len(found)} messages, {len(missing)} without a translation -> {PO_PATH.relative_to(ROOT)}"
    )


def compile_mo():
    po = polib.pofile(str(PO_PATH))
    po.save_as_mofile(str(PO_PATH.with_suffix(".mo")))
    print(f"compiled {len(po.translated_entries())} translations")


def check():
    po = polib.pofile(str(PO_PATH))
    missing = [e.msgid for e in po if not e.obsolete and not e.translated()]
    for msgid in missing:
        print("missing:", msgid)
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    {"extract": extract, "compile": compile_mo, "check": check}.get(
        command, lambda: sys.exit(__doc__)
    )()
