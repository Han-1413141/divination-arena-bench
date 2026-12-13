"""Fixed protocol for content-scored field trials and isolated open judgements."""
from pathlib import Path
import re
import string

from field_round17.exam import trial

require = trial.require
PROTOCOL = Path(__file__).resolve().parent


def bindings(root, names):
    files = {}
    for name in names:
        path = root / name
        require(path.is_file() and not path.is_symlink(), "Missing dependency")
        files[name] = trial.sha(path.read_bytes())
    return files


def options_for(row, indices, order):
    options = row["options"]
    n = len(options)
    labels = string.ascii_uppercase[:n]
    require(set(options) == set(labels) and 2 <= n <= 26, "Invalid option labels")
    require(len(set(options.values())) == n and all(s and s == s.strip() and s not in set(labels)
            for s in options.values()), "Ambiguous option")
    require(sorted(indices) == list(range(n)) and all(type(i) is int for i in indices), "Invalid order")
    require(order in trial.VARIANTS, "Unknown permutation")
    if order == "reordered":
        indices = indices[1:] + indices[:1]
    return {labels[j]: options[labels[index]] for j, index in enumerate(indices)}


def validate_paper(prompt, case):
    trial.blind(prompt)
    text = trial.canon(prompt).decode("utf-8")
    require(not re.search(r"://|(?:www\.)|#post_\d+", text, re.I) and case not in text,
            "Source or identifier in blind content")
    require(not set(prompt) - {"method", "question", "chart", "options", "reference"},
            "Unexpected model input")


def protocol_hashes():
    modules = ["common.py", "choice.py", "free.py", "signed.py", "../outcome_groups.py",
               "../../field_round17/exam.py", "../mixed_fact_trial/trial.py",
               "../mixed_fact_trial/accuracy.py", "../mixed_fact_trial/readback.py"]
    return bindings(PROTOCOL, modules)
