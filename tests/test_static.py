# SPDX-License-Identifier: GPL-3.0-or-later
"""Static checks over the tree, after the generic part of Rustrx's
tests/test_static.py: the Qt 5.6 traps the host's qmllint lets through,
licence headers, the reviewer's map, the version on screen against the
spec, and the desktop file's sandbox section. Nothing is built.

Each test names the bug it exists to catch ("Planted-bug:"); each was
seen failing against that bug planted on purpose.

Run: python3 -m pytest -q tests/"""

import configparser
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def files(*globs):
    out = []
    for g in globs:
        out += sorted(ROOT.glob(g))
    return out


QML = files("qml/**/*.qml")
QML_JS = QML + files("qml/**/*.js")
SPEC = files("rpm/*.spec")[0]


def spec_field(name):
    return re.search(r"^%s:\s*(\S.*?)\s*$" % name, SPEC.read_text(encoding="utf-8"), re.M).group(1)


APP = spec_field("Name")


def code(path):
    """A file's text without its // comments (a :// in a URL is kept)."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cut = re.search(r"(?<!:)//", line)
        out.append(line[:cut.start()] if cut else line)
    return "\n".join(out)


# --- Qt 5.6 (Sailfish OS) traps ---

ES5_TRAPS = [
    (r"=>", "arrow function"),
    (r"\?\.", "optional chaining"),
    (r"\?\?", "nullish coalescing"),
    (r"`", "template literal"),
    (r"\blet\s", "let"),
]


@pytest.mark.parametrize("pattern,what", ES5_TRAPS)
def test_qml_javascript_is_es5(pattern, what):
    """Qt 5.6's V4 engine is ES5: newer syntax is a parse error on the phone
    that the host's qmllint accepts. Planted-bug: one arrow function."""
    hits = []
    for p in QML_JS:
        for i, line in enumerate(code(p).splitlines(), 1):
            if re.search(pattern, line):
                hits.append(f"{p.name}:{i}")
    assert not hits, what


def test_no_default_property_list():
    """Qt 5.6 cannot parse `default property list<T>`. Planted-bug: one."""
    hits = [p.name for p in QML if re.search(r"default\s+property\s+list<", code(p))]
    assert not hits


QT56_MISSING = [
    (r"\bRegularExpressionValidator\b", "RegularExpressionValidator (Qt 5.14): RegExpValidator"),
    (r"\bQt\.labs\.", "Qt.labs modules the phone may not have"),
    (r"\bQt\.callLater\b", "Qt.callLater (Qt 5.8)"),
    (r"\bQtQuick\.Shapes\b", "QtQuick.Shapes (Qt 5.10)"),
    (r"import\s+QtQuick\s+2\.([7-9]|1\d)\b", "QtQuick above 2.6 (Qt 5.6)"),
]


@pytest.mark.parametrize("pattern,what", QT56_MISSING)
def test_qml_types_the_phone_has(pattern, what):
    """The phone's Qt is 5.6; the host's qmllint knows newer types.
    Planted-bug: import QtQuick 2.15 in one file."""
    hits = [p.name for p in QML if re.search(pattern, code(p))]
    assert not hits, what


def test_qmllint():
    """qmllint parses every QML file (with a newer Qt than the phone's; the
    ES5 and list<T> tests above cover what it lets through). Planted-bug:
    an unbalanced brace in one file."""
    import shutil
    import subprocess
    lint = shutil.which("qmllint-qt5") or shutil.which("qmllint")
    if not lint:
        pytest.skip("no qmllint")
    r = subprocess.run([lint] + [str(p) for p in QML], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# --- licence ---

# Files whose header does not match the spec's licence, with the reason they
# are left as they are.
LICENCE_OPEN = {}


def head(p):
    return " ".join(p.read_text(encoding="utf-8").splitlines()[:20])


def test_every_source_file_has_a_licence_header():
    """The GPL header block (or an SPDX line) in the first lines.
    Planted-bug: a new file without one."""
    missing = []
    for p in QML_JS + files("tests/*.py"):
        if "General Public License" not in head(p) and "SPDX-License-Identifier" not in head(p):
            missing.append(p.relative_to(ROOT).as_posix())
    assert not missing


def test_headers_agree_with_the_spec_licence():
    """The spec says GPLv3+, so every header must be the GPL, version 3 or
    any later version. Planted-bug: drop that clause from one header."""
    assert spec_field("License") == "GPLv3+"
    other = []
    for p in QML_JS:
        rel = p.relative_to(ROOT).as_posix()
        h = re.sub(r"[\s*]+", " ", head(p))
        gpl3 = "GNU General Public License as published by the Free Software Foundation, " \
               "either version 3 of the License, or (at your option) any later version" in h
        if not gpl3 and rel not in LICENCE_OPEN:
            other.append(rel)
    assert not other


def test_licence_file_is_the_full_text():
    """GPL section 4 asks for a copy of the licence with the program.
    Planted-bug: a short notice in LICENSE."""
    text = read("LICENSE")
    assert "GNU GENERAL PUBLIC LICENSE" in text and "TERMS AND CONDITIONS" in text
    assert "END OF TERMS AND CONDITIONS" in text


# --- the reviewer's map ---

def test_every_source_file_is_in_the_review_hints():
    """review-and-architecture-hints.md is the map a reviewer reads first.
    Planted-bug: add a QML file without naming it there."""
    hints = read("review-and-architecture-hints.md")
    missing = [p.relative_to(ROOT).as_posix() for p in QML_JS if p.stem not in hints]
    assert not missing


# --- packaging ---

def test_shown_version_agrees_with_the_spec():
    """The screen shows "vMAJOR.MINOR"; it must match the spec's Version.
    Planted-bug: bump the spec to the next minor without the screen."""
    shown = set()
    for p in QML:
        shown |= set(re.findall(r'"v(\d+\.\d+)"', code(p)))
    if not shown:
        pytest.skip("the app shows no version")
    major_minor = ".".join(spec_field("Version").split(".")[:2])
    assert shown == {major_minor}, (shown, major_minor)


def desktop():
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    cp.read_string(read(APP + ".desktop"))
    return cp


def test_desktop_file_names_the_package():
    """sailfish-qml runs qml/<name>.qml, and the icon and the sandbox go by
    the same name. Planted-bug: rename the package in the spec only."""
    entry = desktop()["Desktop Entry"]
    assert entry["Exec"] == "sailfish-qml " + APP
    assert entry["Icon"] == APP
    assert (ROOT / "qml" / (APP + ".qml")).is_file()
    for size in ("86x86", "108x108", "128x128", "172x172"):
        assert (ROOT / "icons" / size / (APP + ".png")).is_file(), size


def test_sandbox_section_is_store_shaped():
    """The Jolla Store wants a sailjail section naming the app, and refuses
    the Sensors permission (Camera covers the accelerometer). Planted-bug:
    Permissions=Sensors."""
    jail = desktop()["X-Sailjail"]
    assert jail["OrganizationName"] == "net.mowerk"
    assert jail["ApplicationName"] == APP
    perms = {p.strip() for p in jail.get("Permissions", "").split(";") if p.strip()}
    assert "Sensors" not in perms
    assert perms <= {"Camera", "Audio"}, perms
