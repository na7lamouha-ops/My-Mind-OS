"""The criteria tree — «تربح ولا تخسر؟» at the root, every other criterion derived backward from it.

  python3 .claude/criteria/criteria.py check   # one root, parents exist, no cycles, owners exist, thresholds ordered, ⚠️ listed
  python3 .claude/criteria/criteria.py tree    # print the tree
  python3 .claude/criteria/criteria.py table   # check, then rewrite .claude/criteria/CRITERIA.md (mermaid + one table per level)
"""
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(HERE, "criteria.yaml")
OUT = os.path.join(HERE, "CRITERIA.md")
TEAM_REG = os.path.join(ROOT, ".claude", "team", "registry.yaml")

KEY = re.compile(r"^[a-z]+\.[a-z0-9-]+$")
LEVELS = ["root", "period", "stage", "task"]                 # higher level = smaller index = wins on conflict
HUMANS = {"merchant", "confirmer", "delivery-follower"}
SOURCES = {"tassyir", "meta", "boussala", "manual"}
STATUSES = {"real", "example⚠️"}
REQUIRED = ["name", "level", "formula", "when", "thresholds", "source", "owner", "action_red", "derived_from", "status", "src"]
LEVEL_AR = {"root": "الجذر", "period": "الفترات", "stage": "المراحل", "task": "المهام"}


def load():
    data = yaml.safe_load(open(SRC, encoding="utf-8")) or {}
    crit = data.get("criteria") or {}
    agents = set((yaml.safe_load(open(TEAM_REG, encoding="utf-8")) or {}).get("agents", {}))
    return crit, agents


def as_list(v):
    return v if isinstance(v, list) else [v]


def is_todo(s):
    return "TODO" in str(s)


# ------------------------------------------------------------------ check
def check(crit, agents):
    errs = []
    roots = [k for k, c in crit.items() if c.get("level") == "root"]
    if len(roots) != 1:
        errs.append(f"need exactly one root, found {len(roots)}: {roots}")
    for k, c in crit.items():
        if not KEY.match(k):
            errs.append(f"{k}: bad id (use area.name)")
        for f in REQUIRED:
            if c.get(f) in (None, "", [], {}):
                errs.append(f"{k}: missing {f}")
        lvl = c.get("level")
        if lvl not in LEVELS:
            errs.append(f"{k}: bad level {lvl!r}")
            continue
        p = c.get("parent")
        if lvl == "root":
            if p:
                errs.append(f"{k}: the root has no parent")
        else:
            if not p:
                errs.append(f"{k}: no parent")
            elif p not in crit:
                errs.append(f"{k}: parent {p!r} does not exist")
            elif crit[p].get("level") in LEVELS and LEVELS.index(crit[p]["level"]) >= LEVELS.index(lvl):
                errs.append(f"{k}: parent {p} ({crit[p]['level']}) is not a higher level than {lvl}")
        if lvl == "stage" and not c.get("stage"):
            errs.append(f"{k}: stage criterion without `stage`")
        if lvl == "period" and not c.get("period"):
            errs.append(f"{k}: period criterion without `period`")
        # owner
        o = c.get("owner")
        if o and o not in agents and o not in HUMANS:
            errs.append(f"{k}: owner {o!r} is not in .claude/team/registry.yaml nor a human role {sorted(HUMANS)}")
        # source
        for s in as_list(c.get("source") or []):
            if s not in SOURCES:
                errs.append(f"{k}: bad source {s!r}")
        # status
        st = c.get("status")
        if st not in STATUSES:
            errs.append(f"{k}: bad status {st!r} (real | example⚠️)")
        # thresholds: all three, and a TODO forces example⚠️
        th = c.get("thresholds") or {}
        if list(th) != ["green", "orange", "red"]:
            errs.append(f"{k}: thresholds must be exactly green, orange, red in that order (got {list(th)})")
        todo = any(is_todo(v) for v in th.values()) or any(is_todo(c.get(f)) for f in ("formula", "when"))
        if todo and st != "example⚠️":
            errs.append(f"{k}: has TODO but status is {st!r} — must be example⚠️")
        for col, v in th.items():
            if v in (None, ""):
                errs.append(f"{k}: threshold {col} empty (write TODO)")
        # numeric bounds ordered
        n = c.get("numeric")
        if n:
            d, g, r = n.get("dir"), n.get("green"), n.get("red")
            if d not in ("up", "down") or not isinstance(g, (int, float)) or not isinstance(r, (int, float)):
                errs.append(f"{k}: numeric needs dir up|down and numbers green/red")
            elif (d == "down" and g > r) or (d == "up" and g < r):
                errs.append(f"{k}: numeric thresholds out of order (dir={d}, green={g}, red={r})")
        # rule 5: never automatic — the red action is a yes/no proposal
        if "نعم" not in str(c.get("action_red", "")):
            errs.append(f"{k}: action_red must be a «نعم/لا» proposal to the merchant, never automatic")
    # cycles / reach the root
    for k in crit:
        seen, cur = [], k
        while cur in crit and crit[cur].get("parent"):
            if cur in seen:
                errs.append(f"cycle: {' -> '.join(seen + [cur])}")
                break
            seen.append(cur)
            cur = crit[cur]["parent"]
        else:
            if roots and cur != roots[0] and cur in crit:
                errs.append(f"{k}: does not reach the root (stops at {cur})")
    return errs


def warnings(crit):
    ex = [k for k, c in crit.items() if c.get("status") == "example⚠️"]
    cf = [k for k, c in crit.items() if c.get("conflict")]
    return ex, cf


# ------------------------------------------------------------------ views
def children(crit):
    ch = {}
    for k, c in crit.items():
        ch.setdefault(c.get("parent"), []).append(k)
    return ch


def tree(crit):
    ch = children(crit)

    def walk(k, depth):
        c = crit[k]
        flag = " ⚠️" if c["status"] != "real" else ""
        flag += " ⚡conflict" if c.get("conflict") else ""
        print(f"{'  ' * depth}{'└─ ' if depth else ''}{k} · {c['name']} · {c['owner']}{flag}")
        for x in ch.get(k, []):
            walk(x, depth + 1)

    for r in ch.get(None, []):
        walk(r, 0)


def nid(k):
    return k.replace(".", "_").replace("-", "_")


def cell(s):
    return str(s).replace("|", "¦").replace("\n", " ")


def table(crit):
    ch = children(crit)
    ex, cf = warnings(crit)
    L = ["# شجرة المعايير — تربح ولا تخسر؟", "",
         "> ملف مولَّد — ما تعدّلوش باليد. المصدر: `criteria.yaml` → `python3 .claude/criteria/criteria.py table`", "",
         "المعيار يتحط **قبل** في الخطة، والداطا تتقارن معاه. كل ابن يتحسب بالمقلوب من الجذر · كل معيار عندو وقتو · "
         "المستوى الفوقاني يغلب · الداطا تطلع للجذر · كل أحمر = اقتراح «نعم/لا» للتاجر، أبداً أوتوماتيكي.", "",
         f"**{len(crit)} معيار** · حقيقي: {len(crit) - len(ex)} · مثال ⚠️: {len(ex)} · تناقضات مفتوحة: {len(cf)}", "",
         "## الشجرة", "", "```mermaid", "flowchart TB"]
    for k, c in crit.items():
        label = c["name"].replace('"', "'") + (" ⚠️" if c["status"] != "real" else "")
        shape = f'(["{label}"])' if c["level"] == "root" else (f'["{label}"]' if c["level"] != "task" else f'("{label}")')
        L.append(f"  {nid(k)}{shape}")
    for k, c in crit.items():
        if c.get("parent"):
            L.append(f"  {nid(c['parent'])} --> {nid(k)}")
    L += ["  classDef ex stroke-dasharray: 5 5,stroke:#e8a33d",
          "  classDef root fill:#e8a33d,color:#000"]
    if ex:
        L.append(f"  class {','.join(nid(k) for k in ex)} ex")
    L.append(f"  class {','.join(nid(k) for k, c in crit.items() if c['level'] == 'root')} root")
    L += ["```", ""]
    for lvl in LEVELS:
        rows = [(k, c) for k, c in crit.items() if c["level"] == lvl]
        L += [f"## {LEVEL_AR[lvl]} ({len(rows)})", "",
              "| المعيار | الاسم | الأب | الصيغة | الوقت | أخضر | برتقالي | أحمر | المصدر | المولى | كي يحمار | من الأب | الحالة | من وين |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for k, c in rows:
            th = c["thresholds"]
            L.append("| " + " | ".join(cell(x) for x in [
                f"`{k}`", c["name"], f"`{c['parent']}`" if c.get("parent") else "—", c["formula"], c["when"],
                th["green"], th["orange"], th["red"], ", ".join(as_list(c["source"])), f"`{c['owner']}`",
                c["action_red"], c["derived_from"], c["status"], c["src"]]) + " |")
        L.append("")
    L += ["## التناقضات المفتوحة (المالك يحسم)", ""]
    L += [f"- `{k}` · {crit[k]['name']}: {crit[k]['conflict']}" for k in cf] or ["_ما كاين حتى تناقض._"]
    L += ["", "## الأمثلة ⚠️ (عتبة ناقصة ولا متنازع عليها)", ""]
    L += [f"- `{k}` · {crit[k]['name']}" for k in ex] or ["_ما كاين حتى مثال._"]
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("wrote .claude/criteria/CRITERIA.md")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    crit, agents = load()
    if cmd == "tree":
        return tree(crit)
    errs = check(crit, agents)
    for e in errs:
        print("ERROR", e)
    if errs:
        sys.exit(1)
    ex, cf = warnings(crit)
    per = {l: sum(1 for c in crit.values() if c["level"] == l) for l in LEVELS}
    print(f"ok: {len(crit)} criteria ({', '.join(f'{l} {n}' for l, n in per.items())}) — one root, no cycles, every owner exists")
    print(f"⚠️ {len(ex)} example⚠️: {', '.join(ex) or '—'}")
    print(f"⚡ {len(cf)} open conflicts: {', '.join(cf) or '—'}")
    if cmd == "table":
        table(crit)


if __name__ == "__main__":
    main()
