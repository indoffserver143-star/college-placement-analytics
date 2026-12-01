import React, { useEffect, useState } from 'react';
import {
  BrainCircuit,
  Sparkles,
  CheckCircle2,
  PlusCircle,
  TrendingUp,
  Sliders,
  AlertTriangle,
} from 'lucide-react';
import { studentAPI } from '../services/api';
import { BRANCH_CURRICULUM } from '../data/curriculum';

const BRANCHES = ['CSE', 'IT', 'ECE', 'EEE', 'MECH'];
const TIERS = ['Tier-1 Product', 'Tier-2 Service', 'Core'];

function ReadinessGauge({ score, status, eligible = true }) {
  const radius = 58;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score || 0));
  const offset = circumference - (clamped / 100) * circumference;

  const strokeColor =
    !eligible || clamped < 35
      ? '#f43f5e'
      : clamped >= 75
      ? '#10b981'
      : clamped >= 50
      ? '#6366f1'
      : '#f59e0b';

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative w-36 h-36">
        <svg className="w-full h-full -rotate-90" viewBox="0 0 140 140">
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth="12"
            className="text-slate-100 dark:text-slate-800"
          />
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-500 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-extrabold text-slate-900 dark:text-white">
            {clamped.toFixed(1)}%
          </span>
          <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Readiness
          </span>
        </div>
      </div>
      <span
        className={`mt-2 px-3 py-1 rounded-full text-xs font-semibold text-center ${
          !eligible || clamped < 35
            ? 'bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300'
            : clamped >= 75
            ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300'
            : clamped >= 50
            ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300'
            : 'bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300'
        }`}
      >
        {status}
      </span>
    </div>
  );
}

export default function StudentPredictor({ prefillProfile }) {
  const [profile, setProfile] = useState({
    cgpa: 7.8,
    backlogs: 0,
    internships: 1,
    projects: 3,
    coding_score: 72,
    branch: 'CSE',
    target_tier: 'Tier-1 Product',
    skills: ['Data Structures', 'Operating Systems', 'DBMS', 'Python'],
  });

  useEffect(() => {
    if (!prefillProfile) return;
    const parsedSkills = prefillProfile.skills
      ? prefillProfile.skills.split(',').map((s) => s.trim()).filter(Boolean)
      : ['Python'];
    setSimulatedSkills([]);
    setProfile({
      cgpa: prefillProfile.cgpa ?? 7.8,
      backlogs: prefillProfile.active_backlogs ?? 0,
      internships: prefillProfile.internships_count ?? 1,
      projects: prefillProfile.projects_count ?? 2,
      coding_score: prefillProfile.coding_score ?? 70,
      branch: prefillProfile.branch || 'CSE',
      target_tier:
        prefillProfile.company_tier && prefillProfile.company_tier !== 'None'
          ? prefillProfile.company_tier
          : 'Tier-1 Product',
      skills: parsedSkills,
    });
  }, [prefillProfile]);

  // Track simulated skills toggled in What-If Simulator
  const [simulatedSkills, setSimulatedSkills] = useState([]);
  const [prediction, setPrediction] = useState(null);
  const [loading, setLoading] = useState(false);

  const effectiveSkills = Array.from(new Set([...profile.skills, ...simulatedSkills]));

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      setLoading(true);
      studentAPI
        .predict({ ...profile, skills: effectiveSkills })
        .then((res) => {
          if (active) setPrediction(res);
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, 180);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [
    profile.cgpa,
    profile.backlogs,
    profile.internships,
    profile.projects,
    profile.coding_score,
    profile.branch,
    profile.target_tier,
    profile.skills,
    simulatedSkills,
  ]);

  const toggleBaseSkill = (skill) => {
    setSimulatedSkills((prev) => prev.filter((s) => s !== skill));
    setProfile((p) => {
      const exists = p.skills.includes(skill);
      return {
        ...p,
        skills: exists ? p.skills.filter((s) => s !== skill) : [...p.skills, skill],
      };
    });
  };

  const toggleSimulatedSkill = (skill) => {
    setSimulatedSkills((prev) =>
      prev.includes(skill) ? prev.filter((s) => s !== skill) : [...prev, skill]
    );
  };

  const curriculum = BRANCH_CURRICULUM[profile.branch] || BRANCH_CURRICULUM.CSE;
  const isCoreBranch = ['ECE', 'EEE', 'MECH'].includes(profile.branch);

  const handleBranchChange = (nextBranch) => {
    const nextCurr = BRANCH_CURRICULUM[nextBranch] || BRANCH_CURRICULUM.CSE;
    const nextIsCore = ['ECE', 'EEE', 'MECH'].includes(nextBranch);
    setSimulatedSkills([]);
    setProfile((prev) => {
      const hasNewCore = prev.skills.some((sk) => nextCurr.coreSkills.includes(sk));
      const nextSkills =
        prev.skills.length === 0 || hasNewCore
          ? prev.skills
          : [...nextCurr.coreSkills.slice(0, 3), nextCurr.secondarySkills[0]];
      const nextTier =
        nextIsCore && prev.target_tier === 'Tier-1 Product'
          ? 'Core'
          : !nextIsCore && prev.target_tier === 'Core'
          ? 'Tier-1 Product'
          : prev.target_tier;
      return {
        ...prev,
        branch: nextBranch,
        target_tier: nextTier,
        skills: nextSkills,
      };
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2.5">
          <BrainCircuit className="w-6 h-6 text-indigo-600 dark:text-indigo-400" />
          Student Placement Predictor & "What-If" Simulator
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Adjust your B.Tech branch profile, primary core subjects, secondary software skills, and simulate placement readiness and expected CTC.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Interactive Profile Form */}
        <div className="lg:col-span-5 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 p-6 shadow-sm space-y-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Sliders className="w-4 h-4 text-indigo-600" />
              B.Tech Academic & Skill Profile
            </div>
            <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
              {curriculum.label}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">
                Branch
              </label>
              <select
                value={profile.branch}
                onChange={(e) => handleBranchChange(e.target.value)}
                className="w-full px-3 py-2 rounded-xl text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
              >
                {BRANCHES.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">
                Target Company Tier
              </label>
              <select
                value={profile.target_tier}
                onChange={(e) => setProfile({ ...profile, target_tier: e.target.value })}
                className="w-full px-3 py-2 rounded-xl text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
              >
                {TIERS.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Sliders */}
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span>CGPA</span>
                <span className="text-indigo-600 dark:text-indigo-400">{profile.cgpa.toFixed(2)} / 10.0</span>
              </div>
              <input
                type="range"
                min="4.5"
                max="10.0"
                step="0.05"
                value={profile.cgpa}
                onChange={(e) => setProfile({ ...profile, cgpa: parseFloat(e.target.value) })}
                className="w-full accent-indigo-600"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span>{isCoreBranch ? 'Technical & Coding Assessment Score' : 'Coding Assessment Score'}</span>
                <span className="text-indigo-600 dark:text-indigo-400">{profile.coding_score} / 100</span>
              </div>
              <input
                type="range"
                min="10"
                max="100"
                step="1"
                value={profile.coding_score}
                onChange={(e) => setProfile({ ...profile, coding_score: parseInt(e.target.value, 10) })}
                className="w-full accent-indigo-600"
              />
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <div className="flex justify-between items-center text-xs font-semibold mb-1">
                  <span>Internships</span>
                  <input
                    type="number"
                    min="0"
                    max="30"
                    value={profile.internships}
                    onChange={(e) => {
                      const val = Math.max(0, Math.min(30, parseInt(e.target.value || '0', 10)));
                      setProfile({ ...profile, internships: Number.isNaN(val) ? 0 : val });
                    }}
                    className="w-12 text-right px-1.5 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-indigo-600 dark:text-indigo-400 border border-slate-200 dark:border-slate-700"
                  />
                </div>
                <input
                  type="range"
                  min="0"
                  max="30"
                  step="1"
                  value={profile.internships}
                  onChange={(e) => setProfile({ ...profile, internships: parseInt(e.target.value, 10) })}
                  className="w-full accent-indigo-600"
                />
                <div className="flex justify-between text-[10px] text-slate-400">
                  <span>0</span>
                  <span>30</span>
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center text-xs font-semibold mb-1">
                  <span>Projects</span>
                  <input
                    type="number"
                    min="0"
                    max="30"
                    value={profile.projects}
                    onChange={(e) => {
                      const val = Math.max(0, Math.min(30, parseInt(e.target.value || '0', 10)));
                      setProfile({ ...profile, projects: Number.isNaN(val) ? 0 : val });
                    }}
                    className="w-12 text-right px-1.5 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-indigo-600 dark:text-indigo-400 border border-slate-200 dark:border-slate-700"
                  />
                </div>
                <input
                  type="range"
                  min="0"
                  max="30"
                  step="1"
                  value={profile.projects}
                  onChange={(e) => setProfile({ ...profile, projects: parseInt(e.target.value, 10) })}
                  className="w-full accent-indigo-600"
                />
                <div className="flex justify-between text-[10px] text-slate-400">
                  <span>0</span>
                  <span>30</span>
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center text-xs font-semibold mb-1">
                  <span>Backlogs</span>
                  <input
                    type="number"
                    min="0"
                    max="30"
                    value={profile.backlogs}
                    onChange={(e) => {
                      const val = Math.max(0, Math.min(30, parseInt(e.target.value || '0', 10)));
                      setProfile({ ...profile, backlogs: Number.isNaN(val) ? 0 : val });
                    }}
                    className="w-12 text-right px-1.5 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-rose-600 dark:text-rose-400 border border-slate-200 dark:border-slate-700"
                  />
                </div>
                <input
                  type="range"
                  min="0"
                  max="30"
                  step="1"
                  value={profile.backlogs}
                  onChange={(e) => setProfile({ ...profile, backlogs: parseInt(e.target.value, 10) })}
                  className="w-full accent-rose-600"
                />
                <div className="flex justify-between text-[10px] text-slate-400">
                  <span>0</span>
                  <span>30</span>
                </div>
              </div>
            </div>
          </div>

          {/* Multi-select Skill Tags: Primary Core Subjects + Secondary Software Skills */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                Skills & Branch Subjects ({profile.skills.length} selected)
              </div>
              <div className="flex items-center gap-2 text-[11px]">
                <button
                  type="button"
                  onClick={() => {
                    setSimulatedSkills([]);
                    setProfile((p) => ({
                      ...p,
                      skills: [...curriculum.coreSkills.slice(0, 4), curriculum.secondarySkills[0]],
                    }));
                  }}
                  className="font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                >
                  Load {profile.branch} Core
                </button>
                <span className="text-slate-300 dark:text-slate-700">|</span>
                <button
                  type="button"
                  onClick={() => {
                    setSimulatedSkills([]);
                    setProfile((p) => ({ ...p, skills: [] }));
                  }}
                  className="font-semibold text-slate-500 hover:text-rose-600"
                >
                  Clear
                </button>
              </div>
            </div>

            <div>
              <div className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 mb-1.5">
                Primary {profile.branch} Core Subjects & Skills
              </div>
              <div className="flex flex-wrap gap-1.5">
                {curriculum.coreSkills.map((skill) => {
                  const selected = profile.skills.includes(skill);
                  return (
                    <button
                      key={skill}
                      type="button"
                      onClick={() => toggleBaseSkill(skill)}
                      className={`px-2.5 py-1.5 rounded-xl text-xs font-medium border transition ${
                        selected
                          ? 'bg-indigo-600 text-white border-indigo-600 shadow-sm'
                          : 'bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:border-indigo-400'
                      }`}
                    >
                      {skill}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <div className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 mb-1.5">
                {isCoreBranch ? 'Secondary Software Languages & Tools' : 'Frameworks, Cloud & Tools'}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {curriculum.secondarySkills.map((skill) => {
                  const selected = profile.skills.includes(skill);
                  return (
                    <button
                      key={skill}
                      type="button"
                      onClick={() => toggleBaseSkill(skill)}
                      className={`px-2.5 py-1.5 rounded-xl text-xs font-medium border transition ${
                        selected
                          ? 'bg-emerald-600 text-white border-emerald-600 shadow-sm'
                          : 'bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:border-emerald-400'
                      }`}
                    >
                      {skill}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        {/* Right: Predictions, Live What-If Simulator & Explainability */}
        <div className="lg:col-span-7 space-y-5">
          {/* Top Prediction Summary Card */}
          <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 p-6 shadow-sm space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
              <ReadinessGauge
                score={prediction?.placement_probability ?? 0}
                status={loading ? 'Calculating...' : prediction?.predicted_status ?? 'Ready'}
                eligible={prediction?.eligible ?? true}
              />

              <div className="md:col-span-2 grid grid-cols-2 gap-4">
                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-100 dark:border-slate-700/60">
                  <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
                    Estimated CTC ({profile.target_tier})
                  </div>
                  <div className="text-2xl font-bold text-slate-900 dark:text-white mt-1">
                    {!prediction
                      ? '—'
                      : prediction.predicted_ctc_lpa > 0
                      ? `${prediction.predicted_ctc_lpa} LPA`
                      : '0.00 LPA'}
                  </div>
                  <div className={`text-xs mt-1 ${prediction?.predicted_ctc_lpa > 0 ? 'text-indigo-600 dark:text-indigo-400' : 'text-rose-600 dark:text-rose-400'}`}>
                    {!prediction
                      ? '—'
                      : prediction.predicted_ctc_lpa > 0
                      ? `Range: ${prediction.predicted_ctc_range[0]} – ${prediction.predicted_ctc_range[1]} LPA`
                      : prediction.eligible === false
                      ? 'Not eligible for placement offers'
                      : 'Readiness too low for an offer'}
                  </div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/70 border border-slate-100 dark:border-slate-700/60">
                  <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
                    Tier Skill Match
                  </div>
                  <div className="text-2xl font-bold text-slate-900 dark:text-white mt-1">
                    {prediction ? `${prediction.skill_match_pct}%` : '—'}
                  </div>
                  <div className="text-xs text-emerald-600 dark:text-emerald-400 mt-1">
                    vs. {profile.target_tier} alumni
                  </div>
                </div>

                <div className="col-span-2 flex flex-wrap items-center gap-1.5 text-xs">
                  <span className="font-semibold text-slate-600 dark:text-slate-300 mr-1">
                    Matched Key Skills:
                  </span>
                  {prediction?.matched_skills?.length ? (
                    prediction.matched_skills.map((s) => (
                      <span
                        key={s}
                        className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 font-medium"
                      >
                        <CheckCircle2 className="w-3 h-3" /> {s}
                      </span>
                    ))
                  ) : (
                    <span className="text-slate-400">Add target-tier skills below to boost match</span>
                  )}
                </div>
              </div>
            </div>

            {prediction?.eligibility_reasons?.length > 0 && (
              <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/80 text-rose-700 dark:text-rose-300 text-xs space-y-1">
                <div className="font-bold flex items-center gap-1.5">
                  <AlertTriangle className="w-4 h-4 shrink-0" />
                  Eligibility & Readiness Gaps
                </div>
                <ul className="list-disc list-inside space-y-0.5">
                  {prediction.eligibility_reasons.map((reason, idx) => (
                    <li key={idx}>{reason}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Live What-If Simulator */}
          <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 p-6 shadow-sm">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-amber-500" />
                  Live "What-If" Skill Gap Simulator
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Toggle recommended missing skills ON/OFF to see your ML probability & CTC update live.
                </p>
              </div>
              {simulatedSkills.length > 0 && (
                <button
                  onClick={() => setSimulatedSkills([])}
                  className="text-xs font-semibold text-indigo-600 hover:underline"
                >
                  Clear Simulated ({simulatedSkills.length})
                </button>
              )}
            </div>

            {simulatedSkills.length > 0 && (
              <div className="mb-3 flex flex-wrap gap-2">
                {simulatedSkills.map((sk) => (
                  <button
                    key={sk}
                    onClick={() => toggleSimulatedSkill(sk)}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-semibold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-700"
                  >
                    ✓ Simulating: {sk} (Click to remove)
                  </button>
                ))}
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {prediction?.missing_recommended_skills?.map((item) => (
                <button
                  key={item.skill}
                  type="button"
                  onClick={() => toggleSimulatedSkill(item.skill)}
                  className="flex items-center justify-between p-3.5 rounded-xl border border-slate-200 dark:border-slate-700/80 bg-slate-50/70 dark:bg-slate-800/50 hover:border-indigo-500 transition text-left group"
                >
                  <div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-1.5">
                      <PlusCircle className="w-4 h-4 text-indigo-500 group-hover:scale-110 transition" />
                      {item.skill}
                    </div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                      Held by {item.frequency_pct}% of {profile.target_tier} hires
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs font-bold text-emerald-600 dark:text-emerald-400">
                      +{item.simulated_probability_boost}% Prob
                    </div>
                    <div className="text-[11px] font-medium text-indigo-600 dark:text-indigo-400">
                      +{item.simulated_ctc_boost} LPA
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Feature Importance Explanations */}
          <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 p-6 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2 mb-4">
              <TrendingUp className="w-4 h-4 text-indigo-600" />
              ML Feature-Importance Explanations
            </h3>
            <div className="space-y-3">
              {prediction?.feature_importances?.map((f) => (
                <div key={f.feature}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="font-semibold text-slate-700 dark:text-slate-300">
                      {f.feature} <span className="text-slate-400 font-normal">({f.value})</span>
                    </span>
                    <span className="font-bold text-indigo-600 dark:text-indigo-400">
                      {f.importance}% weight
                    </span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 transition-all duration-500"
                      style={{ width: `${Math.min(100, f.importance * 2.2)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

