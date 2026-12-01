import os
from typing import Dict, List, Any, Optional
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, r2_score

from database import SessionLocal
from models import StudentRecord
from branch_curriculum import (
    ALL_SKILLS as CURRICULUM_SKILLS,
    get_branch_core_skills,
    get_branch_secondary_skills,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "saved_models")
CLASSIFIER_PATH = os.path.join(MODELS_DIR, "placement_classifier.joblib")
TIER1_CLASSIFIER_PATH = os.path.join(MODELS_DIR, "tier1_classifier.joblib")
REGRESSOR_PATH = os.path.join(MODELS_DIR, "ctc_regressor.joblib")
METADATA_PATH = os.path.join(MODELS_DIR, "feature_metadata.joblib")

DEFAULT_BRANCHES = ["CSE", "IT", "ECE", "EEE", "MECH"]
DEFAULT_TIERS = ["Tier-1 Product", "Tier-2 Service", "Core"]
TIER_CTC_BOUNDS = {
    "Tier-1 Product": (10.0, 48.0, 3.0),
    "Tier-2 Service": (3.8, 12.5, 1.2),
    "Core": (5.8, 26.0, 1.8),
}
DEFAULT_SKILLS = list(CURRICULUM_SKILLS)


def _parse_skills(skills_str: str) -> List[str]:
    if not skills_str or not isinstance(skills_str, str):
        return []
    return [s.strip() for s in skills_str.split(",") if s.strip()]


def _count_branch_skills(branch: str, skills_list: List[str]) -> tuple[int, int]:
    core_set = set(get_branch_core_skills(branch))
    sec_set = set(get_branch_secondary_skills(branch))
    core_cnt = sum(1 for sk in skills_list if sk in core_set)
    sec_cnt = sum(1 for sk in skills_list if sk in sec_set)
    return core_cnt, sec_cnt


def _build_feature_dataframe(
    df: pd.DataFrame,
    branches: List[str],
    skills_vocab: List[str],
    include_tier: bool = False,
) -> pd.DataFrame:
    """Build deterministic numeric feature matrix from student records."""
    feat = pd.DataFrame(index=df.index)
    feat["cgpa"] = df["cgpa"].astype(float)
    feat["active_backlogs"] = df["active_backlogs"].astype(int)
    feat["internships_count"] = df["internships_count"].astype(int)
    feat["projects_count"] = df["projects_count"].astype(int)
    feat["coding_score"] = df["coding_score"].astype(float)

    parsed_skills = df["skills"].apply(_parse_skills)
    feat["skills_count"] = parsed_skills.apply(len).astype(int)

    core_counts = [
        _count_branch_skills(b, lst)[0]
        for b, lst in zip(df["branch"], parsed_skills)
    ]
    sec_counts = [
        _count_branch_skills(b, lst)[1]
        for b, lst in zip(df["branch"], parsed_skills)
    ]
    feat["core_skills_count"] = core_counts
    feat["secondary_skills_count"] = sec_counts

    for b in branches:
        feat[f"branch_{b}"] = (df["branch"] == b).astype(int)

    for sk in skills_vocab:
        feat[f"skill_{sk}"] = parsed_skills.apply(lambda lst: 1 if sk in lst else 0)

    if include_tier:
        for tier in DEFAULT_TIERS:
            feat[f"tier_{tier}"] = (df["company_tier"] == tier).astype(int)

    return feat


def _summarize_sub_benchmarks(sub: pd.DataFrame, skills_vocab: List[str]) -> Dict[str, Any]:
    total = max(len(sub), 1)
    skill_stats = {}
    parsed = sub["skills"].apply(_parse_skills)
    for sk in skills_vocab:
        mask = parsed.apply(lambda lst: sk in lst)
        count = int(mask.sum())
        freq = round((count / total) * 100.0, 1)
        avg_ctc = round(float(sub.loc[mask, "ctc_lpa"].mean()), 2) if count > 0 else 0.0
        skill_stats[sk] = {"frequency_pct": freq, "avg_ctc": avg_ctc}

    sorted_skills = sorted(
        skill_stats.items(),
        key=lambda x: (x[1]["frequency_pct"], x[1]["avg_ctc"]),
        reverse=True,
    )
    return {
        "count": len(sub),
        "avg_ctc": round(float(sub["ctc_lpa"].mean()), 2) if len(sub) > 0 else 0.0,
        "skill_stats": skill_stats,
        "top_skills": [k for k, v in sorted_skills[:6] if v["frequency_pct"] > 0],
    }


def _compute_tier_benchmarks(df: pd.DataFrame, skills_vocab: List[str], branches: List[str]) -> Dict[str, Any]:
    """Compute skill frequency and average CTC impact among placed alumni per tier and per branch+tier."""
    placed_df = df[df["placement_status"] == True].copy()
    benchmarks: Dict[str, Any] = {}
    branch_tier_benchmarks: Dict[str, Any] = {}

    tiers = ["Tier-1 Product", "Tier-2 Service", "Core", "All"]
    for tier in tiers:
        sub = placed_df if tier == "All" else placed_df[placed_df["company_tier"] == tier]
        if sub.empty:
            sub = placed_df
        benchmarks[tier] = _summarize_sub_benchmarks(sub, skills_vocab)

        for b in branches:
            b_sub = placed_df[placed_df["branch"] == b] if tier == "All" else placed_df[(placed_df["branch"] == b) & (placed_df["company_tier"] == tier)]
            if not b_sub.empty:
                branch_tier_benchmarks[f"{b}::{tier}"] = _summarize_sub_benchmarks(b_sub, skills_vocab)

    return {"overall": benchmarks, "by_branch": branch_tier_benchmarks}


def train_models() -> Dict[str, Any]:
    """Train placement classifiers and tier-aware CTC regressor from DB records and persist."""
    os.makedirs(MODELS_DIR, exist_ok=True)
    db = SessionLocal()
    try:
        rows = db.query(StudentRecord).all()
        if not rows:
            raise ValueError("Database has no student records to train on.")

        data = [
            {
                "cgpa": r.cgpa,
                "active_backlogs": r.active_backlogs,
                "internships_count": r.internships_count,
                "projects_count": r.projects_count,
                "coding_score": r.coding_score,
                "branch": r.branch,
                "skills": r.skills,
                "placement_status": bool(r.placement_status),
                "company_tier": r.company_tier,
                "ctc_lpa": r.ctc_lpa,
            }
            for r in rows
        ]
        df = pd.DataFrame(data)
    finally:
        db.close()

    branches = sorted(list(set(DEFAULT_BRANCHES) | set(df["branch"].dropna().unique())))
    found_skills = set(DEFAULT_SKILLS)
    for s_str in df["skills"].dropna():
        found_skills.update(_parse_skills(s_str))
    skills_vocab = sorted(list(found_skills))

    X = _build_feature_dataframe(df, branches, skills_vocab, include_tier=False)
    y_cls = df["placement_status"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_cls, test_size=0.2, random_state=42, stratify=y_cls if y_cls.nunique() > 1 else None
    )

    classifier = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=4,
        random_state=42,
        n_jobs=-1,
    )
    classifier.fit(X_train, y_train)
    cls_acc = round(float(accuracy_score(y_test, classifier.predict(X_test))) * 100, 2)
    classifier.fit(X, y_cls)

    # Train Tier-1 Product readiness classifier across all students
    y_tier1 = ((df["placement_status"] == True) & (df["company_tier"] == "Tier-1 Product")).astype(int)
    tier1_classifier = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=4,
        random_state=42,
        n_jobs=-1,
    )
    tier1_classifier.fit(X, y_tier1)

    # Train Tier-Aware CTC Regressor on placed students only (includes company_tier features)
    placed_mask = df["placement_status"] == True
    X_reg_full = _build_feature_dataframe(df, branches, skills_vocab, include_tier=True)
    X_reg = X_reg_full.loc[placed_mask]
    y_reg = df.loc[placed_mask, "ctc_lpa"].astype(float)

    regressor = RandomForestRegressor(
        n_estimators=200,
        max_depth=12,
        min_samples_split=3,
        random_state=42,
        n_jobs=-1,
    )
    if len(X_reg) >= 10:
        Xr_train, Xr_test, yr_train, yr_test = train_test_split(X_reg, y_reg, test_size=0.2, random_state=42)
        regressor.fit(Xr_train, yr_train)
        reg_r2 = round(float(r2_score(yr_test, regressor.predict(Xr_test))), 3)
        regressor.fit(X_reg, y_reg)
    else:
        regressor.fit(X_reg, y_reg)
        reg_r2 = 0.0

    benchmarks_bundle = _compute_tier_benchmarks(df, skills_vocab, branches)

    metadata = {
        "feature_columns": list(X.columns),
        "regressor_feature_columns": list(X_reg.columns),
        "branches": branches,
        "skills_vocab": skills_vocab,
        "tier_benchmarks": benchmarks_bundle["overall"],
        "branch_tier_benchmarks": benchmarks_bundle["by_branch"],
        "metrics": {
            "total_records": len(df),
            "placed_records": int(placed_mask.sum()),
            "classifier_accuracy_pct": cls_acc,
            "regressor_r2": reg_r2,
        },
    }

    joblib.dump(classifier, CLASSIFIER_PATH)
    joblib.dump(tier1_classifier, TIER1_CLASSIFIER_PATH)
    joblib.dump(regressor, REGRESSOR_PATH)
    joblib.dump(metadata, METADATA_PATH)

    return metadata["metrics"]


def load_artifacts():
    """Load serialized models and metadata, retraining if missing or outdated."""
    required = (CLASSIFIER_PATH, TIER1_CLASSIFIER_PATH, REGRESSOR_PATH, METADATA_PATH)
    if not all(os.path.exists(p) for p in required):
        train_models()
    metadata = joblib.load(METADATA_PATH)
    feat_cols = metadata.get("feature_columns", [])
    if (
        "regressor_feature_columns" not in metadata
        or "core_skills_count" not in feat_cols
        or "branch_tier_benchmarks" not in metadata
    ):
        train_models()
        metadata = joblib.load(METADATA_PATH)
    classifier = joblib.load(CLASSIFIER_PATH)
    tier1_classifier = joblib.load(TIER1_CLASSIFIER_PATH)
    regressor = joblib.load(REGRESSOR_PATH)
    return classifier, tier1_classifier, regressor, metadata


def _vectorize_single(
    cgpa: float,
    backlogs: int,
    internships: int,
    projects: int,
    coding_score: float,
    branch: str,
    skills: List[str],
    columns: List[str],
    target_tier: Optional[str] = None,
) -> pd.DataFrame:
    clean_skills = [s.strip() for s in skills if s and s.strip()]
    core_cnt, sec_cnt = _count_branch_skills(branch, clean_skills)
    row = {col: 0 for col in columns}
    row["cgpa"] = cgpa
    row["active_backlogs"] = backlogs
    row["internships_count"] = internships
    row["projects_count"] = projects
    row["coding_score"] = coding_score
    if "skills_count" in row:
        row["skills_count"] = len(clean_skills)
    if "core_skills_count" in row:
        row["core_skills_count"] = core_cnt
    if "secondary_skills_count" in row:
        row["secondary_skills_count"] = sec_cnt

    branch_col = f"branch_{branch}"
    if branch_col in row:
        row[branch_col] = 1

    for sk in clean_skills:
        sk_col = f"skill_{sk}"
        if sk_col in row:
            row[sk_col] = 1

    if target_tier:
        tier_col = f"tier_{target_tier}"
        if tier_col in row:
            row[tier_col] = 1

    return pd.DataFrame([row], columns=columns)


def _evaluate_profile(
    cgpa: float,
    backlogs: int,
    internships: int,
    projects: int,
    coding_score: float,
    branch: str,
    skills: List[str],
    target_tier: str,
    classifier,
    tier1_classifier,
    regressor,
    metadata: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute tier-aware probability, eligibility guardrails, and expected CTC."""
    clean_skills = [s.strip() for s in skills if s and s.strip()]
    X_cls = _vectorize_single(
        cgpa, backlogs, internships, projects, coding_score, branch, clean_skills,
        metadata["feature_columns"],
    )
    X_reg = _vectorize_single(
        cgpa, backlogs, internships, projects, coding_score, branch, clean_skills,
        metadata["regressor_feature_columns"], target_tier=target_tier,
    )

    placed_idx = list(classifier.classes_).index(1) if 1 in classifier.classes_ else 0
    prob_any = float(classifier.predict_proba(X_cls)[0][placed_idx]) * 100.0

    if target_tier == "Tier-1 Product":
        if 1 in tier1_classifier.classes_:
            t1_idx = list(tier1_classifier.classes_).index(1)
            prob_t1 = float(tier1_classifier.predict_proba(X_cls)[0][t1_idx]) * 100.0
            raw_prob = min(prob_any, prob_t1)
        else:
            raw_prob = prob_any * 0.4
    elif target_tier == "Core":
        raw_prob = prob_any * (0.95 if branch in ("ECE", "EEE", "MECH") else 0.60)
    else:
        raw_prob = prob_any

    eligible = True
    reasons: List[str] = []

    if backlogs >= 1:
        eligible = False
        reasons.append(
            f"Active backlogs ({backlogs}) make you ineligible for campus placement drives until cleared."
        )
        cap = 10.0 if backlogs == 1 else (4.0 if backlogs == 2 else 0.0)
        raw_prob = min(raw_prob, cap)

    if cgpa < 6.0:
        eligible = False
        reasons.append(f"CGPA ({cgpa:.2f}) is below the minimum 6.00 eligibility cutoff.")
        raw_prob = min(raw_prob, 12.0)
    elif target_tier == "Tier-1 Product" and cgpa < 7.5:
        reasons.append(f"CGPA ({cgpa:.2f}) is below the typical 7.50 cutoff for Tier-1 Product companies.")
        raw_prob = min(raw_prob, 30.0 if cgpa >= 7.0 else 15.0)
    elif target_tier == "Core" and cgpa < 6.5:
        reasons.append(f"CGPA ({cgpa:.2f}) is below the typical 6.50 cutoff for Core companies.")
        raw_prob = min(raw_prob, 25.0)

    n_skills = len(clean_skills)
    core_count, sec_count = _count_branch_skills(branch, clean_skills)
    branch_core_list = get_branch_core_skills(branch)
    soft_set = {
        "Python", "Java", "C", "C++", "SQL", "Data Structures", "Operating Systems",
        "DBMS", "Computer Networks", "System Design", "React", "Node.js", "AWS",
        "Docker", "Machine Learning", "Power BI",
    }
    software_count = sum(1 for sk in clean_skills if sk in soft_set)

    if n_skills < 2:
        eligible = False
        reasons.append(
            f"Insufficient technical skills ({n_skills} selected; at least 2 core/relevant skills are required)."
        )
        raw_prob = min(raw_prob, 4.0 if n_skills == 0 else 15.0)
    elif target_tier == "Core":
        if branch in ("ECE", "EEE", "MECH") and core_count < 2:
            eligible = False
            reasons.append(
                f"Core {branch} placements primarily require branch core subjects (e.g. {', '.join(branch_core_list[:3])}); software languages are secondary."
            )
            raw_prob = min(raw_prob, 18.0)
        elif branch in ("ECE", "EEE", "MECH") and core_count < 3:
            reasons.append(
                f"Adding more {branch} core subjects (currently {core_count}/3+ recommended) improves Core company shortlisting."
            )
            raw_prob = min(raw_prob, 65.0)
    elif target_tier == "Tier-2 Service":
        if branch in ("ECE", "EEE", "MECH") and software_count == 0:
            reasons.append(
                f"IT/Service roles require at least 1 secondary programming/database skill (e.g. C, Python, Java, or SQL) alongside {branch} core subjects."
            )
            raw_prob = min(raw_prob, 35.0)
    elif target_tier == "Tier-1 Product":
        if n_skills < 4:
            reasons.append(
                f"Only {n_skills} skills selected; Tier-1 Product roles typically require 4+ technical skills."
            )
            raw_prob = min(raw_prob, 32.0)
        cs_core_t1 = sum(
            1 for sk in clean_skills
            if sk in ("Data Structures", "System Design", "Operating Systems", "DBMS", "Machine Learning", "AWS")
        )
        if cs_core_t1 < 2:
            reasons.append(
                "Tier-1 Product interviews require core CS engineering skills (Data Structures, System Design, OS, DBMS, AWS, or ML)."
            )
            raw_prob = min(raw_prob, 35.0)

    # Technical / coding score cutoffs differ between Core engineering and Software roles
    if target_tier == "Core" and branch in ("ECE", "EEE", "MECH"):
        if coding_score < 35.0:
            eligible = False
            reasons.append(
                f"Technical & aptitude score ({coding_score:.0f}/100) is below the minimum 35/100 screening threshold."
            )
            raw_prob = min(raw_prob, 15.0)
    else:
        if coding_score < 40.0:
            eligible = False
            reasons.append(
                f"Coding & technical score ({coding_score:.0f}/100) is below the minimum 40/100 screening threshold."
            )
            raw_prob = min(raw_prob, 15.0)
        elif target_tier == "Tier-1 Product" and coding_score < 70.0:
            reasons.append(
                f"Coding score ({coding_score:.0f}/100) is below the 70+ benchmark for Tier-1 Product interviews."
            )
            raw_prob = min(raw_prob, 35.0 if coding_score >= 60.0 else 20.0)

    if eligible and not reasons and (internships > 3 or projects > 6):
        extra_exp_prob = min(
            8.0,
            1.8 * float(np.log1p(max(0, internships - 3)))
            + 0.9 * float(np.log1p(max(0, projects - 6))),
        )
        raw_prob += extra_exp_prob

    final_prob = round(float(max(0.0, min(99.5, raw_prob))), 1)

    if backlogs > 0:
        status = "Ineligible (Active Backlogs)"
    elif not eligible:
        status = "Ineligible (Skill/Academic Cutoff)"
    elif final_prob >= 75.0:
        status = "High Readiness"
    elif final_prob >= 50.0:
        status = "Moderate Readiness"
    else:
        status = "Needs Improvement"

    if not eligible or final_prob < 40.0:
        predicted_ctc = 0.0
        ctc_range = [0.0, 0.0]
    else:
        raw_ctc = float(regressor.predict(X_reg)[0])
        low_b, high_b, spread = TIER_CTC_BOUNDS.get(target_tier, (3.8, 48.0, 2.0))
        span = high_b - low_b
        # Present 2026 package calibration + diminishing-returns lift for extensive internships/projects (up to 30)
        exp_lift = span * (
            0.025
            + 0.045 * float(np.log1p(max(0, internships - 2)))
            + 0.018 * float(np.log1p(max(0, projects - 3)))
        )
        predicted_ctc = round(max(low_b, min(high_b, raw_ctc + exp_lift)), 2)
        ctc_low = round(max(low_b, predicted_ctc - spread), 1)
        ctc_high = round(min(high_b, predicted_ctc + spread), 1)
        ctc_range = [ctc_low, ctc_high]

    return {
        "prob": final_prob,
        "status": status,
        "ctc": predicted_ctc,
        "ctc_range": ctc_range,
        "eligible": eligible,
        "reasons": reasons,
    }


def predict_student_profile(
    cgpa: float,
    backlogs: int,
    internships: int,
    projects: int,
    coding_score: float,
    branch: str,
    skills: List[str],
    target_tier: str = "Tier-1 Product",
) -> Dict[str, Any]:
    """Predict placement probability, expected CTC, and compute skill gap recommendations."""
    classifier, tier1_classifier, regressor, metadata = load_artifacts()
    clean_skills = [s.strip() for s in skills if s and s.strip()]

    base = _evaluate_profile(
        cgpa, backlogs, internships, projects, coding_score, branch, clean_skills,
        target_tier, classifier, tier1_classifier, regressor, metadata,
    )

    # Branch- and Tier-aware Skill Gap & Benchmarking Engine
    overall_benchmarks = metadata.get("tier_benchmarks", {})
    branch_benchmarks = metadata.get("branch_tier_benchmarks", {})

    branch_tier_info = branch_benchmarks.get(f"{branch}::{target_tier}")
    if branch_tier_info and branch_tier_info.get("count", 0) >= 3:
        tier_info = branch_tier_info
    elif branch_benchmarks.get(f"{branch}::All", {}).get("count", 0) >= 3:
        tier_info = branch_benchmarks[f"{branch}::All"]
    else:
        tier_info = overall_benchmarks.get(target_tier) or overall_benchmarks.get("All", {})

    skill_stats = tier_info.get("skill_stats", {})
    branch_core_list = get_branch_core_skills(branch)
    branch_sec_list = get_branch_secondary_skills(branch)
    branch_core_set = set(branch_core_list)
    branch_allowed = set(branch_core_list + branch_sec_list)

    if target_tier == "Tier-1 Product":
        cs_t1 = {"Data Structures", "System Design", "Operating Systems", "DBMS", "Machine Learning", "AWS", "Python", "C++", "Java"}
        allowed_pool = branch_allowed | cs_t1
    else:
        allowed_pool = branch_allowed

    top_tier_skills = [sk for sk in tier_info.get("top_skills", []) if sk in allowed_pool]
    if not top_tier_skills:
        top_tier_skills = branch_core_list[:6]

    student_skill_set = set(clean_skills)
    matched_skills = [sk for sk in clean_skills if sk in top_tier_skills]
    if not matched_skills:
        matched_skills = [
            sk for sk in clean_skills
            if sk in allowed_pool and skill_stats.get(sk, {}).get("frequency_pct", 0) >= 20.0
        ]

    if top_tier_skills:
        overlap = len(student_skill_set.intersection(set(top_tier_skills)))
        skill_match_pct = round((overlap / len(top_tier_skills)) * 100.0, 1)
    else:
        skill_match_pct = 0.0

    # Identify missing high-impact branch-relevant skills and simulate probability + CTC boost
    candidate_missing = [
        sk for sk in metadata["skills_vocab"]
        if sk not in student_skill_set and sk in allowed_pool
    ]
    candidate_missing.sort(
        key=lambda sk: (
            1 if (target_tier == "Core" and sk in branch_core_set) else 0,
            skill_stats.get(sk, {}).get("frequency_pct", 0.0),
            skill_stats.get(sk, {}).get("avg_ctc", 0.0),
        ),
        reverse=True,
    )

    missing_recommendations = []
    for sk in candidate_missing[:5]:
        sim_skills = clean_skills + [sk]
        sim = _evaluate_profile(
            cgpa, backlogs, internships, projects, coding_score, branch, sim_skills,
            target_tier, classifier, tier1_classifier, regressor, metadata,
        )

        prob_delta = round(max(0.0, sim["prob"] - base["prob"]), 1)
        ctc_delta = round(max(0.0, sim["ctc"] - base["ctc"]), 2)
        freq_pct = skill_stats.get(sk, {}).get("frequency_pct", 20.0)

        missing_recommendations.append({
            "skill": sk,
            "frequency_pct": freq_pct,
            "simulated_probability_boost": prob_delta,
            "simulated_ctc_boost": ctc_delta,
        })

    # Feature importance explanations
    importances = classifier.feature_importances_
    cols = metadata["feature_columns"]
    tech_label = "Technical & Coding Score" if branch in ("ECE", "EEE", "MECH") else "Coding Score"
    core_map = {
        "cgpa": ("CGPA", f"{cgpa:.2f} / 10.0"),
        "coding_score": (tech_label, f"{coding_score:.0f} / 100"),
        "active_backlogs": ("Active Backlogs", str(backlogs)),
        "internships_count": ("Internships", str(internships)),
        "projects_count": ("Projects", str(projects)),
        f"branch_{branch}": ("Branch", branch),
    }

    feat_list = []
    for col, imp in zip(cols, importances):
        if col in core_map:
            label, val = core_map[col]
            feat_list.append({
                "feature": label,
                "importance": round(float(imp) * 100.0, 1),
                "value": val,
            })

    skill_imp = sum(
        imp for col, imp in zip(cols, importances)
        if col.startswith("skill_") or col in ("skills_count", "core_skills_count", "secondary_skills_count")
    )
    core_cnt, sec_cnt = _count_branch_skills(branch, clean_skills)
    feat_list.append({
        "feature": f"{branch} Core & Technical Skills",
        "importance": round(float(skill_imp) * 100.0, 1),
        "value": f"{core_cnt} core + {sec_cnt} secondary",
    })
    feat_list.sort(key=lambda x: x["importance"], reverse=True)

    return {
        "placement_probability": base["prob"],
        "predicted_status": base["status"],
        "predicted_ctc_lpa": base["ctc"],
        "predicted_ctc_range": base["ctc_range"],
        "skill_match_pct": skill_match_pct,
        "matched_skills": matched_skills,
        "missing_recommended_skills": missing_recommendations,
        "feature_importances": feat_list[:6],
        "eligible": base["eligible"],
        "eligibility_reasons": base["reasons"],
        "target_tier": target_tier,
    }

