import csv
import json
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parent.parent / "data"
CONDITIONS_FILE = DATA / "release_conditions.json"
OVERRIDES_FILE = DATA / "title_overrides.json"
DRAFTS_FILE = DATA / "drafts.csv"
MATCHES_FILE = DATA / "matches.csv"
REJECTED_FILE = DATA / "rejected.csv"

WIKIDATA = "https://www.wikidata.org/w/api.php"
WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"
SYMPTOM_QUERY = """
SELECT DISTINCT ?item ?label ?name WHERE {
  ?disease wdt:P780 ?item .
  ?item rdfs:label ?label . FILTER(LANG(?label) = "en")
  { ?item rdfs:label ?name } UNION { ?item skos:altLabel ?name }
  FILTER(LANG(?name) = "en")
}
"""
USER_AGENT = "DocPup-collector/0.1 (https://github.com/24f2008057/docpup)"
LICENCE = "CC BY-SA 4.0"
ICD_PROPERTIES = ("P494", "P4229")
FRAGMENTS = {
    "none", "recurrent", "usually ascending", "depends on the organ involved",
    "hands", "arm", "back", "neck", "jaw", "red", "itchy", "stuffy", "painful",
}

DRAFT_FIELDS = [
    "illness", "wikidata_id", "symptom", "found_in",
    "page_title", "revision", "licence", "frequency",
]
MATCH_FIELDS = [
    "illness", "icd10", "severity", "wikidata_id",
    "page_title", "matched_by", "symptoms_found",
]


def api(url: str, params: dict) -> dict:
    query = urlencode({**params, "format": "json", "maxlag": 5})
    request = Request(f"{url}?{query}", headers={"User-Agent": USER_AGENT})
    for attempt in range(5):
        time.sleep(1 + attempt * 5)
        try:
            with urlopen(request, timeout=90) as response:
                data = json.load(response)
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503):
                raise
            continue
        except (URLError, TimeoutError):
            continue
        if data.get("error", {}).get("code") != "maxlag":
            if "error" in data:
                raise RuntimeError(data["error"].get("info", "API error"))
            return data
    raise RuntimeError(f"No answer from {url}")


def load_conditions() -> list[dict]:
    data = json.loads(CONDITIONS_FILE.read_text(encoding="utf-8"))
    pairs = data.items() if isinstance(data, dict) else ((None, e) for e in data)
    return [
        {
            "name": entry.get("cond-name-eng") or entry.get("condition_name") or key,
            "icd10": entry.get("icd10-id") or "",
            "severity": entry.get("severity", ""),
        }
        for key, entry in pairs
    ]


def icd_key(code: str) -> str:
    return code.upper().replace(".", "")[:3]


def icd_codes(entity: dict) -> set[str]:
    codes = set()
    for prop in ICD_PROPERTIES:
        for claim in entity.get("claims", {}).get(prop, []):
            value = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
            if isinstance(value, str):
                codes.add(icd_key(value))
    return codes


def names_of(entity: dict) -> set[str]:
    names = {entity.get("labels", {}).get("en", {}).get("value", "")}
    names.update(a["value"] for a in entity.get("aliases", {}).get("en", []))
    return {n.casefold() for n in names if n}


def entities(**selector) -> list[dict]:
    data = api(WIKIDATA, {
        "action": "wbgetentities",
        "props": "labels|aliases|claims|sitelinks",
        "languages": "en",
        **selector,
    })
    return [e for e in data.get("entities", {}).values() if "missing" not in e]


def resolve_title(title: str) -> str:
    data = api(WIKIPEDIA, {
        "action": "query",
        "titles": title,
        "redirects": 1,
        "formatversion": 2,
    })
    page = data["query"]["pages"][0]
    return "" if page.get("missing") else page["title"]


def symptom_vocabulary() -> dict[str, str]:
    rows = api(SPARQL, {"query": SYMPTOM_QUERY})["results"]["bindings"]
    vocabulary = {}
    rows.sort(key=lambda r: (r["name"]["value"] != r["label"]["value"], r["item"]["value"]))
    for row in rows:
        vocabulary.setdefault(row["name"]["value"].casefold(), row["label"]["value"].casefold())
    return vocabulary


def find_item(condition: dict, override: str | None) -> tuple[str, str, str]:
    if override:
        title = resolve_title(override)
        if not title:
            return "", "", "override page missing"
        for entity in entities(sites="enwiki", titles=title):
            return entity["id"], title, "override"
        return "", title, "override (no Wikidata item)"

    found = api(WIKIDATA, {
        "action": "wbsearchentities",
        "search": condition["name"],
        "language": "en",
        "type": "item",
        "limit": 10,
    })
    ids = [hit["id"] for hit in found.get("search", [])]
    if not ids:
        return "", "", "not found"

    by_id = {e["id"]: e for e in entities(ids="|".join(ids))}
    candidates = [
        by_id[i] for i in ids
        if i in by_id and "enwiki" in by_id[i].get("sitelinks", {}) and icd_codes(by_id[i])
    ]
    wanted = icd_key(condition["icd10"])
    name = condition["name"].casefold()
    checks = (
        ("name and ICD-10", lambda e: name in names_of(e) and wanted in icd_codes(e)),
        ("ICD-10, check name", lambda e: wanted in icd_codes(e)),
        ("name, check ICD-10", lambda e: name in names_of(e)),
    )
    for label, matches in checks:
        for entity in candidates:
            if matches(entity):
                return entity["id"], entity["sitelinks"]["enwiki"]["title"], label
    return "", "", "not found"


def fetch_page(title: str) -> tuple[str, str, str]:
    data = api(WIKIPEDIA, {
        "action": "query",
        "prop": "revisions",
        "rvprop": "ids|content",
        "rvslots": "main",
        "titles": title,
        "redirects": 1,
        "formatversion": 2,
    })
    page = data["query"]["pages"][0]
    if page.get("missing"):
        return title, "", ""
    revision = page["revisions"][0]
    return page["title"], str(revision["revid"]), revision["slots"]["main"]["content"]


def strip_noise(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>", "", text)
    return re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)


def clean(term: str) -> str:
    term = re.sub(r"\([^)]*\)", "", term)
    term = term.replace("'", "").strip(" .:-{}").casefold()
    return re.sub(r"\s+", " ", term)


def infobox_value(text: str, key: str) -> str:
    start = re.search(r"\{\{\s*infobox", text, flags=re.I)
    if not start:
        return ""
    depth, part, parts = 0, [], []
    for token in re.findall(r"\{\{|\}\}|\[\[|\]\]|\||[^{}\[\]|]+|.", text[start.start():], flags=re.S):
        if token in ("{{", "[["):
            depth += 1
        elif token in ("}}", "]]"):
            depth -= 1
            if depth == 0:
                break
        if token == "|" and depth == 1:
            parts.append("".join(part))
            part = []
        else:
            part.append(token)
    parts.append("".join(part))
    for entry in parts:
        name, separator, value = entry.partition("=")
        if separator and name.strip().casefold() == key:
            return value
    return ""


def infobox_symptoms(text: str) -> list[str]:
    value = infobox_value(text, "symptoms")
    if not value.strip():
        return []
    value = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", value)
    value = re.sub(r"\{\{[^{}|]*\|", "\n", value)
    value = re.sub(r"\{\{[^{}]*\}\}|\}\}", "\n", value)
    parts = re.split(r"[,;\n*•|]|<[^>]*>|\band\b", value)
    return [t for t in (clean(p) for p in parts) if 2 < len(t) <= 60]


def section_symptoms(text: str) -> list[str]:
    match = re.search(
        r"^==[ \t]*(?:signs and symptoms|symptoms and signs|symptoms)[ \t]*==[ \t]*$(.*?)(?=^==[^=]|\Z)",
        text, flags=re.S | re.M | re.I,
    )
    if not match:
        return []
    targets = re.findall(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]", match.group(1))
    return [clean(t) for t in targets if ":" not in t and clean(t)]


def tidy(term: str) -> str:
    term = term.replace('"', "")
    term = re.sub(r"^[\w ]+:\s*", "", term)
    return re.sub(r"^(?:or|and)\s+", "", term).strip()


def singular(term: str, known) -> str:
    return term[:-1] if term.endswith("s") and term[:-1] in known else term


def symptoms_from(text: str, vocabulary: dict[str, str]) -> tuple[dict[str, str], set[str]]:
    text = strip_noise(text)
    found, rejected = {}, set()
    infobox = [tidy(term) for term in infobox_symptoms(text)]
    known = set(vocabulary) | set(infobox)
    for term in infobox:
        term = singular(term, known)
        if term in FRAGMENTS:
            rejected.add(term)
        elif term:
            found[vocabulary.get(term, term)] = "infobox"
    for term in section_symptoms(text):
        name = vocabulary.get(singular(term, known))
        if name is None:
            if term not in found:
                rejected.add(term)
        elif name not in found:
            found[name] = "section link"
        elif found[name] == "infobox":
            found[name] = "both"
    return found, rejected


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def collect() -> None:
    if DRAFTS_FILE.exists():
        raise SystemExit(f"{DRAFTS_FILE} already exists. Move it first so review work is not lost.")
    if not CONDITIONS_FILE.exists():
        raise SystemExit(f"Put DDXPlus's release_conditions.json in {DATA}")

    overrides = {}
    if OVERRIDES_FILE.exists():
        overrides = json.loads(OVERRIDES_FILE.read_text(encoding="utf-8"))

    vocabulary = symptom_vocabulary()
    if not vocabulary:
        raise SystemExit("Wikidata returned no symptom list, so nothing was saved.")

    drafts, matches, rejected = [], [], []
    for condition in load_conditions():
        name = condition["name"]
        item, title, matched_by = find_item(condition, overrides.get(name))
        symptoms, skipped, revision = {}, set(), ""
        if title:
            title, revision, text = fetch_page(title)
            symptoms, skipped = symptoms_from(text, vocabulary)
        rejected.extend(
            {"illness": name, "term": term, "page_title": title} for term in sorted(skipped)
        )
        matches.append({
            **{k: condition[k] for k in ("icd10", "severity")},
            "illness": name,
            "wikidata_id": item,
            "page_title": title,
            "matched_by": matched_by,
            "symptoms_found": len(symptoms),
        })
        drafts.extend(
            {
                "illness": name,
                "wikidata_id": item,
                "symptom": symptom,
                "found_in": found_in,
                "page_title": title,
                "revision": revision,
                "licence": LICENCE,
                "frequency": "",
            }
            for symptom, found_in in sorted(symptoms.items())
        )
        print(f"{name}: {matched_by}, {len(symptoms)} symptoms")

    write_csv(MATCHES_FILE, MATCH_FIELDS, matches)
    write_csv(REJECTED_FILE, ["illness", "term", "page_title"], rejected)
    write_csv(DRAFTS_FILE, DRAFT_FIELDS, drafts)
    print(f"Saved {len(drafts)} draft symptoms for {len(matches)} conditions.")


if __name__ == "__main__":
    collect()