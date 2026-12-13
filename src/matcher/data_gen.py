"""Seeded synthetic data generator for resume-matcher-ai.

Run:  python src/matcher/data_gen.py
Same seed => byte-identical JSONL files.
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
N_CANDIDATES = 300
N_JOBS = 60
N_APPLICATIONS = 1200

# Fixed window (never datetime.now(), otherwise output changes every run)
WINDOW_START = datetime(2026, 1, 1)
WINDOW_DAYS = 180  # ~6 months
WINDOW_END = WINDOW_START + timedelta(days=WINDOW_DAYS)

# canonical skill -> messy aliases seen in real resumes
SKILL_ALIASES = {
    "Python": ["Python", "python", "PYTHON", "Python3", "py"],
    "JavaScript": ["JavaScript", "javascript", "JS", "js", "Javascript"],
    "TypeScript": ["TypeScript", "typescript", "TS"],
    "Node.js": ["Node.js", "NodeJS", "nodejs", "node", "Node JS"],
    "React": ["React", "ReactJS", "React.js", "react"],
    "Java": ["Java", "java", "JAVA"],
    "SQL": ["SQL", "sql", "Sql"],
    "PostgreSQL": ["PostgreSQL", "Postgres", "postgres", "psql"],
    "Docker": ["Docker", "docker", "Dockerized apps"],
    "Kubernetes": ["Kubernetes", "k8s", "K8s"],
    "AWS": ["AWS", "aws", "Amazon Web Services"],
    "Git": ["Git", "git", "GitHub"],
    "FastAPI": ["FastAPI", "fastapi", "Fast API"],
    "Django": ["Django", "django"],
    "Pandas": ["Pandas", "pandas"],
    "scikit-learn": ["scikit-learn", "sklearn", "Scikit-Learn"],
    "Machine Learning": ["Machine Learning", "ML", "machine learning"],
    "Excel": ["Excel", "excel", "MS Excel"],
}

FAMILIES = {
    "backend": ["Python", "Node.js", "Java", "SQL", "PostgreSQL", "FastAPI", "Django", "Docker", "Git"],
    "frontend": ["JavaScript", "TypeScript", "React", "Node.js", "Git"],
    "data": ["Python", "SQL", "Pandas", "scikit-learn", "Machine Learning", "Excel"],
    "devops": ["Docker", "Kubernetes", "AWS", "Git", "Python"],
}
FAMILY_NAMES = list(FAMILIES)  # fixed order -> deterministic

TITLES = {
    "backend": ["Backend Engineer", "Python Developer", "API Engineer"],
    "frontend": ["Frontend Engineer", "React Developer", "Web Developer"],
    "data": ["Data Analyst", "Data Scientist", "ML Engineer"],
    "devops": ["DevOps Engineer", "Cloud Engineer", "Site Reliability Engineer"],
}
LEVELS = ["Junior", "", "", "Senior"]
CITIES = ["Lahore", "Karachi", "Islamabad", "Rawalpindi", "Faisalabad", "Peshawar", "Remote"]


def messy(rng: random.Random, canonical: str) -> str:
    """Return an alias of the skill with random casing/whitespace noise."""
    s = rng.choice(SKILL_ALIASES[canonical])
    r = rng.random()
    if r < 0.15:
        s = s + " "
    elif r < 0.25:
        s = " " + s
    elif r < 0.32:
        s = s.upper()
    elif r < 0.40:
        s = s.lower()
    return s


def pick_skills(rng: random.Random, family: str, k: int, exclude=()) -> list[str]:
    if k <= 0:
        return []
    pool = [s for s in FAMILIES[family] if s not in exclude]
    k_main = min(len(pool), max(1, round(k * 0.7)))
    main = rng.sample(pool, k_main)
    rest_pool = [s for s in SKILL_ALIASES if s not in main and s not in exclude]
    extras = rng.sample(rest_pool, min(k - k_main, len(rest_pool)))
    return main + extras


def _iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat()


def generate(seed: int = SEED):
    rng = random.Random(seed)

    # ---------- candidates ----------
    candidates, cand_canon = [], {}
    for i in range(N_CANDIDATES):
        cid = f"C{i + 1:04d}"
        family = rng.choice(FAMILY_NAMES)
        fresh_grad = rng.random() < 0.15
        if fresh_grad:
            years = rng.choice([0, 0, 1])
            k = rng.randint(0, 3)  # sparse profile
        else:
            years = rng.randint(1, 15)
            k = rng.randint(4, 9)
        canon = pick_skills(rng, family, k)
        raw = [messy(rng, c) for c in canon]
        city = rng.choice(CITIES)
        if fresh_grad:
            resume = (f"Recent graduate based in {city}. Looking for an entry-level "
                      f"{rng.choice(TITLES[family])} role. "
                      + (f"Coursework and projects using {', '.join(raw)}." if raw else "Eager to learn."))
        else:
            resume = (f"{years} years of experience as a {rng.choice(TITLES[family])} in {city}. "
                      f"Hands-on with {', '.join(raw)}. Comfortable working in agile teams.")
        cand_canon[cid] = (canon, years)
        candidates.append({
            "candidate_id": cid, "city": city, "years_exp": years,
            "raw_skills": raw, "resume_text": resume,
        })

    # ---------- jobs ----------
    jobs, job_canon = [], {}
    for i in range(N_JOBS):
        jid = f"J{i + 1:03d}"
        family = rng.choice(FAMILY_NAMES)
        req = pick_skills(rng, family, rng.randint(3, 5))
        pref = pick_skills(rng, family, rng.randint(2, 3), exclude=req)
        created = WINDOW_START + timedelta(days=rng.randint(0, 120), hours=rng.randint(0, 23))
        title = f"{rng.choice(LEVELS)} {rng.choice(TITLES[family])}".strip()
        label = lambda s: messy(rng, s) if rng.random() < 0.25 else s  # noqa: E731
        job_canon[jid] = (req, pref, created)
        jobs.append({
            "job_id": jid, "title": title,
            "required_skills": [label(s) for s in req],
            "preferred_skills": [label(s) for s in pref],
            "created_at": _iso(created),
        })

    # ---------- applications ----------
    cand_ids = [c["candidate_id"] for c in candidates]
    job_ids = [j["job_id"] for j in jobs]
    seen, apps = set(), []
    while len(apps) < N_APPLICATIONS:
        cid, jid = rng.choice(cand_ids), rng.choice(job_ids)
        if (cid, jid) in seen:
            continue
        seen.add((cid, jid))
        req, pref, created = job_canon[jid]
        cskills, years = cand_canon[cid]
        req_ratio = sum(s in cskills for s in req) / len(req)
        pref_ratio = sum(s in cskills for s in pref) / len(pref)
        p = min(0.95, 0.03 + 0.55 * req_ratio + 0.10 * pref_ratio + 0.01 * min(years, 8))
        span = int((WINDOW_END - created).total_seconds())
        applied = created + timedelta(seconds=rng.randint(0, span))
        apps.append({
            "candidate_id": cid, "job_id": jid,
            "applied_at": _iso(applied),
            "shortlisted": 1 if rng.random() < p else 0,
        })
    apps.sort(key=lambda a: (a["applied_at"], a["candidate_id"], a["job_id"]))
    return candidates, jobs, apps


def write_jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def main(argv=None) -> None:
    default_out = Path(__file__).resolve().parents[2] / "data" / "synthetic"
    ap = argparse.ArgumentParser(description="Generate seeded synthetic resume-matcher data")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", type=Path, default=default_out)
    args = ap.parse_args(argv)

    candidates, jobs, apps = generate(args.seed)
    write_jsonl(args.out / "candidates.jsonl", candidates)
    write_jsonl(args.out / "jobs.jsonl", jobs)
    write_jsonl(args.out / "applications.jsonl", apps)
    print(f"seed={args.seed}: {len(candidates)} candidates, {len(jobs)} jobs, "
          f"{len(apps)} applications -> {args.out}")


if __name__ == "__main__":
    main()