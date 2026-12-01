from datetime import datetime, timezone
import random
import numpy as np
from database import Base, engine, SessionLocal, ensure_schema_columns
from models import StudentRecord
from branch_curriculum import (
    ALL_SKILLS,
    CORE_COMPANIES_BY_BRANCH,
    get_branch_core_skills,
    get_branch_secondary_skills,
)

BRANCHES = ["CSE", "IT", "ECE", "EEE", "MECH"]
CLASS_YEARS = ["1st Year", "2nd Year", "3rd Year", "4th Year"]
SECTIONS = ["A", "B", "C"]
YEARS = [2022, 2023, 2024, 2025, 2026]
GENDERS = ["Male", "Female", "Other"]

COMPANIES_BY_TIER = {
    "Tier-1 Product": [
        ("Amazon", 26.0, 46.0),
        ("Microsoft", 24.0, 44.0),
        ("Google", 30.0, 48.0),
        ("Atlassian", 28.0, 46.0),
        ("Zoho", 10.0, 18.0),
        ("Adobe", 20.0, 36.0),
    ],
    "Tier-2 Service": [
        ("TCS", 4.0, 11.0),
        ("Infosys", 4.0, 9.5),
        ("Accenture", 4.5, 11.5),
        ("Cognizant", 4.0, 9.0),
        ("Deloitte", 6.8, 12.5),
        ("Wipro", 3.8, 8.0),
    ],
    "Core": [
        ("Bosch", 6.0, 12.5),
        ("L&T", 5.8, 11.0),
        ("Siemens", 6.5, 13.5),
        ("Tata Motors", 6.0, 11.5),
        ("Qualcomm", 16.0, 26.0),
    ],
}

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Diya", "Ananya", "Saanvi", "Aadhya", "Kiara", "Myra",
    "Pari", "Riya", "Navya", "Meera", "Rohan", "Karthik", "Nikhil", "Siddharth",
    "Pranav", "Sneha", "Pooja", "Neha", "Kavya", "Shruti", "Varun", "Tanvi"
]
LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Gupta", "Kumar",
    "Singh", "Joshi", "Kulkarni", "Desai", "Mehta", "Rao", "Chopra", "Bhat"
]


def _class_for_batch(year: int) -> str:
    if year <= 2024:
        return "4th Year"
    if year == 2025:
        return "4th Year"
    return "4th Year"


def seed_database(num_records: int = 500, force: bool = False) -> int:
    """Generate and insert realistic synthetic placement records."""
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns()
    db = SessionLocal()
    try:
        existing = db.query(StudentRecord).count()
        if existing > 0 and not force:
            # Backfill any legacy rows that lack class_year/section/email
            legacy = db.query(StudentRecord).filter(
                (StudentRecord.email == "") | (StudentRecord.class_year == "")
            ).all()
            for r in legacy:
                if not r.class_year:
                    r.class_year = "4th Year"
                if not r.section:
                    r.section = "A"
                if not r.email:
                    slug = r.name.lower().replace(" ", ".")
                    r.email = f"{slug}.{r.student_id.lower()}@college.edu"
                if not r.phone:
                    r.phone = f"+91 98{abs(hash(r.student_id)) % 100000000:08d}"
                if not r.updated_at:
                    r.updated_at = datetime.now(timezone.utc).isoformat()
            if legacy:
                db.commit()
            return existing

        if force and existing > 0:
            db.query(StudentRecord).delete()
            db.commit()

        rng = random.Random(42)
        np_rng = np.random.default_rng(42)

        records = []
        now_iso = datetime.now(timezone.utc).isoformat()

        for idx in range(1, num_records + 1):
            year = rng.choice(YEARS)
            branch = rng.choices(BRANCHES, weights=[0.32, 0.22, 0.20, 0.13, 0.13])[0]
            class_year = "4th Year"
            section = rng.choice(SECTIONS)
            gender = rng.choices(GENDERS, weights=[0.58, 0.40, 0.02])[0]
            first = rng.choice(FIRST_NAMES)
            last = rng.choice(LAST_NAMES)
            name = f"{first} {last}"
            student_id = f"STU{year}{branch[:2]}{idx:04d}"
            email = f"{first.lower()}.{last.lower()}.{idx}@college.edu"
            phone = f"+91 {rng.randint(7000000000, 9999999999)}"

            year_bonus = (year - 2022) * 0.06
            branch_bonus = 0.30 if branch in ("CSE", "IT") else (0.10 if branch == "ECE" else -0.15)

            cgpa = float(np.clip(np_rng.normal(7.5 + branch_bonus * 0.4, 0.98), 4.8, 9.95))
            cgpa = round(cgpa, 2)
            tenth_percent = round(float(np.clip(np_rng.normal(81.0 + (cgpa - 7.5) * 4, 7.5), 55.0, 99.0)), 1)
            twelfth_percent = round(float(np.clip(np_rng.normal(79.0 + (cgpa - 7.5) * 4.5, 8.0), 55.0, 99.0)), 1)

            if cgpa >= 8.0:
                active_backlogs = rng.choices([0, 1], weights=[0.96, 0.04])[0]
            elif cgpa >= 6.8:
                active_backlogs = rng.choices([0, 1, 2], weights=[0.80, 0.15, 0.05])[0]
            else:
                active_backlogs = rng.choices([0, 1, 2, 3, 4], weights=[0.42, 0.26, 0.17, 0.10, 0.05])[0]

            internships_count = rng.choices([0, 1, 2, 3, 4, 5], weights=[0.32, 0.36, 0.20, 0.07, 0.03, 0.02])[0]
            projects_count = rng.choices([0, 1, 2, 3, 4, 5, 6, 8, 10], weights=[0.04, 0.12, 0.23, 0.25, 0.18, 0.09, 0.05, 0.02, 0.02])[0]

            base_coding = (
                44
                + (cgpa - 6.0) * 10.0
                + internships_count * 5.5
                + (10 if branch in ("CSE", "IT") else 0)
                - active_backlogs * 9.0
            )
            coding_score = round(float(np.clip(np_rng.normal(base_coding, 11.0), 12.0, 99.0)), 1)

            branch_core = get_branch_core_skills(branch)
            branch_secondary = get_branch_secondary_skills(branch)
            branch_pool = branch_core + branch_secondary

            # Vary skill count realistically (0 to 8) correlated with academic & technical preparation
            if (cgpa < 6.0 and coding_score < 40) or active_backlogs >= 2:
                num_skills = rng.choices([0, 1, 2, 3, 4], weights=[0.18, 0.30, 0.28, 0.16, 0.08])[0]
            elif cgpa >= 7.5 and (coding_score >= 68 or internships_count >= 1):
                num_skills = rng.choices([3, 4, 5, 6, 7], weights=[0.10, 0.26, 0.30, 0.22, 0.12])[0]
            else:
                num_skills = rng.choices([1, 2, 3, 4, 5, 6], weights=[0.08, 0.18, 0.28, 0.24, 0.14, 0.08])[0]

            skill_weights = []
            for sk in branch_pool:
                is_core = sk in branch_core
                w = 3.2 if is_core else 1.2
                if branch in ("ECE", "EEE", "MECH") and not is_core and coding_score >= 65:
                    w *= 1.4
                if branch in ("CSE", "IT") and coding_score >= 75 and sk in ("Data Structures", "System Design", "Operating Systems", "DBMS", "AWS", "Machine Learning"):
                    w *= 1.4
                skill_weights.append(w)

            chosen_skills = []
            pool = list(branch_pool)
            weights = list(skill_weights)
            for _ in range(min(num_skills, len(pool))):
                pick = rng.choices(pool, weights=weights, k=1)[0]
                chosen_skills.append(pick)
                i = pool.index(pick)
                pool.pop(i)
                weights.pop(i)

            core_count = sum(1 for sk in chosen_skills if sk in branch_core)
            soft_skills = {"Python", "Java", "C", "C++", "SQL", "Data Structures", "React", "Node.js", "AWS", "Docker", "Machine Learning", "Power BI", "System Design", "DBMS", "Operating Systems", "Computer Networks"}
            software_count = sum(1 for sk in chosen_skills if sk in soft_skills)

            # Realistic B.Tech campus eligibility gates:
            # 1) Active backlogs disqualify from campus drives
            # 2) Minimum CGPA >= 6.0 required
            # 3) At least 2 relevant skills and minimum technical/coding score
            if branch in ("CSE", "IT"):
                min_tech_ok = coding_score >= 40.0 and core_count >= 1
            else:
                # Core branches can qualify via strong core subjects (tech score >= 35) OR IT transition (coding >= 45 & software skills)
                min_tech_ok = (core_count >= 2 and coding_score >= 35.0) or (software_count >= 1 and coding_score >= 45.0)

            eligible = (
                active_backlogs == 0
                and cgpa >= 6.0
                and len(chosen_skills) >= 2
                and min_tech_ok
            )

            if not eligible:
                placed = False
            else:
                if branch in ("CSE", "IT"):
                    readiness = (
                        (cgpa - 6.7) * 1.1
                        + (coding_score - 55.0) * 0.065
                        + internships_count * 0.65
                        + projects_count * 0.22
                        + (core_count - 2) * 0.55
                        + (len(chosen_skills) - 3) * 0.30
                        + year_bonus
                        + branch_bonus
                    )
                else:
                    # For ECE/EEE/MECH: core branch subjects carry primary weight, software skills are secondary
                    readiness = (
                        (cgpa - 6.6) * 1.15
                        + (core_count - 2) * 0.90
                        + software_count * 0.35
                        + (coding_score - 48.0) * 0.04
                        + internships_count * 0.65
                        + projects_count * 0.24
                        + year_bonus
                    )
                prob = 1.0 / (1.0 + np.exp(-readiness))
                placed = rng.random() < prob

            if placed:
                cs_core_match = sum(1 for s in chosen_skills if s in ("Data Structures", "System Design", "Operating Systems", "DBMS", "Machine Learning", "AWS"))
                tier1_eligible = (
                    branch in ("CSE", "IT", "ECE")
                    and cgpa >= 7.5
                    and coding_score >= 72.0
                    and len(chosen_skills) >= 4
                    and cs_core_match >= 2
                )
                tier1_prob = 1.0 / (
                    1.0
                    + np.exp(
                        -(
                            (cgpa - 7.9) * 1.4
                            + (coding_score - 76.0) * 0.09
                            + internships_count * 0.7
                            + (len(chosen_skills) - 4) * 0.45
                        )
                    )
                )

                core_eligible = (
                    branch in ("ECE", "EEE", "MECH")
                    and cgpa >= 6.5
                    and core_count >= 2
                )

                if tier1_eligible and rng.random() < tier1_prob:
                    tier = "Tier-1 Product"
                elif core_eligible and (software_count == 0 or core_count >= software_count or rng.random() < 0.68):
                    tier = "Core"
                elif software_count >= 1 and coding_score >= 42.0:
                    tier = "Tier-2 Service"
                elif core_eligible:
                    tier = "Core"
                else:
                    tier = "Tier-2 Service"

                if tier == "Core":
                    branch_core_companies = CORE_COMPANIES_BY_BRANCH.get(branch, CORE_COMPANIES_BY_BRANCH["MECH"])
                    if branch == "ECE":
                        if cgpa >= 7.5 and core_count >= 3 and coding_score >= 58.0:
                            core_pool = branch_core_companies
                        else:
                            core_pool = [c for c in branch_core_companies if c[1] < 14.0]
                    else:
                        core_pool = branch_core_companies
                    comp, low_ctc, high_ctc = rng.choice(core_pool or branch_core_companies)
                elif tier == "Tier-1 Product":
                    if cgpa >= 8.3 and coding_score >= 82.0 and internships_count >= 1:
                        t1_pool = [c for c in COMPANIES_BY_TIER["Tier-1 Product"] if c[0] != "Zoho"]
                    else:
                        t1_pool = [c for c in COMPANIES_BY_TIER["Tier-1 Product"] if c[1] <= 26.0]
                    comp, low_ctc, high_ctc = rng.choice(t1_pool or COMPANIES_BY_TIER["Tier-1 Product"])
                else:
                    if cgpa >= 7.2 and coding_score >= 60.0 and len(chosen_skills) >= 3:
                        t2_pool = [c for c in COMPANIES_BY_TIER["Tier-2 Service"] if c[1] >= 4.0]
                    else:
                        t2_pool = [c for c in COMPANIES_BY_TIER["Tier-2 Service"] if c[1] <= 4.5]
                    comp, low_ctc, high_ctc = rng.choice(t2_pool or COMPANIES_BY_TIER["Tier-2 Service"])

                skill_strength = min(1.0, (core_count * 1.2 + software_count * 0.7) / 6.5)
                project_strength = min(1.0, projects_count / 6.0)
                intern_strength = min(1.0, internships_count / 4.0)
                year_ctc_boost = (year - 2022) * 0.03
                strength = np.clip(
                    ((cgpa - 6.0) / 4.0) * 0.30
                    + (coding_score / 100.0) * 0.28
                    + intern_strength * 0.16
                    + project_strength * 0.08
                    + skill_strength * 0.18
                    + year_ctc_boost,
                    0.0,
                    1.0,
                )
                noise_std = 1.1 if tier == "Tier-1 Product" else (0.6 if tier == "Core" else 0.4)
                ctc = low_ctc + (high_ctc - low_ctc) * (0.22 + 0.75 * strength) + np_rng.normal(0, noise_std)
                ctc = round(float(np.clip(ctc, low_ctc, high_ctc)), 2)
            else:
                tier = "None"
                comp = "None"
                ctc = 0.0

            records.append(
                StudentRecord(
                    student_id=student_id,
                    name=name,
                    batch_year=year,
                    branch=branch,
                    class_year=class_year,
                    section=section,
                    gender=gender,
                    email=email,
                    phone=phone,
                    cgpa=cgpa,
                    tenth_percent=tenth_percent,
                    twelfth_percent=twelfth_percent,
                    active_backlogs=active_backlogs,
                    internships_count=internships_count,
                    projects_count=projects_count,
                    coding_score=coding_score,
                    skills=", ".join(chosen_skills),
                    placement_status=placed,
                    company_name=comp,
                    company_tier=tier,
                    ctc_lpa=ctc,
                    updated_at=now_iso,
                )
            )

        db.bulk_save_objects(records)
        db.commit()
        return len(records)
    finally:
        db.close()


if __name__ == "__main__":
    count = seed_database(500, force=True)
    print(f"Seeded {count} student placement records into the database.")
