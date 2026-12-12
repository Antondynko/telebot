import csv
import io

from keyboards import DURATIONS, LOCATIONS

CSV_HEADER = [
    "date",
    "had_headache",
    "painkiller",
    "duration",
    "location",
    "causes",
    "comment",
]

_YES_NO = {1: "Да", 0: "Нет"}
_DURATION_BY_CODE = {code: label for label, _, code in DURATIONS}
_LOCATION_BY_CODE = {code: label for label, _, code in LOCATIONS}


def format_entry_details(entry: dict) -> str:
    lines = [f"📅 {entry['date']}"]
    if entry.get("painkiller") is not None:
        lines.append(f"Обезболивающее: {_YES_NO[entry['painkiller']]}")
    if entry.get("duration") is not None:
        lines.append(
            f"Длительность: {_DURATION_BY_CODE[entry['duration']]}"
        )
    if entry.get("location") is not None:
        lines.append(
            f"Локализация: {_LOCATION_BY_CODE[entry['location']]}"
        )
    if entry.get("causes"):
        lines.append("Причины: " + "; ".join(entry["causes"]))
    if entry.get("comment"):
        lines.append(f"Комментарий: {entry['comment']}")
    return "\n".join(lines)


def build_csv(entries: list[dict]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_HEADER)
    for entry in entries:
        writer.writerow([
            entry["date"],
            _YES_NO.get(entry.get("had_headache"), ""),
            _YES_NO.get(entry.get("painkiller"), ""),
            _label(_DURATION_BY_CODE, entry.get("duration")),
            _label(_LOCATION_BY_CODE, entry.get("location")),
            "; ".join(entry.get("causes") or []),
            entry.get("comment") or "",
        ])
    return buffer.getvalue().encode("utf-8-sig")


def _label(mapping: dict, code: str | None) -> str:
    return mapping.get(code, "") if code is not None else ""
