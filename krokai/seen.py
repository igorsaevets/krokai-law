# -*- coding: utf-8 -*-
"""K405c2 (design K405b D9, D11, D13, D14): what krokai SAW beside a check's decision - facts it can read, never a
statement anyone recorded, never a verdict, never an exit code. Three parts, one REPORT.md section («Decision
register», right after «Decision») and one result.json key («decision_register» «seen»):

- vanished reds (D10, `vanished.py`): a quotation the last check counted red that is no longer a quotation while its
  words still stand;
- settings (D11): the settings that decide what `check` compares (`config.CHECK_SETTINGS`) - their values are kept in
  result.json, and each one that differs from the last check AND from krokai's default is named;
- the category (D9): every place the matter's category is written - the attorney's answer in the questionnaire, the
  petition workspace, the questionnaire's header, the request list's header (`request_list.category_homes`) - side by
  side, when two of them differ, or the answer reads «not decided» while a workspace exists.

🔴 Why (K405 part 1, measured on main 3265aad - private record K405 part 1). C2: the attorney answered «o1a» in the
questionnaire, the workspace was made for eb1a, and no output of any command named o1a: `criteria_map.category_of`
takes the first home that exists and nothing compared them. R2: casefile.json «min_quote_length» 200 turned «1 to fix»
into «1 not checked» and no line said which setting had moved - the check record kept one digest of all settings. Nine
of nine architecture reviews (K405b) wanted both SEEN, never recorded as a statement.

NEVER: a category chosen or changed for anyone - what krokai builds with stays `category_of`'s first home (X12), and
the line says so; a command refused (X11); an exit code moved; a setting judged right or wrong. A setting is named once,
by the check that first runs with it (and `close` [9] after that check) - a person reads why it moved.

This module formats data its callers read; it reads no file (the layers: `request_list` reads the homes, `cli` the
last result.json)."""
from __future__ import annotations

from . import vanished as V
from . import decision_register as DR
from .config import CHECK_SETTINGS, DEFAULTS, check_values, setting_text

__all__ = ["settings", "empty", "category_named", "category_line", "setting_line", "console_lines", "report_md"]

WHAT = dict(CHECK_SETTINGS)
HOME_SAY = {"answer": "the attorney's answer", "workspace": "petition workspace", "questionnaire": "questionnaire header",
            "requests": "request list header"}
FROM_SAY = {"workspace": "the petition workspace", "questionnaire": "the questionnaire", "requests": "the request list"}


def empty():
    """The «seen» part of a run that compared nothing."""
    return dict(V.empty(), settings={"values": {}, "changed": []}, category=None)


def settings(prev, cfg):
    """{"values": this run's CHECK_SETTINGS values, "changed": [{setting, value, last, default, what}]} - a setting is
    named when the last check's result.json kept a value for it, this run's differs, and so does krokai's default.
    Nothing to compare with (a first check, a result.json from before K405c2) names nothing."""
    now = check_values(cfg.data)
    data = (prev or {}).get("data") or {}
    reg = data.get("decision_register") if isinstance(data.get("decision_register"), dict) else {}
    s = reg.get("seen") if isinstance(reg.get("seen"), dict) else {}
    st = s.get("settings") if isinstance(s.get("settings"), dict) else {}
    last = st.get("values") if isinstance(st.get("values"), dict) else {}
    dflt = check_values(DEFAULTS)
    changed = [{"setting": k, "value": v, "last": last[k], "default": dflt.get(k), "what": WHAT[k]}
               for k, v in now.items() if k in last and last[k] != v and dflt.get(k) != v]
    return {"values": now, "changed": changed}


def setting_line(x):
    return ("🟡 setting changed since the last check: %s %s (the last check: %s; krokai's default: %s) - %s"
            % (x.get("setting"), setting_text(x.get("value")), setting_text(x.get("last")),
               setting_text(x.get("default")), x.get("what") or ""))


def category_named(cat):
    """True when the homes call for a line: two of them name different categories; the attorney's answer reads «not
    decided» while a petition workspace exists; or the answer is no category id krokai knows and another home names
    one."""
    if not isinstance(cat, dict):
        return False
    homes = [h for h in cat.get("homes") or () if isinstance(h, dict)]
    vals = {h.get("value") for h in homes if h.get("value")}
    ans = next((h for h in homes if h.get("home") == "answer"), None)
    others = [h for h in homes if h.get("home") != "answer" and h.get("value")]
    if len(vals) > 1:
        return True
    if ans and ans.get("state") == "undecided":
        return any(h.get("home") == "workspace" for h in homes)
    return bool(ans and ans.get("state") == "other" and others)


def _home(h):
    if h.get("home") == "answer":
        words = " ".join(str(h.get("words") or "").split())
        words = words if len(words) <= 60 else words[:60].rsplit(" ", 1)[0] + " …"
        said = (h.get("value") if h.get("state") == "id" else "«%s» - %s" % (
            words, "not decided" if h.get("state") == "undecided" else "no category id krokai knows"))
        who = ["by %s" % ", ".join(h["by"])] if h.get("by") else ["no «by:»"]
        for k in ("spoke", "typed"):
            if h.get(k):
                who.append("%s: %s" % (k, ", ".join(h[k])))
        return "%s %s (%s line %s, %s)" % (HOME_SAY["answer"], said, h.get("file"), h.get("line"), ", ".join(who))
    return "%s %s (%s)" % (HOME_SAY.get(h.get("home"), h.get("home")), h.get("value"), h.get("file"))


def category_line(cat):
    """The one line (🟡) when `category_named`, else None - every home with its value, where it stands and who wrote
    it, then what krokai builds with."""
    if not category_named(cat):
        return None
    homes = [h for h in cat.get("homes") or () if isinstance(h, dict)]
    built = ("krokai builds with %s (%s)" % (cat.get("builds_with"), FROM_SAY.get(cat.get("from"), cat.get("from")))
             if cat.get("builds_with") else "krokai builds with none of them")
    return ("🟡 category: %s - %s; a person decides which stands, krokai changes none of them"
            % (" · ".join(_home(h) for h in homes), built))


def console_lines(reg):
    """`check`'s lines right after the decision (`run.decision_block`, at the head and again at the end): the settings
    named, then the vanished reds - inside the first ~2 000 characters (E-1574). The category is not repeated here:
    `petition status`, `next`, `close` and REPORT.md carry it."""
    s = (reg or {}).get("seen") if isinstance(reg, dict) else None
    if not isinstance(s, dict):
        return []
    st = s.get("settings") if isinstance(s.get("settings"), dict) else {}
    return [setting_line(x) for x in st.get("changed") or () if isinstance(x, dict)] + V.console_lines(reg)


def report_md(reg):
    """REPORT.md's «Decision register» (design D14, the part krokai SAW), right after «Decision»; [] when there is
    nothing to say - a matter where nothing moved reads as before."""
    s = (reg or {}).get("seen") if isinstance(reg, dict) else None
    if not isinstance(s, dict):
        return []
    st = s.get("settings") if isinstance(s.get("settings"), dict) else {}
    changed = [x for x in st.get("changed") or () if isinstance(x, dict)]
    cl = category_line(s.get("category"))
    body = V.report_body(s)
    told = DR.report_body(reg)               # K405d (D14): what krokai was TOLD, after what it saw
    if not (changed or cl or body):
        if not told:
            return []
        return ["## %s" % V.HEAD, "", "What a person told krokai, set beside what the matter holds - krokai keeps each "
                "statement and verifies none. No line here changes the decision or the exit code above.", ""] + told
    md = ["## %s" % V.HEAD, "",
          "What krokai saw comparing this check with the one before it%s%s. No line here changes the decision or the "
          "exit code above." % (" (`%s`)" % s["compared_with"] if s.get("compared_with") else "",
                                ", and reading where the matter names its category" if cl else ""), ""]
    if changed:
        md += ["### Settings changed since the last check (%d)" % len(changed), "",
               "Each decides what `check` compares; its value now differs from the last check's and from krokai's "
               "default. krokai does not judge the change - a person reads why it moved.", ""]
        md += ["* `%s` %s - the last check: %s; krokai's default: %s - %s"
               % (x.get("setting"), setting_text(x.get("value")), setting_text(x.get("last")),
                  setting_text(x.get("default")), x.get("what") or "") for x in changed]
        md.append("")
    if cl:
        md += ["### The category, where the matter names it", "", cl.replace("🟡 category: ", "🟡 ", 1), ""]
    return md + body + told
