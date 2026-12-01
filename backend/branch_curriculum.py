"""Real-life B.Tech branch subjects, primary core skills, secondary software skills, and 2026 recruiters."""

BRANCH_CURRICULUM = {
    "CSE": {
        "label": "Computer Science & Engineering",
        "core_skills": [
            "Data Structures",
            "Operating Systems",
            "DBMS",
            "Computer Networks",
            "System Design",
            "Python",
            "Java",
            "C++",
        ],
        "secondary_skills": [
            "SQL",
            "React",
            "Node.js",
            "AWS",
            "Docker",
            "Machine Learning",
            "Power BI",
        ],
    },
    "IT": {
        "label": "Information Technology",
        "core_skills": [
            "Data Structures",
            "DBMS",
            "Operating Systems",
            "Computer Networks",
            "SQL",
            "Python",
            "Java",
            "System Design",
        ],
        "secondary_skills": [
            "C++",
            "React",
            "Node.js",
            "AWS",
            "Docker",
            "Machine Learning",
            "Power BI",
        ],
    },
    "ECE": {
        "label": "Electronics & Communication Engineering",
        "core_skills": [
            "VLSI Design",
            "Embedded Systems",
            "Digital Electronics",
            "Analog Circuits",
            "Microcontrollers",
            "Signal Processing",
            "Verilog / VHDL",
            "Communication Systems",
        ],
        "secondary_skills": [
            "C",
            "C++",
            "Python",
            "MATLAB",
            "SQL",
            "Data Structures",
        ],
    },
    "EEE": {
        "label": "Electrical & Electronics Engineering",
        "core_skills": [
            "Power Systems",
            "Electrical Machines",
            "Power Electronics",
            "Control Systems",
            "PLC & SCADA",
            "Circuit Analysis",
            "Switchgear & Protection",
            "Embedded Systems",
        ],
        "secondary_skills": [
            "MATLAB",
            "AutoCAD",
            "C",
            "Python",
            "SQL",
            "Power BI",
        ],
    },
    "MECH": {
        "label": "Mechanical Engineering",
        "core_skills": [
            "Thermodynamics",
            "Fluid Mechanics",
            "Strength of Materials",
            "CAD / SolidWorks",
            "ANSYS / FEA",
            "Manufacturing Processes",
            "Machine Design",
            "Heat Transfer",
        ],
        "secondary_skills": [
            "AutoCAD",
            "MATLAB",
            "Python",
            "SQL",
            "Power BI",
            "C++",
        ],
    },
}

CORE_COMPANIES_BY_BRANCH = {
    "ECE": [
        ("Qualcomm", 16.0, 26.0),
        ("Texas Instruments", 18.0, 28.0),
        ("Intel", 15.0, 24.0),
        ("Bosch", 6.5, 13.0),
        ("Siemens", 7.0, 14.0),
    ],
    "EEE": [
        ("Siemens", 6.5, 13.5),
        ("ABB", 7.0, 13.0),
        ("Schneider Electric", 7.0, 13.0),
        ("Bosch", 6.0, 12.5),
        ("L&T", 5.8, 11.0),
    ],
    "MECH": [
        ("Tata Motors", 6.0, 11.5),
        ("Mahindra & Mahindra", 6.5, 12.0),
        ("L&T", 5.8, 11.0),
        ("Bosch", 6.0, 12.5),
        ("Caterpillar", 7.0, 13.5),
    ],
    "CSE": [
        ("Qualcomm", 16.0, 26.0),
        ("Bosch", 6.5, 13.0),
        ("Siemens", 7.0, 14.0),
    ],
    "IT": [
        ("Qualcomm", 16.0, 26.0),
        ("Bosch", 6.5, 13.0),
        ("Siemens", 7.0, 14.0),
    ],
}


def _build_all_skills() -> list[str]:
    seen = set()
    ordered = []
    for info in BRANCH_CURRICULUM.values():
        for sk in info["core_skills"] + info["secondary_skills"]:
            if sk not in seen:
                seen.add(sk)
                ordered.append(sk)
    return ordered


ALL_SKILLS = _build_all_skills()


def get_branch_core_skills(branch: str) -> list[str]:
    info = BRANCH_CURRICULUM.get(branch) or BRANCH_CURRICULUM["CSE"]
    return list(info["core_skills"])


def get_branch_secondary_skills(branch: str) -> list[str]:
    info = BRANCH_CURRICULUM.get(branch) or BRANCH_CURRICULUM["CSE"]
    return list(info["secondary_skills"])


def get_branch_all_skills(branch: str) -> list[str]:
    return get_branch_core_skills(branch) + get_branch_secondary_skills(branch)

