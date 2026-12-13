from datetime import datetime

from matcher.data_gen import (N_APPLICATIONS, N_CANDIDATES, N_JOBS, WINDOW_END,
                              WINDOW_START, generate, main)

FILES = ["candidates.jsonl", "jobs.jsonl", "applications.jsonl"]


def test_two_runs_with_seed_42_are_byte_identical(tmp_path):
    a, b = tmp_path / "run1", tmp_path / "run2"
    main(["--seed", "42", "--out", str(a)])
    main(["--seed", "42", "--out", str(b)])
    for name in FILES:
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_different_seed_changes_output():
    assert generate(42) != generate(7)


def test_row_counts_and_schema():
    cands, jobs, apps = generate(42)
    assert len(cands) == N_CANDIDATES == 300
    assert len(jobs) == N_JOBS == 60
    assert len(apps) == N_APPLICATIONS == 1200
    assert set(cands[0]) == {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"}
    assert set(jobs[0]) == {"job_id", "title", "required_skills", "preferred_skills", "created_at"}
    assert set(apps[0]) == {"candidate_id", "job_id", "applied_at", "shortlisted"}


def test_applications_valid_and_in_six_month_window():
    cands, jobs, apps = generate(42)
    cids = {c["candidate_id"] for c in cands}
    jids = {j["job_id"] for j in jobs}
    assert len({(a["candidate_id"], a["job_id"]) for a in apps}) == len(apps)  # no dupes
    for a in apps:
        assert a["candidate_id"] in cids and a["job_id"] in jids
        assert a["shortlisted"] in (0, 1)
        assert WINDOW_START <= datetime.fromisoformat(a["applied_at"]) <= WINDOW_END


def test_realistic_messiness_present():
    cands, jobs, _ = generate(42)
    raw = [s for c in cands for s in c["raw_skills"]]
    assert any(s != s.strip() for s in raw)                  # stray whitespace
    assert any(s.islower() for s in raw) and any(s[:1].isupper() for s in raw)  # mixed case
    assert {"Node.js", "NodeJS"} <= {s.strip() for s in raw}  # aliases
    assert sum(c["years_exp"] <= 1 and len(c["raw_skills"]) <= 3 for c in cands) >= 10  # fresh grads