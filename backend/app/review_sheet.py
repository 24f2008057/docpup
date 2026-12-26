import csv
import json
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

DATA = Path(__file__).resolve().parent.parent / "data"
WORKBOOK = DATA / "review.xlsx"
DRAFTS = DATA / "drafts.csv"
URGENCY = DATA / "illness_urgency.csv"
SEVERITY = DATA / "symptom_severity.csv"
SEED = DATA / "seed_illnesses.json"

FREQUENCIES = ["very common", "common", "occasional", "rare", "not a symptom"]
SEVERITIES = ["mild", "moderate", "serious", "emergency"]
URGENCIES = ["self care", "few days", "same day", "emergency"]

GUIDE = [
    "DocPup medical review",
    "Fill only the yellow cells. Leave a cell blank if you have not reviewed it. A partial review is fine.",
    "",
    "Frequencies: how often patients with the illness have the symptom.",
    "very common = about 9 in 10, common = about 6 in 10, occasional = about 2 in 10, rare = about 1 in 20.",
    "Use 'not a symptom' for wrong entries. To add a missing symptom, type the illness and symptom in a new row.",
    "Example: illness Influenza, symptom fever, frequency very common.",
    "",
    "Symptoms: how urgent the symptom is on its own (mild, moderate, serious, emergency).",
    "Illnesses: the lowest advice a patient should get if this illness is likely (self care, few days, same day, emergency).",
]


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def add_sheet(book, title, headers, rows, widths, choices, spare=0):
    sheet = book.create_sheet(title)
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    last = sheet.max_row + spare
    yellow = PatternFill("solid", fgColor="FFF2CC")
    for index, width in enumerate(widths):
        letter = chr(ord("A") + index)
        sheet.column_dimensions[letter].width = width
    for row in sheet.iter_rows(min_row=1, max_row=last, max_col=len(headers)):
        for cell in row:
            cell.font = Font(name="Arial", bold=cell.row == 1)
    column, options = choices
    validation = DataValidation(type="list", formula1=f'"{",".join(options)}"', allow_blank=True)
    validation.showErrorMessage = True
    sheet.add_data_validation(validation)
    validation.add(f"{column}2:{column}{last}")
    for number in range(2, last + 1):
        sheet[f"{column}{number}"].fill = yellow
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{chr(ord('A') + len(headers) - 1)}{last}"
    return sheet


def make() -> None:
    if WORKBOOK.exists():
        raise SystemExit(f"{WORKBOOK} already exists. Move it first so review work is not lost.")
    drafts = read_csv(DRAFTS)
    if not drafts:
        raise SystemExit(f"{DRAFTS} is missing or empty")
    urgency = {r["illness"]: r["min_urgency"] for r in read_csv(URGENCY)}
    severity = {r["symptom"]: r["severity"] for r in read_csv(SEVERITY)}
    seed = json.loads(SEED.read_text(encoding="utf-8"))

    book = Workbook()
    guide = book.active
    guide.title = "Read me"
    guide.column_dimensions["A"].width = 115
    for number, line in enumerate(GUIDE, start=1):
        cell = guide.cell(number, 1, line)
        cell.font = Font(name="Arial", bold=number == 1)
        cell.alignment = Alignment(wrap_text=True, vertical="top")

    pages = {}
    rows = []
    for row in drafts:
        link = ""
        if row["revision"]:
            link = f"https://en.wikipedia.org/w/index.php?oldid={row['revision']}"
            pages[row["illness"]] = row["page_title"]
        rows.append([row["illness"], row["symptom"], row["frequency"], link, ""])
    sheet = add_sheet(
        book, "Frequencies", ["illness", "symptom", "frequency", "source page", "notes"],
        rows, [40, 45, 18, 55, 40], ("C", FREQUENCIES), spare=300,
    )
    for cell in sheet["D"][1:]:
        if cell.value:
            cell.hyperlink = cell.value

    names = sorted({r["symptom"] for r in drafts} | {s["name"] for s in seed["symptoms"]} | set(severity))
    add_sheet(
        book, "Symptoms", ["symptom", "severity", "notes"],
        [[n, severity.get(n, ""), ""] for n in names],
        [45, 18, 40], ("B", SEVERITIES),
    )
    add_sheet(
        book, "Illnesses", ["illness", "min_urgency", "wikipedia page used", "notes"],
        [[n, urgency.get(n, ""), pages.get(n, ""), ""] for n in sorted({r["illness"] for r in drafts})],
        [40, 18, 40, 40], ("B", URGENCIES),
    )
    book.save(WORKBOOK)
    print(f"Saved {WORKBOOK}")


def sheet_rows(book, title: str):
    rows = book[title].iter_rows(values_only=True)
    headers = next(rows)
    for number, values in enumerate(rows, start=2):
        row = {h: str(v if v is not None else "").strip() for h, v in zip(headers, values)}
        if any(row.values()):
            yield number, row


def choice(value: str, options: list[str], where: str, errors: list[str]) -> str:
    text = " ".join(value.lower().replace("_", " ").split())
    if text and text not in options:
        errors.append(f"{where}: unknown value '{value}'")
    return text


def read() -> None:
    if not WORKBOOK.exists():
        raise SystemExit(f"{WORKBOOK} not found")
    book = load_workbook(WORKBOOK, read_only=True, data_only=True)
    drafts = read_csv(DRAFTS)
    by_key = {(r["illness"], r["symptom"].casefold()): r for r in drafts}
    illnesses = {r["illness"] for r in drafts}
    errors, seen, added = [], set(), []

    for number, row in sheet_rows(book, "Frequencies"):
        where = f"Frequencies row {number}"
        name, symptom = row["illness"], row["symptom"].casefold()
        frequency = choice(row["frequency"], FREQUENCIES, where, errors)
        if name not in illnesses or not symptom:
            errors.append(f"{where}: unknown illness or empty symptom")
        elif (name, symptom) in seen:
            errors.append(f"{where}: '{symptom}' is listed twice for {name}")
        elif (name, symptom) in by_key:
            by_key[name, symptom]["frequency"] = frequency
        else:
            new = dict.fromkeys(drafts[0], "")
            new.update(
                illness=name, symptom=symptom, frequency=frequency,
                found_in="doctor", licence="internal",
            )
            added.append(new)
        seen.add((name, symptom))

    severity, floors = {}, {}
    for number, row in sheet_rows(book, "Symptoms"):
        value = choice(row["severity"], SEVERITIES, f"Symptoms row {number}", errors)
        if value:
            severity[row["symptom"].casefold()] = value
    for number, row in sheet_rows(book, "Illnesses"):
        floors[row["illness"]] = choice(
            row["min_urgency"], URGENCIES, f"Illnesses row {number}", errors
        )

    missing = set(by_key) - seen
    if missing:
        errors.append(f"{len(missing)} rows were deleted from Frequencies. Restore them or mark them 'not a symptom'.")
    if errors:
        raise SystemExit("Nothing was saved.\n" + "\n".join(errors))

    write_csv(DRAFTS, list(drafts[0]), drafts + added)
    write_csv(URGENCY, ["illness", "min_urgency"], [{"illness": k, "min_urgency": v} for k, v in floors.items()])
    write_csv(SEVERITY, ["symptom", "severity"], [{"symptom": k, "severity": v} for k, v in severity.items()])
    filled = sum(1 for r in drafts + added if r["frequency"])
    print(f"Saved {filled} frequencies, {len(severity)} severities and {sum(map(bool, floors.values()))} minimum urgencies.")


if __name__ == "__main__":
    commands = {"make": make, "read": read}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit("Use: python -m app.review_sheet make | read")
    commands[sys.argv[1]]()
