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
    nt = [b for b in source["KJV_BOOKS"] if b["testament"] == "NT"]
    wisdom = [b for b in source["KJV_BOOKS"] if b["name"] in ("Psalms", "Proverbs")]
    books = nt + wisdom
    expected = [dict(b, order=i) for i, b in enumerate(books, 1)]
    require(len(nt) == 27 and len(wisdom) == 2 and reader["JESUS_BOOKS"] == expected, "Book list differs")
    require(set(reader["JESUS_INTROS"]) == {b["name"] for b in books}, "Introduction list differs")
    refs = [f"{b['name']} {n}" for b in books for n in range(1, b["chapters"] + 1)]
    require([c["ref"] for c in reader["JESUS"]] == refs, "Chapter order or coverage differs")
    kjv = {c["ref"]: c for c in source["KJV"]}
    texts = {b["name"]: [] for b in books}
    for chapter in reader["JESUS"]:
        ref = chapter["ref"]
        book, number = ref.rsplit(" ", 1)
        expected = [n for section in kjv[ref]["sections"] for n, _ in section["verses"]]
        if book in ("Psalms", "Proverbs"):
            require(all(s["heading"].strip() for s in chapter["sections"]), f"Missing heading in {ref}")
        if ref == "Psalms 119":
            starts = [s["verses"][0][0] for s in chapter["sections"]]
            require(starts == [f"119:{i}" for i in range(1, 177, 8)], "Psalm 119 stanza boundaries differ")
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
    require(sum(len(texts[b["name"]]) for b in nt) == 7957, "New Testament count differs")
    require(len(texts["Psalms"]) == 2461 and len(texts["Proverbs"]) == 915, "Wisdom book counts differ")
    require((len(refs), total) == (441, 11333), "Unexpected Jesus Bible totals")
    print(f"Verified {len(books)} books, {len(refs)} chapters and {total:,} verses.")


if __name__ == "__main__":
    main()
