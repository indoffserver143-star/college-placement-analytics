export const BRANCH_CURRICULUM = {
  CSE: {
    label: 'Computer Science & Engineering',
    coreSkills: [
      'Data Structures',
      'Operating Systems',
      'DBMS',
      'Computer Networks',
      'System Design',
      'Python',
      'Java',
      'C++',
    ],
    secondarySkills: [
      'SQL',
      'React',
      'Node.js',
      'AWS',
      'Docker',
      'Machine Learning',
      'Power BI',
    ],
  },
  IT: {
    label: 'Information Technology',
    coreSkills: [
      'Data Structures',
      'DBMS',
      'Operating Systems',
      'Computer Networks',
      'SQL',
      'Python',
      'Java',
      'System Design',
    ],
    secondarySkills: [
      'C++',
      'React',
      'Node.js',
      'AWS',
      'Docker',
      'Machine Learning',
      'Power BI',
    ],
  },
  ECE: {
    label: 'Electronics & Communication Engineering',
    coreSkills: [
      'VLSI Design',
      'Embedded Systems',
      'Digital Electronics',
      'Analog Circuits',
      'Microcontrollers',
      'Signal Processing',
      'Verilog / VHDL',
      'Communication Systems',
    ],
    secondarySkills: ['C', 'C++', 'Python', 'MATLAB', 'SQL', 'Data Structures'],
  },
  EEE: {
    label: 'Electrical & Electronics Engineering',
    coreSkills: [
      'Power Systems',
      'Electrical Machines',
      'Power Electronics',
      'Control Systems',
      'PLC & SCADA',
      'Circuit Analysis',
      'Switchgear & Protection',
      'Embedded Systems',
    ],
    secondarySkills: ['MATLAB', 'AutoCAD', 'C', 'Python', 'SQL', 'Power BI'],
  },
  MECH: {
    label: 'Mechanical Engineering',
    coreSkills: [
      'Thermodynamics',
      'Fluid Mechanics',
      'Strength of Materials',
      'CAD / SolidWorks',
      'ANSYS / FEA',
      'Manufacturing Processes',
      'Machine Design',
      'Heat Transfer',
    ],
    secondarySkills: ['AutoCAD', 'MATLAB', 'Python', 'SQL', 'Power BI', 'C++'],
  },
};

export const ALL_SKILLS = Array.from(
  new Set(
    Object.values(BRANCH_CURRICULUM).flatMap((b) => [
      ...b.coreSkills,
      ...b.secondarySkills,
    ])
  )
);

