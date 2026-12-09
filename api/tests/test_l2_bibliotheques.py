"""L2: the nine symbol libraries live together. Every `lib:` name is unique in the whole
library, each domain file has unique names, and the subjects of a lesson aim at real files
(file name = domain). No paid call."""

import json
from collections import Counter

from app.generation.domains import SUBJECTS, choose_domains
from app.scenario import library as lib
from app.scenario import prompt

FILES = sorted(lib.LIB_DIR.glob("*.json"))


def test_the_whole_library_loads_without_duplicate() -> None:
    lib.library.cache_clear()
    names = lib.library()  # raises on a name found in two files
    assert sum(len(v) for v in lib.library_files().values()) == len(names)


def test_each_domain_file_has_unique_names() -> None:
    seen: Counter[str] = Counter()
    for file in FILES:
        data = json.loads(file.read_text(encoding="utf-8"))
        own = [sym["name"] for sym in data["symbols"]]
        dup = [n for n, k in Counter(own).items() if k > 1]
        assert not dup, f"{file.stem}: {dup}"
        seen.update(own)
    assert not [n for n, k in seen.items() if k > 1]


def test_subjects_aim_at_real_files_and_every_domain_file_is_reached() -> None:
    files = lib.library_files()
    aimed = {d for subject in SUBJECTS.values() for d in subject.domains}
    assert aimed <= set(files), sorted(aimed - set(files))
    assert set(prompt.domain_files()) <= aimed, sorted(set(prompt.domain_files()) - aimed)
    # with every real file available, no subject loses a domain
    for name, subject in SUBJECTS.items():
        got = choose_domains(" ".join(subject.words), available=list(files))
        assert got and set(got) <= aimed, name


def test_renamed_symbols_keep_their_domain() -> None:
    files = lib.library_files()
    assert "entonnoir" in files["chimie"] and "entonnoir_conversion" in files["commerce"]
    assert "prisme" in files["physique"] and "prisme_droit" in files["maths-info-eco"]
    assert "urne" in files["pictos"] and "urne_vote" in files["humanites"]
    assert "engrenage_cinematique" in files["mecanique-si"]
