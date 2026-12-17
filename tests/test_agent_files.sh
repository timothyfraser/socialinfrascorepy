#!/usr/bin/env bash
# Check the agent files: CLAUDE.md, AGENTS.md and .claude/skills/*/SKILL.md.
# Run from anywhere: bash tests/test_agent_files.sh   (exit 0 = all checks pass)
#
# Checks:
#  1  exports are read from __all__ in src/socialinfrascorepy/__init__.py with ast (no import, no install)
#  2  every cited function exists: backticked calls, and calls in python code blocks that look like ours
#  3  every export appears in at least one task SKILL.md
#  4  every route named in si-rest-api/SKILL.md is one of the 28 public routes (--online checks openapi.json)
#  5  every relative Markdown link resolves; every http(s) address is a url in .claude/links.csv
#  6  skill front matter has name and description; name equals the folder name
#  7  sizes: SKILL.md under 150 lines, CLAUDE.md under 200, no paragraph over 400 characters, 7 skill folders
#  8  no secrets or private paths, no email other than you@example.com
#  9  AGENTS.md mentions CLAUDE.md
# 10  --transcript FILE: run checks 2 and 4 on a saved agent answer and list every unknown function or route
# 11  no private-monorepo install line in README.md, docs/*.qmd or pyproject.toml
set -u
cd "$(dirname "$0")/.."

PY=""
for c in "${PYTHON:-}" python3 python; do
  [ -n "$c" ] || continue
  if "$c" -c "import sys" >/dev/null 2>&1; then PY="$c"; break; fi
done
[ -n "$PY" ] || { echo "FAIL: no working python found (set PYTHON)"; exit 1; }

"$PY" -I - "$@" <<'PY'
import ast, csv, glob, json, os, re, sys

EXPORTS_FROM = "src/socialinfrascorepy/__init__.py"
ALLOW = set("print len os.environ.get time.sleep help".split())
PREFIXES = ("get_", "search_", "submit_", "sign_", "send_", "delete_", "client")
ROUTES = [
    "/", "/health", "/meta",
    "/sites/stats", "/cities", "/cities/{id_or_name}", "/cities/{id_or_name}/meta",
    "/cities/{id_or_name}/sites", "/cities/{id_or_name}/sites/geojson",
    "/cities/{id_or_name}/grid/geojson", "/cities/{id_or_name}/grid/infra/geojson",
    "/cities/{id_or_name}/summary", "/locations", "/locations/suggest", "/locations/ranks",
    "/locations/resolve/{id_or_name}", "/locations/{location_id}/sites/geojson",
    "/scorecard", "/scorecard/cities", "/scorecard/rankings", "/scorecard/compare",
    "/scorecard/random", "/scorecard/{id_or_name}", "/scorecard/{id_or_name}/breakdown", "/benchmarks",
    "/access/summary", "/access/{location_id}", "/access/{location_id}/surface",
]
assert len(ROUTES) == 28

args = sys.argv[1:]
online = "--online" in args
transcript = args[args.index("--transcript") + 1] if "--transcript" in args else None
fail = 0


def bad(msg):
    global fail
    print("FAIL: " + msg)
    fail = 1


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def exports():
    tree = ast.parse(read(EXPORTS_FROM))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets
        ):
            return list(ast.literal_eval(node.value))
    bad(EXPORTS_FROM + ": no __all__ list")
    return []


EXPORT_LIST = exports()
EXPORT_SET = set(EXPORT_LIST)

CALL = re.compile(r"(?<![\w.])((?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*)\(")
FENCE = re.compile(r"^```(\w*)\s*$")


def split_fences(text):
    """Return (prose_text, [(lang, code), ...])."""
    prose, blocks, cur, lang = [], [], None, ""
    for line in text.splitlines():
        m = FENCE.match(line)
        if m and cur is None:
            cur, lang = [], m.group(1).lower()
        elif line.startswith("```") and cur is not None:
            blocks.append((lang, "\n".join(cur)))
            cur = None
        elif cur is not None:
            cur.append(line)
        else:
            prose.append(line)
    return "\n".join(prose), blocks


def norm(name):
    return name[3:] if name.startswith("si.") else name


def unknown_calls(text, whole_text=False):
    """Names of cited functions that are not exports. Inline backticks always; code blocks by prefix rule."""
    prose, blocks = split_fences(text)
    bad_names = []
    for span in re.findall(r"`([^`\n]+)`", prose):
        for m in CALL.finditer(span):
            raw = m.group(1)
            n = norm(raw)
            if n in EXPORT_SET or raw in ALLOW or n in ALLOW:
                continue
            bad_names.append(raw)
    code = [c for lang, c in blocks if lang in ("python", "py", "")] if not whole_text else [c for _, c in blocks]
    for c in code:
        for m in CALL.finditer(c):
            raw = m.group(1)
            n = norm(raw)
            if "." in n:
                continue
            if (raw.startswith("si.") or n.startswith(PREFIXES)) and n not in EXPORT_SET:
                bad_names.append(raw)
    return bad_names


ROUTE_RES = [re.compile("^" + re.sub(r"\\\{[^}]+\\\}", "[^/]+", re.escape(r)) + "$") for r in ROUTES]


def live_routes():
    import urllib.request
    base = None
    for row in csv.DictReader(open(".claude/links.csv", encoding="utf-8")):
        if "/content/" in row["url"]:
            base = row["url"].rstrip("/")
    with urllib.request.urlopen(base + "/openapi.json", timeout=30) as resp:
        paths = json.load(resp)["paths"]
    return [re.compile("^" + re.sub(r"\\\{[^}]+\\\}", "[^/]+", re.escape(p)) + "$") for p in paths]


def route_tokens(text, backticked_only=False):
    toks = [m for m in re.findall(r"`(/[^`\s]*)`", text)]
    if not backticked_only:
        toks += re.findall(r"(?:\$\{?API\}?|\{API\})(/[A-Za-z0-9_{}./%-]*)", text)
        toks += re.findall(r"content/[0-9a-f-]{36}(/[A-Za-z0-9_{}./%-]*)", text)
    out = []
    for t in toks:
        t = t.split("?")[0].rstrip(".,;:")
        if len(t) > 1:
            t = t.rstrip("/")
        out.append(t or "/")
    return out


def unknown_routes(text, backticked_only=False, res=None):
    res = res or ROUTE_RES
    return [t for t in route_tokens(text, backticked_only) if not any(r.match(t) for r in res)]


# ---- transcript mode (check 10) ------------------------------------------------------------------
if transcript:
    text = read(transcript)
    res = live_routes() if online else None
    uf = sorted(set(unknown_calls(text, whole_text=True)))
    ur = sorted(set(unknown_routes(text, res=res)))
    for n in uf:
        print("UNKNOWN function: " + n)
    for r in ur:
        print("UNKNOWN route: " + r)
    if uf or ur:
        print("test_agent_files: FAILED (transcript)")
        sys.exit(1)
    print("test_agent_files: transcript has no unknown functions or routes")
    sys.exit(0)

# ---- repository checks ---------------------------------------------------------------------------
skills = sorted(glob.glob(".claude/skills/*/SKILL.md"))
task_skills = [s for s in skills if os.path.basename(os.path.dirname(s)) != "socialinfrascorepy"]
files = ["CLAUDE.md", "AGENTS.md"] + skills
for f in files:
    if not os.path.exists(f):
        bad(f + ": missing")
files = [f for f in files if os.path.exists(f)]

links = set()
if os.path.exists(".claude/links.csv"):
    links = {r["url"] for r in csv.DictReader(open(".claude/links.csv", encoding="utf-8"))}
else:
    bad(".claude/links.csv: missing")

MD = re.compile(r"\]\(<?([^)\s>]+)>?\)")
URL = re.compile(r"https?://[^\s)<>`\"']+")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
SECRETS = ["sk_live_", "eyJ", "SUPABASE_SERVICE", "C:\\Users", "/Users/", "github.com/timothyfraser/scorecard"]

for f in files:
    text = read(f)
    lines = text.splitlines()
    base = os.path.dirname(f)

    # 6 front matter
    if f.endswith("SKILL.md"):
        if not text.startswith("---"):
            bad(f + ": no front matter")
        else:
            fm = text.split("---", 2)[1]
            for key in ("name", "description"):
                if not re.search(r"^" + key + r":\s*\S", fm, re.M):
                    bad(f + ": front matter has no " + key)
            m = re.search(r"^name:\s*(\S+)", fm, re.M)
            if m and m.group(1) != os.path.basename(base):
                bad(f + ": name " + m.group(1) + " is not the folder name")
            d = re.search(r"^description:\s*(.+)$", fm, re.M)
            if d and not d.group(1).startswith("Use"):
                bad(f + ": description does not start with 'Use'")
        # 7 sizes
        if len(lines) >= 150:
            bad(f + ": %d lines (limit 149)" % len(lines))
    if f == "CLAUDE.md" and len(lines) >= 200:
        bad(f + ": %d lines (limit 199)" % len(lines))

    # 7 paragraphs: blank-line separated, each list item its own paragraph; skip code fences, tables, front matter
    prose, _ = split_fences(text)
    if f.endswith("SKILL.md") and prose.startswith("---"):
        prose = prose.split("---", 2)[2]
    para = []
    chunks = []
    for line in prose.splitlines() + [""]:
        if not line.strip() or line.lstrip().startswith("|"):
            chunks.append(" ".join(para)); para = []
        elif re.match(r"^\s*([-*]|\d+\.)\s", line):
            chunks.append(" ".join(para)); para = [line.strip()]
        else:
            para.append(line.strip())
    for c in chunks:
        if len(c) > 400:
            bad(f + ": paragraph over 400 characters: " + c[:50] + "...")

    # 5 links
    for t in MD.findall(text):
        if re.match(r"^(https?:|mailto:)", t) or t.startswith("#"):
            continue
        target = os.path.normpath(os.path.join(base, t.split("#")[0])).replace(os.sep, "/")
        if not os.path.exists(target):
            bad(f + ": broken link " + t)
    for u in URL.findall(text):
        u = u.rstrip(".,;:")
        if u not in links:
            bad(f + ": address not in .claude/links.csv: " + u)

    # 8 secrets, private paths, emails
    for s in SECRETS:
        if s in text:
            bad(f + ": contains " + s)
    for e in EMAIL.findall(text):
        if e != "you@example.com":
            bad(f + ": email address " + e)

    # 2 cited functions
    for n in sorted(set(unknown_calls(text))):
        bad(f + ": function not in __all__: " + n)

# 3 every export is covered by a task skill
joined = "\n".join(read(s) for s in task_skills)
for name in EXPORT_LIST:
    if not re.search(r"(?<![\w])" + re.escape(name) + r"(?![\w])", joined):
        bad("exports: " + name + " is not named in any task SKILL.md")

# 4 routes in si-rest-api
rest = ".claude/skills/si-rest-api/SKILL.md"
if os.path.exists(rest):
    res = live_routes() if online else None
    for r in sorted(set(unknown_routes(read(rest), res=res))):
        bad(rest + ": route is not a public route: " + r)

# 7 exactly 7 skill folders
n = len(skills)
if n != 7:
    bad("expected 7 skills, found %d" % n)

# 9 AGENTS.md
if os.path.exists("AGENTS.md") and "CLAUDE.md" not in read("AGENTS.md"):
    bad("AGENTS.md does not mention CLAUDE.md")

# 11 no private-monorepo install line
for f in ["README.md", "pyproject.toml"] + sorted(glob.glob("docs/*.qmd")):
    if os.path.exists(f):
        t = read(f)
        if "timothyfraser/scorecard.git" in t or "subdirectory=" in t:
            bad(f + ": private monorepo install line")

if fail:
    print("test_agent_files: FAILED")
    sys.exit(1)
print("test_agent_files: all checks pass")
PY
exit $?
