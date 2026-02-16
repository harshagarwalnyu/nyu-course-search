
"""
Mappings for NYU Schools and Subject Areas.
"""

# School mappings to friendly consolidated names
SCHOOL_MAP_CONSOLIDATED = {
    # Arts & Science
    "UA": "College of Arts & Science (CAS)",
    "CAS": "College of Arts & Science (CAS)",
    "NA": "College of Arts & Science (CAS)",  # Science Explorations
    "GA": "Graduate School of Arts & Science (GSAS)",
    "GSAS": "Graduate School of Arts & Science (GSAS)",
    "GC": "Graduate School of Arts & Science (GSAS)",
    
    # Engineering
    "UY": "Tandon School of Engineering (SOE)",
    "GY": "Tandon School of Engineering (SOE)",
    "TCHL": "Tandon School of Engineering (SOE)",
    "TANDON": "Tandon School of Engineering (SOE)",
    "NY": "Tandon School of Engineering (SOE)",  # SPARC
    "UZ": "Tandon School of Engineering (SOE)",
    "EG": "Tandon School of Engineering (SOE)",
    
    # Business
    "UB": "Stern School of Business",
    "GB": "Stern School of Business",
    "BPEP": "Stern School of Business",
    "STERN": "Stern School of Business",
    
    # Education & Human Development
    "UE": "Steinhardt School",
    "GE": "Steinhardt School",
    "ED": "Steinhardt School",
    "STEINHARDT": "Steinhardt School",
    "NE": "Steinhardt School", 
    "OT": "Steinhardt School",
    
    # Professional Studies
    "US": "School of Professional Studies (SPS)",
    "GS": "School of Professional Studies (SPS)",
    "SP": "School of Professional Studies (SPS)",
    "SCPS": "School of Professional Studies (SPS)",
    "SPS": "School of Professional Studies (SPS)",
    "ND": "School of Professional Studies (SPS)",
    "UC": "School of Professional Studies (SPS)",
    
    # Arts
    "TS": "Tisch School of the Arts",
    "TSOA": "Tisch School of the Arts",
    "GT": "Tisch School of the Arts",
    "UT": "Tisch School of the Arts",
    
    # Health, Nursing, & Dentistry
    "NP": "Rory Meyers College of Nursing",
    "GN": "Rory Meyers College of Nursing",
    "MEYERS": "Rory Meyers College of Nursing",
    "UN": "Rory Meyers College of Nursing",
    "NZ": "Rory Meyers College of Nursing",
    "UD": "College of Dentistry",
    "DN": "College of Dentistry",
    "DEN": "College of Dentistry",
    "MD": "School of Medicine",
    "MED": "School of Medicine",
    "ML": "School of Medicine",
    
    # Social Work & Public Service
    "SSW": "Silver School of Social Work",
    "SW": "Silver School of Social Work",
    "SSSW": "Silver School of Social Work",
    "GSSW": "Silver School of Social Work",
    "WAG": "Wagner Graduate School of Public Service",
    "GH": "School of Global Public Health (GPH)",
    "GPH": "School of Global Public Health (GPH)",
    "GU": "School of Global Public Health (GPH)",
    "GP": "School of Global Public Health (GPH)",
    
    # Specialized
    "LS": "Liberal Studies",
    "CS": "Liberal Studies",
    "UF": "Liberal Studies",
    "NI": "Gallatin School",
    "GG": "Gallatin School",
    "ID": "Gallatin School",
    "GAL": "Gallatin School",
    "UG": "Gallatin School",
    "GX": "Gallatin School",
    "LW": "School of Law",
    "LAW": "School of Law",
    "NL": "School of Law",
    "CT": "Courant Institute of Mathematical Sciences",
    "CIMS": "Courant Institute of Mathematical Sciences",
    "AM": "Arthur L. Carter Journalism Institute",
    "IFA": "Institute of Fine Arts",
    "ISAW": "Institute for the Study of the Ancient World",
    "CUSP": "Center for Urban Science and Progress",
    
    # Global
    "EX": "NYU Global Programs",
    "GF": "NYU Global Programs",
    "UH": "NYU Abu Dhabi",
    "NYUAD": "NYU Abu Dhabi",
    "SHU": "NYU Shanghai",
    "NYUSH": "NYU Shanghai",
    
    # Other
    "OPSC": "Opportunity Programs",
}

SCHOOL_ABBREVIATIONS: dict[str, list[str]] = {}
for code, name in SCHOOL_MAP_CONSOLIDATED.items():
    if name not in SCHOOL_ABBREVIATIONS:
        SCHOOL_ABBREVIATIONS[name] = []
    SCHOOL_ABBREVIATIONS[name].append(code)


# Detailed Subject Mapping
DETAILED_SUBJECT_MAP = {
    "Computer Science & Engineering": [
        "CSCI", "CS", "CS-UY", "CS-GY", "CENG", "TCHL", "TECH", 
        "CUSP", "IDM", "COMP", "CP", "CAM", "CSCD", "CP-GY"
    ],
    "Data Science & AI": [
        "DS", "DS-GA", "DATS", "STAT", "APSTA", "AI", "ROB", "VIP", "MASY1", "MSMS"
    ],
    "Mathematics": [
        "MATH", "MATH-UA", "MATH-GA", "MA", "MA-UY", "MA-GY", "CT", "MAT", "MATH1", "MTHED"
    ],
    "Science, Technology & Society": [
        "STS", "STS-UY", "ENVST", "CSTS", "SUSCI", "SCIB", "SCIEN", "STSCI", "ASP", "ASPP", "ENVR"
    ],
    "Accounting": [
        "ACCT", "ACTG"
    ],
    "Finance": [
        "FIN", "FINC", "COR1-GB.23", "BPEP", "FINH", "FINA2", "REFI2"
    ],
    "Management & Business": [
        "MGMT", "MKTG", "OBMG", "SOIM", "BUSF", "BSPA", "MULT", "COR1", "COR2",
        "UB", "GB", "BTE", "BTEP", "BUSN1", "EXEC", "DBIN", "CONM1", "OPMG",
        "REAL1", "RE", "REBS", "REBS1", "HOU", "MCOM", "NOCR", "SHBI", "XBA1", "XFN1", "XGF1",
        "MSFP1", "MSPM1", "MSEM1", "TCHS1", "TCHT1", "TCSB1", "TCSM1", "TCTM1", "TRAN1", "PUBB1", "PRCC1",
        "CONS", "BUSOR", "INTA", "MULT2", "RESB2", "MKAN1", "BT", "BMIN", "RECL2", "MG", "MN", "HRCM", "MAINT"
    ],
    "Economics": [
        "ECON", "ECO", "ECOC1", "ECON1", "ECI", "ECII"
    ],
    "Engineering (General & Civil)": [
        "CE", "CE-GY", "CE-UY", "CIV", "CBE", "TR", "TRAVL", "UGA", "EG", "IE", "ENGD", "ENGR"
    ],
    "Electrical & Computer Engineering": [
        "ECE", "EENG", "EE", "EL", "ELEC"
    ],
    "Mechanical & Aerospace Engineering": [
        "ME", "MAE", "ME-UY", "ME-GY", "AE"
    ],
    "Biomedical Engineering & Sciences": [
        "BE", "BME", "BM", "BIOMS", "BMSC", "EHSC", "ENV", "BMS"
    ],
    "Biology": [
        "BIOL", "BIO", "BI", "BIOS", "ANST", "CELLB", "SHBI"
    ],
    "Chemistry": [
        "CHEM", "CM", "CM-UY", "CM-GY"
    ],
    "Physics": [
        "PHYS", "PHY", "PH", "APHY", "PHP"
    ],
    "Psychology & Neural Science": [
        "PSYC", "PSYCH", "APSY", "NEUR", "NEURO", "CNS", "CPSY", "BEHSC", 
        "PSYC1", "PSYCN", "NEUSR", "NEURL", "CAMS", "CADT", "PMC"
    ],
    "Social Sciences & Area Studies": [
        "SOC", "SOCY1", "SOCS1", "ANTH", "ANTH1", "SOCI", "SOCS", "SOCSC",
        "AFRS", "AMST", "RELST", "NEST", "CLASS", "EURO", "IRISH", "LATC", 
        "HBRJD", "PEACE", "ISAW", "DHSS"
    ],
    "Political Science & IR": [
        "POL", "POLS", "POL-UA", "POL-GA", "IR", "INTR", "POLS1", "POLSC", "INTRL",
        "PS", "PUBPL"
    ],
    "History": [
        "HIST", "HIST-UA", "HIST-GA", "HI", "HSED", "HIST1", "HISTN"
    ],
    "English & Writing": [
        "ENG", "EN", "EN-UY", "CRWR", "EXPOS", "PWRT1", "LIT", "LITR1", "WRI", "WRITING",
        "WREX", "WRIT", "CRWRI", "ENGL", "ENSTU", "EXWR1", "WRTNG", "LITCW", "CWRG1", "DRLIT",
        "POET", "EAP", "ESL", "FWS", "EXLI"
    ],
    "Languages & Linguistics": [
        "FREN", "SPAN", "ITAL", "GERM", "CHIN", "JPAN", "KORE", "ARAB",
        "PORT", "RUSS", "HEBR", "GREEK", "LATN", "LING", "EAST", "MEIS", 
        "LITC", "LANED", "ARABL", "CHINL", "FRENL", "JAPNL", "SPANL",
        "RUSSN", "RLWD1", "COLIT", "FRE",
        "ARBC", "ASL", "GCHN", "SL" 
    ],
    "Philosophy": [
        "PHIL", "PHI", "PHIL2"
    ],
    "Art, Design & Media": [
        "ART", "ARTH", "ARTS", "DES", "DM", "DMA", "FILM", "CINE", "PHTI", 
        "MPAP", "MPAPA", "MPABE", "MPAVP", "MUSE", "THEA", "DRAM", "PERF", 
        "IMG", "IXD", "GAME", "GULL", "ICON", "ICINE", "IDM", "FILMM", 
        "FILV1", "FMTV", "IFMTV",
        "ARCS", "ARTCR", "ARTP", "ASPP", "DANC", "DWPG", "GAMES", "GMTW", "OART", 
        "GFMTV", "DFLM2", "COART", "ARTH1", "ARTS1", "ARTS2", "ARVA", "IPHTI", "THEAT", "ITHEA", 
        "PROD", "VRTP", "VISAR", "IMBX", "IMNY", "PCIX", "NDES2", "ARTED", "ARTMD",
        "DAAH", "DESG", "DFLM2", "MPABR", "MPADE", "MPAET", "MPAGC", "MPAIA", 
        "MPAJZ", "MPAMB", "MPAME", "MPAMT", "MPAPE", "MPAPS", "MPASS", "MPATC", 
        "MPAWW", "ADAV1", "DGCM1", "ARTT", "AMLT", "JOUR", "MCC", "MPADT", "COMM2", "ITPG"
    ],
    "Music & Performing Arts": [
        "MUS", "MUSIC", "MPA", "MPAM", "MPATE", "MPAVP", "MUED", "PERF", "DANCE"
    ],
    "Law & Legal Studies": [
        "LAW", "LW", "LWSOC", "LAWT", "LAWH", "LEGL"
    ],
    "Medicine & Health": [
        "MED", "MD", "NURS", "DENT", "PUBH", "GPH", "EPID", "BIOE", "HPM", 
        "SBS", "GHE", "POPH", "MHA", "HPAM", "NUR", "UD", "DN", "DHYG", 
        "DENT", "ORTHO", "PERIO", "PROS", "ENDO", "ORAL", "PATH", "RADS", 
        "SURG", "OBGYN", "PEDS", "PSYC",
        "CVSUR", "ERMED", "FOOD", "INTER", "NURSE", "NUTR", "OT", "OTOL", "PHED", 
        "RADON", "URO", "DERM", "OPHTH", "DHYG1", "DHYG2", "DHYG3", 
        "BAS01", "BAS06", "BASCI", "BEH03", "BEH05", "CLS03", "CLS06", "CLS07", "CLS08", 
        "CLS10", "CLS11", "CLSCI", "DGS06", "DGS07", "DGS10", "DGSCI", "ETH05", 
        "PCL03", "PCL08", "PCL11", "PRECL", "PROS", "HEAL1", "HMUM", "FRMED", "FMMED", 
        "ICINT", "INTD", "MEDI", "MS", "NEUSR", "OPHTH", "RADON", "URO",
        "ANES", "UGPH", "REHAB", "PHYED", "PT", "PUBHM", "PRCAR", "HSAD", "HUM", "MHUM", "FDNMD"
    ],
    "Education": [
        "EDUC", "TEA", "TCH", "EDPA", "EDST", "EDPLY", "CHDED", "BIL", 
        "SPE", "ENGED", "MATHED", "SCIED", "SOCED", "BILED", "TESOL",
        "ECED", "EDCT", "EDLED", "HPSE", "INTE", "SAHS", "SOED", "SPCED", 
        "WLGED", "GE", "EJST", "ENYC", "HUCC", "IUCD", "RESCH", "AECE2", "ASDG", "RSCH"
    ],
    "Public Service & Urban Studies": [
        "PADM", "URB", "UP", "PLAN", "HPAM", "PUBS", "NONCR", "WAG",
        "URBS", "URPL", "UPADM", "PDPSA", "NEST", "PHD", "PHDSW", "MSWAC", 
        "MSWEL", "MSWFD", "MSWPF", "UNDSW", "CAP", "LCST", "MSPP", "MTRO", "DSWSW"
    ],
    "Liberal Studies & Core": [
        "CORE", "CF", "GC", "GF", "GW", "GT", "GWA", "GWC", "GWM", "LS", "EXPOS", "WRCI", "WR",
        "ACA", "ACC", "ACE", "ACM", "ACS", "AELS", "AFGC", "AGT", "APR", "APRGS", "ASH", 
        "AW", "AWS", "CFI", "CTM", "CWE", "CWS", "DC", "EAGC", "FYSEM", "GCOM1", 
        "GLOB1", "GLSP1", "GSTM", "GWS", "IF", "IND", "JIRS", "LAGC", "LISCI", "MEGC", 
        "SASEM", "SCAI", "SCOI", "DEU", "CLI", "CELP2", "EXPR1", "FDGR1", "GSCC1", "HCAT1", 
        "HUMN1", "INST1", "ISMM1", "LAIN1", "LRMS1", "MEST1", "ORBC1", "PSIN1", "SCNC1", 
        "INTG1", "GSAS", "GA", "EX", "FIRST", "IDSEM", "PRACT",
        "CAGC", "CAT", "CCCF", "CCEA", "CCST", "CCSE", "CCSF", "CCEX", "CCOL", "COHRT", "COLU", "INDIV" 
    ],
    "Global & Interdisciplinary": [
        "GLBL", "NYU", "ADAV1", "AENR1", "SCA", "SCHOL", "ST", "STEP", "SPEC", "SRPP", "RWLD1", 
        "REMU", "OPSC", "NODEP", "NCRD", "IS", "IP", "IDIS", "IE", "GT", "GH", "GF", 
        "GHE", "GPH", "GU", "GP", "GY", "GW", "GWA", "GWC", "GWM", "GX", "HBRJD", "HEL", 
        "HERST", "HUMN", "IM", "INDEP", "INTM", "JAPN"
    ]
    # "Other" removed to prevent duplicates and enforce categorization
}
