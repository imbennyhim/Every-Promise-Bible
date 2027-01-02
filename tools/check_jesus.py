"""Check every Jesus Bible manuscript and reader verse against the KJV order."""
import json
import re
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


OLD_FORMS = re.compile(
    r"\b(?:ye|thee|thou|thy|thine|thyself|wilt|wast|wert|hast|hath|hadst|laidst|"
    r"dost|doth|didst|shalt|saith|spake|verily|whosoever|canst|couldst|"
    r"shouldst|wouldst|mayest|mightest|knowest|sayest|[a-z]+edst|nots|unwashen|betimes|"
    r"(?:com|giv|go|do|tak|mak|lov|believ|abid|dwell|walk|hear|seek|know)eth)\b",
    re.IGNORECASE,
)


def check_language(ref, text):
    match = OLD_FORMS.search(text)
    if match:
        raise ValueError(f"{ref} contains an older form or typo: {match.group()}")


def check_speakers(chapters):
    script = (ROOT / "data/jesus-speakers.js").read_text(encoding="utf-8")
    cues = json.loads(script.split("const JESUS_SPEAKERS = ", 1)[1].strip().removesuffix(";"))
    require(list(cues) == [c["ref"] for c in chapters], "Speaker chapter coverage differs")
    samples = {
        "John 1:29": ["Jesus", "John the Baptist"],
        "John 1:30": ["John the Baptist"],
        "John 1:31": ["John the Baptist"],
        "John 1:32": ["Jesus", "John the Baptist"],
        "John 3:2": ["Jesus", "Nicodemus"],
        "John 3:3": ["Jesus"],
        "John 3:4": ["Jesus", "Nicodemus"],
        "Psalms 23:1": ["Jesus"],
        "Psalms 51:9": ["David"],
        "Psalms 51:10": ["Jesus", "David"],
        "Psalms 51:11": ["David"],
        "Luke 1:1": ["Jesus", "Luke"],
        "Acts 20:35": ["Paul", "Jesus"],
        "1 John 2:1": ["John", "Jesus"],
        "Revelation 22:20": ["Jesus", "John"],
    }
    count = 0
    for chapter in chapters:
        ref = chapter["ref"]
        verses = {v.split(":")[1]: t for s in chapter["sections"] for v, t in s["verses"]}
        marks = cues[ref]
        require(marks.keys() <= verses.keys(), f"Unknown cue verse in {ref}")
        current = None
        for number, text in verses.items():
            loc = f"{ref}:{number}"
            if ref.startswith("Psalms ") and number == "1":
                text = text.split("\n", 1)[-1]
            positions = []
            voices = []
            for turn in marks.get(number, []):
                require(len(turn) in (2, 3), f"Invalid speaker entry at {loc}")
                cue, name = turn[:2]
                require(name.strip() or (len(turn) == 3 and turn[2].strip()), f"Empty cue at {loc}")
                pos = text.find(cue, positions[-1] if positions else 0) if cue else 0
                require(pos >= 0 and (not pos or text[pos-1].isspace()), f"Missing cue {cue} at {loc}")
                require(not positions or positions[-1] < pos, f"Out of order at {loc}")
                if name:
                    require(name != current, f"Duplicate speaker at {loc}")
                    if pos and not voices:
                        voices.append(current)
                    current = name
                    voices.append(name)
                    count += 1
                positions.append(pos)
            require(current and (number != "1" or positions[0] == 0), f"No opening voice at {loc}")
            if loc in samples:
                require((voices or [current]) == samples.pop(loc), f"Check who speaks at {loc}")
    require(not samples, "Missing speaker samples")
    print(f"Verified {count:,} speaker labels.")


def main():
    source = read_data("kjv")
    reader = read_data("jesus")
    nt = [b for b in source["KJV_BOOKS"] if b["testament"] == "NT"]
    wisdom = [b for b in source["KJV_BOOKS"] if b["name"] in ("Psalms", "Proverbs")]
    books = nt + wisdom
    expected = [dict(b, order=i) for i, b in enumerate(books, 1)]
    require(len(nt) == 27 and len(wisdom) == 2 and reader["JESUS_BOOKS"] == expected, "Book list differs")
    require(set(reader["JESUS_INTROS"]) == {b["name"] for b in books}, "Introduction list differs")
    for book, intro in reader["JESUS_INTROS"].items():
        check_language(book, intro)
    refs = [f"{b['name']} {n}" for b in books for n in range(1, b["chapters"] + 1)]
    require([c["ref"] for c in reader["JESUS"]] == refs, "Chapter order or coverage differs")
    check_speakers(reader["JESUS"])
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
        check_language(ref, chapter["title"])
        found = []
        for section in chapter["sections"]:
            check_language(ref, section["heading"])
            require(section["verses"], f"{ref} has an empty section")
            for label, text in section["verses"]:
                require(label.startswith(number + ":") and text.strip(), f"Invalid verse in {ref}")
                check_language(f"{book} {label}", text)
                found.append(label)
                texts[book].append({"label": f"{book} {label}", "text": text})
        require(found == expected and len(set(found)) == len(found), f"{ref} references differ")
    for book, rows in texts.items():
        path = ROOT / "VoiceOfJesus" / (book.lower().replace(" ", "") + ".json")
        manuscript = json.loads(path.read_text(encoding="utf-8"))
        require(len(manuscript) == len(rows), f"{book} manuscript count differs")
        for row, original in zip(rows, manuscript):
            require(row == original, f"{row['label']} differs from {path.name}")
    # Guard against paraphrasing the first-person text during language updates.
    samples = {
        "John 3:16": (
            "For God so loved the world, that he gave his only begotten Son, "
            "that whoever believes in me should not perish, but have everlasting life."
        ),
        "John 14:6": (
            "I say unto him, I am the way, the truth, and the life: "
            "no man comes unto the Father, but by me."
        ),
        "Psalms 23:1": "A Psalm of David.\nI am your shepherd; you shall not want.",
        "Proverbs 3:5": "Trust in me with all your heart; and lean not unto your own understanding.",
    }
    by_ref = {row["label"]: row["text"] for rows in texts.values() for row in rows}
    for ref, expected_text in samples.items():
        require(by_ref[ref] == expected_text, f"Review the King James phrasing at {ref}")
    total = sum(map(len, texts.values()))
    require(sum(len(texts[b["name"]]) for b in nt) == 7957, "New Testament count differs")
    require(len(texts["Psalms"]) == 2461 and len(texts["Proverbs"]) == 915, "Wisdom book counts differ")
    require((len(refs), total) == (441, 11333), "Unexpected Jesus Bible totals")
    print(f"Verified {len(books)} books, {len(refs)} chapters and {total:,} verses.")


if __name__ == "__main__":
    main()
