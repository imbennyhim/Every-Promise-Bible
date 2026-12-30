"""Check every Jesus Bible manuscript and reader verse against the KJV order."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_data(name):
    fields = {}
    for line in (ROOT / "data" / (name + ".js")).read_text(encoding="utf-8").splitlines():
        if line.startswith("const "):
            key, value = line[6:].split(" = ", 1)
            fields[key] = json.loads(value.removesuffix(";"))
    return fields


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    source = read_data("kjv")
    reader = read_data("jesus")
    books = [b for b in source["KJV_BOOKS"] if b["testament"] == "NT"]
    expected = [dict(b, order=i) for i, b in enumerate(books, 1)]
    require(len(books) == 27 and reader["JESUS_BOOKS"] == expected, "Book list differs")
    require(set(reader["JESUS_INTROS"]) == {b["name"] for b in books}, "Introduction list differs")
    refs = [f"{b['name']} {n}" for b in books for n in range(1, b["chapters"] + 1)]
    require([c["ref"] for c in reader["JESUS"]] == refs, "Chapter order or coverage differs")
    kjv = {c["ref"]: c for c in source["KJV"]}
    texts = {b["name"]: [] for b in books}
    for chapter in reader["JESUS"]:
        ref = chapter["ref"]
        book, number = ref.rsplit(" ", 1)
        expected = [n for section in kjv[ref]["sections"] for n, _ in section["verses"]]
        found = []
        for section in chapter["sections"]:
            require(section["verses"], f"{ref} has an empty section")
            for label, text in section["verses"]:
                require(label.startswith(number + ":") and text.strip(), f"Invalid verse in {ref}")
                found.append(label)
                texts[book].append({"label": f"{book} {label}", "text": text})
        require(found == expected and len(set(found)) == len(found), f"{ref} references differ")
    for book, rows in texts.items():
        path = ROOT / "VoiceOfJesus" / (book.lower().replace(" ", "") + ".json")
        manuscript = json.loads(path.read_text(encoding="utf-8"))
        require(len(manuscript) == len(rows), f"{book} manuscript count differs")
        for row, original in zip(rows, manuscript):
            require(row == original, f"{row['label']} differs from {path.name}")
    total = sum(map(len, texts.values()))
    require((len(refs), total) == (260, 7957), "Unexpected New Testament totals")
    print(f"Verified {len(books)} books, {len(refs)} chapters and {total:,} verses.")


if __name__ == "__main__":
    main()
