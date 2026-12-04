#!/usr/bin/env python3
"""ASVZ classes -> iCalendar feed (.ics) for your own calendar.

Read-only, no login. Uses the (unofficial) JSON endpoint of the ASVZ website.
Usage:  python3 asvz_ics.py  [-o asvz.ics]
Needs only the Python standard library (>= 3.9).
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

API = "https://asvz.ch/asvz_api/event_search"
TZ = ZoneInfo("Europe/Zurich")
PAGE = 100

# Sport IDs (tid) from the API
SPECIALS, TRIATHLON, RUNNING, SWIM = 80587, 45737, 45702, 45705
CALISTHENICS, UNIHOCKEY, HIKING = 80586, 45742, 45745
FITNESS_ADVICE, SPORTS_ADVICE, TESTS = 45676, 45718, 45733
YOGA, MEDITATION = 45750, 45682
KONDI, LES_MILLS_CORE, CYCLING, FUNCTIONAL_TRAINING = 45675, 198342, 45645, 45656
COURSES_CAMPS, OTHER_EVENTS = 30, 31   # general_type

# --- Settings ----------------------------------------------------------------
# Yoga/meditation: regular classes (hundreds!) are off by default,
# their courses and specials are always in.
YOGA_REGULAR = False
MEDITATION_GUIDED = False      # guided 45-minute meditation Mon–Fri 12:10 CAB
# Fitness advice (included in the membership): only slots with a free place
ADVICE_ONLY_FREE = True
# Tests (BIA, performance tests): often with a fee -> off
TEST_OFFERS = False
SKIP_CANCELLED = True
# Group fitness
CYCLING_CLASS = False          # indoor cycling (658 classes!) – set to True if you want to cycle in winter
FPT = False                    # Functional Performance Training
KONDI_ONLY_EVENING = True      # Kondi only from 17:00 or on weekends
# Only these sports centres (substring, e.g. ["Polyterrasse", "Irchel"]); empty = all.
# Does not apply to specials, courses, hiking and pools.
FACILITIES = []
# … or without changing the code, as an environment variable / .env / GitHub variable:
#   ASVZ_FACILITIES=Polyterrasse,Irchel
# Courses, camps and events of all sports: include them if the title or sport contains one of these
# (German, because the ASVZ titles are German)
SPECIAL_KEYWORDS = ["triathlon", "surf", "lauf", "running", "velo", "rad", "gravel", "bike",
                    "schwimm", "open water", "wander", "calisthenics", "unihockey", "kraft"]


def is_special(e):
    """Everything that is not a regular weekly class (course, camp, event, tournament, special)."""
    t = (e.get("event_type_name") or "").lower()
    title = (e.get("title") or "").lower()
    return t not in ("", "lektion") or "special" in title or "schnupper" in title


def local_start(e):
    return parse_dt(e["from_date"]).astimezone(TZ)


def tlike(e, *words):
    title = (e.get("title") or "").lower()
    return any(w.lower() in title for w in words)


def at_facility(e):
    if not FACILITIES:
        return True
    loc = f"{e.get('facility_name') or ''} {e.get('location') or ''}".lower()
    return any(f.lower() in loc for f in FACILITIES)


def evening_or_weekend(e):
    d = local_start(e)
    return d.weekday() >= 5 or d.hour >= 17


def keyword_special(e):
    text = f"{e.get('title') or ''} {e.get('sport_name') or ''}".lower()
    return any(re.search(rf"\b{re.escape(k)}", text) for k in SPECIAL_KEYWORDS)


# Rules: (facet, id) -> function e -> True (include) / False
SPORT_RULES = {
    SPECIALS: lambda e: True,
    TRIATHLON: lambda e: True,
    HIKING: lambda e: True,
    CALISTHENICS: lambda e: True,
    # Running with a triathlon focus: intervals, track, long runs + specials
    RUNNING: lambda e: is_special(e) or tlike(e, "intervall", "bahn", "longjog", "tempo", "triathlon"),
    # Swimming: triathlon and performance groups, crawl + courses/specials
    SWIM: lambda e: is_special(e) or tlike(e, "triathlon", "leistung", "crawl", "kraul"),
    # Unihockey: only specials + large field on Wednesday at about 18:00
    UNIHOCKEY: lambda e: is_special(e) or (
        tlike(e, "grossfeld") and local_start(e).weekday() == 2 and 17 <= local_start(e).hour <= 19
    ),
    FITNESS_ADVICE: lambda e: (not ADVICE_ONLY_FREE) or int(e.get("places_free") or 0) > 0,
    SPORTS_ADVICE: lambda e: (not ADVICE_ONLY_FREE) or int(e.get("places_free") or 0) > 0,
    TESTS: lambda e: TEST_OFFERS,
    YOGA: lambda e: YOGA_REGULAR or is_special(e),
    MEDITATION: lambda e: is_special(e) or (MEDITATION_GUIDED and not tlike(e, "freies")),
    KONDI: lambda e: is_special(e) or (at_facility(e) and (not KONDI_ONLY_EVENING or evening_or_weekend(e))),
    LES_MILLS_CORE: lambda e: is_special(e) or at_facility(e),
    CYCLING: lambda e: is_special(e) or (CYCLING_CLASS and at_facility(e)),
    FUNCTIONAL_TRAINING: lambda e: is_special(e) or (FPT and at_facility(e)),
}
SPORT_RULES[CALISTHENICS] = lambda e: is_special(e) or at_facility(e)

RULES = {("sport", k): v for k, v in SPORT_RULES.items()}
RULES[("general_type", COURSES_CAMPS)] = keyword_special
RULES[("general_type", OTHER_EVENTS)] = keyword_special
# ---------------------------------------------------------------------------


def parse_dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def fetch(params):
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "asvz-ics/1.0 (personal calendar)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as ex:  # noqa: BLE001
            if attempt == 2:
                raise
            print(f"  retry ({ex})", file=sys.stderr)
            time.sleep(3)


def fetch_facet(facet, tid):
    seen, out, offset = set(), [], 0
    while True:
        data = fetch({"_format": "json", "limit": PAGE, "offset": offset, "f[0]": f"{facet}:{tid}"})
        res = data.get("results") or []
        new = [e for e in res if e.get("nid") not in seen]
        if not new:
            break
        for e in new:
            seen.add(e.get("nid"))
            out.append(e)
        total = (data.get("count") or {}).get("total", 0)
        offset += PAGE
        if offset >= total or len(res) < PAGE:
            break
        time.sleep(0.5)  # be gentle with the server
    return out


def esc(s):
    return (str(s or "").replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def fold(line):
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        c = ch.encode("utf-8")
        if len(cur) + len(c) > (75 if not parts else 74):
            parts.append(cur.decode("utf-8"))
            cur = b""
        cur += c
    parts.append(cur.decode("utf-8"))
    return "\r\n ".join(parts)


def ics_dt(dt):
    return dt.strftime("%Y%m%dT%H%M%SZ")


def instructor(e):
    v = e.get("instructor_name")
    if isinstance(v, list):
        return ", ".join(map(str, v))
    return v or ""


def to_vevent(e, stamp):
    sport = e.get("sport_name") or ""
    title = e.get("title") or sport
    summary = title if sport.lower() in title.lower() else f"{sport}: {title}"
    if e.get("cancelled"):
        summary = "CANCELLED – " + summary
    loc = e.get("facility_name") or e.get("location") or ""
    if isinstance(loc, list):
        loc = ", ".join(loc)
    free, mx = e.get("places_free"), e.get("places_max")
    desc = []
    if e.get("niveau_name"):
        desc.append(f"Level: {e['niveau_name']}")
    if instructor(e):
        desc.append(f"Instructor: {instructor(e)}")
    if mx:
        desc.append(f"Free places: {free}/{mx} (as of {datetime.now(TZ):%d.%m. %H:%M})")
    if e.get("event_type_name"):
        desc.append(f"Type: {e['event_type_name']}")
    url = e.get("url") or ""
    if url:
        desc.append(url)
    lines = [
        "BEGIN:VEVENT",
        f"UID:asvz-{e.get('nid')}@asvz-ics",
        f"DTSTAMP:{stamp}",
        f"DTSTART:{ics_dt(parse_dt(e['from_date']))}",
        f"DTEND:{ics_dt(parse_dt(e['to_date']))}",
        f"SUMMARY:{esc(summary)}",
        f"LOCATION:{esc(loc)}",
        f"DESCRIPTION:{esc(chr(10).join(desc))}",
        f"CATEGORIES:{esc(sport)}",
    ]
    if url:
        lines.append(f"URL:{url}")
    if e.get("cancelled"):
        lines.append("STATUS:CANCELLED")
    lines.append("END:VEVENT")
    return [fold(l) for l in lines]


def build(events):
    stamp = ics_dt(datetime.now(timezone.utc))
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//asvz-ics//EN",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:ASVZ",
           "X-WR-TIMEZONE:Europe/Zurich", "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
           "X-PUBLISHED-TTL:PT6H"]
    for e in sorted(events, key=lambda e: e["from_date"]):
        out += to_vevent(e, stamp)
    out.append("END:VCALENDAR")
    return "\r\n".join(out) + "\r\n"


def select(raw_by_sport):
    picked = {}
    for key, events in raw_by_sport.items():
        rule = RULES[key]
        for e in events:
            if not e.get("from_date") or not e.get("to_date"):
                continue
            if SKIP_CANCELLED and e.get("cancelled"):
                continue
            if rule(e):
                picked[e.get("nid")] = e
    return list(picked.values())


WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def print_list(events, days, only_free):
    now = datetime.now(timezone.utc)
    last = None
    for e in sorted(events, key=lambda e: e["from_date"]):
        start = parse_dt(e["from_date"])
        if start < now or (start - now).days >= days:
            continue
        if only_free and e.get("places_max") and int(e.get("places_free") or 0) <= 0:
            continue
        d = start.astimezone(TZ)
        if d.date() != last:
            print(f"\n{WD[d.weekday()]} {d:%d.%m.}")
            last = d.date()
        end = parse_dt(e["to_date"]).astimezone(TZ)
        loc = e.get("facility_name") or e.get("location") or ""
        places = f"{e.get('places_free')}/{e.get('places_max')}" if e.get("places_max") else ""
        print(f"  {d:%H:%M}-{end:%H:%M}  {(e.get('sport_name') or '')[:16]:16}  "
              f"{(e.get('title') or '')[:38]:38}  {str(loc)[:24]:24} {places}")


def load_dotenv(path):
    """Minimal .env reader (KEY=VALUE); does not override variables that are already set."""
    import os
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip().removeprefix("export ").strip(), v.strip().strip("\"'")
            if v and k not in os.environ:
                os.environ[k] = v


def main():
    import os
    global FACILITIES
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    env_fac = os.environ.get("ASVZ_FACILITIES", "").strip()
    if env_fac:
        FACILITIES = [x.strip() for x in env_fac.split(",") if x.strip()]
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default="asvz.ics")
    ap.add_argument("--list", type=int, metavar="DAYS", nargs="?", const=7,
                    help="Also print the next DAYS days (default 7) as a list in the terminal")
    ap.add_argument("--free", action="store_true", help="In the list, show only classes with free places")
    ap.add_argument("--from-json", help='Test mode: raw data from JSON {"sport:45742": [events], ...}')
    args = ap.parse_args()

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            data = json.load(f)
            raw = {tuple(k.split(":")[:1]) + (int(k.split(":")[1]),): v for k, v in data.items()}
    else:
        raw = {}
        for key in RULES:
            raw[key] = fetch_facet(*key)
            print(f"{key[0]} {key[1]}: {len(raw[key])} events loaded", file=sys.stderr)

    events = select(raw)
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        f.write(build(events))
    if args.list:
        print_list(events, args.list, args.free)
    counts = {}
    for e in events:
        counts[e.get("sport_name")] = counts.get(e.get("sport_name"), 0) + 1
    print(f"{len(events)} events -> {args.out}", file=sys.stderr)
    for k, v in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {k}: {v}", file=sys.stderr)


if __name__ == "__main__":
    main()
