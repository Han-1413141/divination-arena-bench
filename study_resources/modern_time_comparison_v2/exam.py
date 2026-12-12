"""Issue or verify the modern time comparison with field rounds 9–13."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = HERE.parent / "modern_time_comparison"
SPEC = importlib.util.spec_from_file_location("previous_time_comparison", OLD / "exam.py")
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)
from field_round9.time.paper import Yuanheng

sha, styled, canonical, check, read = base.sha, base.styled, base.canonical, base.check, base.read
MANIFEST = HERE / "manifest.json"
CHECKSUM = HERE / "manifest.sha256"
COHORTS = {
    **base.COHORTS,
    "four-under-assumed-zone": (None, base.FOUR, 6),
    "five-under-assumed-zone": (None, base.FIVE, 2),
}


class Loader(base.Loader):
    def __init__(self):
        super().__init__()
        self.yuanheng = Yuanheng()
        self.yuanheng_index = read(ROOT / "field_round9/time/index.json")
        self.later = read(HERE / "later_sources.json")
        self.charts = read(HERE / "later_charts.json")

    def instance(self, case, methods):
        if case in self.yuanheng.rows:
            row = self.yuanheng.rows[case]
            binding = {m: row["packets"][m]["sha256"] for m in methods}
            papers = {m: self.yuanheng.issue(case, m) for m in methods}
            cluster = row["participant_group"]
            release = "field_round9/time"
            evidence = "documented_cast_and_feedback"
        elif case in self.later:
            row = self.later[case]
            charts = self.charts[case]
            upstream = read(ROOT / row["paper_path"])
            form = next(f for f in upstream if f["id"] == case) if isinstance(upstream, list) else upstream
            question = form.get("question", form.get("prompt"))
            if case == "RN-3EDAE986C9B2":
                question = question.replace("根据以下正时课，", "")
            # The original answer is bound to option content, not its current position.
            questions = [{"id": case, "stem": question, "options": list(form["options"].values())}]
            binding = {m: row["upstream_files"][row["paper_path"]] for m in methods}
            papers = {m: {"case_id": case, "method": m, "context": "", "questions": questions,
                          "reference_calendar": charts["calendar"], "chart": charts["charts"][m]} for m in methods}
            cluster, release, evidence = row["event_group"], row["release"], row["evidence"]
        else:
            return super().instance(case, methods)
        baseline = papers["qimen_time"]
        stimulus = {k: baseline[k] for k in ("questions", "context", "reference_calendar")}
        for paper in papers.values():
            check(all(paper[k] == value for k, value in stimulus.items()), f"Shared stimulus changed: {case}")
            base.check_subject(paper)
        return {
            "case_id": case, "event_group": cluster, "source_release": release, "era_evidence": evidence,
            "question_ids": [q["id"] for q in baseline["questions"]],
            "cohort_can_use_recorded_chart": False, "included_in_published_fixed100_plan": False,
            "shared_stimulus_sha256": sha(canonical(stimulus)),
            "papers": {m: {"original": paper, "alternate": base.rotate(paper),
                           "origin": "derived_same_time", "upstream_sha256": binding[m]}
                       for m, paper in papers.items()},
        }


def build(loader):
    previous = read(OLD / "manifest.json")
    check(sha((OLD / "manifest.json").read_bytes()) == (OLD / "manifest.sha256").read_text("ascii").strip(),
          "Previous frozen manifest differs")
    loader.yuanheng.verify()
    result = previous
    result["schema"] = "divination.modern-time-comparison.field13"
    result["prior_manifest_sha256"] = sha((OLD / "manifest.json").read_bytes())
    paths = {f for row in loader.later.values() for f in row["upstream_files"]}
    paths.update(("field_round9/time/index.json", "field_round9/time/new_case_commitment.json"))
    result["source_sha256"] = {p: sha((ROOT / p).read_bytes()) for p in sorted(paths)}
    for case, row in loader.later.items():
        for path, expected in row["upstream_files"].items():
            check(result["source_sha256"][path] == expected, f"Source differs: {case}/{path}")
    result["later_sources_sha256"] = sha((HERE / "later_sources.json").read_bytes())
    result["later_charts_sha256"] = sha((HERE / "later_charts.json").read_bytes())
    for name, (_, methods, expected) in COHORTS.items():
        if "assumed-zone" in name:
            source = loader.charts
            cohort = result["cohorts"][name] = {"cases": [], "methods": methods}
            expected_total = expected
        else:
            source = loader.yuanheng.rows
            cohort = result["cohorts"][name]
            expected_total = expected + (2 if "five" in name else 4)
        for case in sorted(source):
            available = source[case].get("packets", source[case].get("charts"))
            if set(methods) <= set(available):
                cohort["cases"].append(case)
        cohort["cases"].sort()
        check(len(set(cohort["cases"])) == len(cohort["cases"]) == expected_total, f"Cohort changed: {name}")
    for source in (loader.yuanheng.rows, loader.charts):
        for case, data in source.items():
            check(case not in result["rows"], f"Repeated version case: {case}")
            available = data.get("packets", data.get("charts"))
            row = loader.instance(case, tuple(m for m in base.FIVE if m in available))
            for paper in row["papers"].values():
                for order in ("original", "alternate"):
                    value = paper[order]
                    paper[order] = sha(canonical(value)) if value is not None else None
            result["rows"][case] = row
    return result


if __name__ == "__main__":
    base.MANIFEST, base.CHECKSUM, base.COHORTS = MANIFEST, CHECKSUM, COHORTS
    base.Loader, base.build = Loader, build
    base.main()
