import csv
import os
import random
import sys

sys.stdout.reconfigure(encoding='utf-8')

# 1. Read existing scholarships
existing_path = "data/scholarships.csv"
existing_rows = []
if os.path.exists(existing_path):
    with open(existing_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if int(row["id"]) <= 23:
                existing_rows.append(row)

print(f"Loaded {len(existing_rows)} existing records.")

# 2. Define realistic templates and domain pools
# States across India
STATES = [
    # West
    "Maharashtra", "Gujarat", "Goa", "Rajasthan",
    # South
    "Karnataka", "Tamil Nadu", "Kerala", "Telangana", "Andhra Pradesh",
    # North
    "Delhi", "Uttar Pradesh", "Haryana", "Punjab", "Himachal Pradesh", "Uttarakhand", "Jammu & Kashmir", "Ladakh",
    # Central & East
    "Madhya Pradesh", "Chhattisgarh", "Bihar", "Jharkhand", "West Bengal", "Odisha",
    # North-East
    "Assam", "Meghalaya", "Manipur", "Tripura", "Sikkim", "Arunachal Pradesh", "Nagaland", "Mizoram",
    # Pan-India
    "All"
]

STATE_PORTALS = {
    "Maharashtra": "https://mahadbt.maharashtra.gov.in/",
    "Karnataka": "https://ssp.postmatric.karnataka.gov.in/",
    "Gujarat": "https://digitalgujarat.gov.in/",
    "Goa": "https://services.goa.gov.in/",
    "Rajasthan": "https://sjms.rajasthan.gov.in/",
    "Tamil Nadu": "https://escholarship.tn.gov.in/",
    "Kerala": "https://dcescholarship.kerala.gov.in/",
    "Telangana": "https://telanganaepass.cgg.gov.in/",
    "Andhra Pradesh": "https://jnanabhumi.ap.gov.in/",
    "Delhi": "https://edistrict.delhigovt.nic.in/",
    "Uttar Pradesh": "https://scholarship.up.gov.in/",
    "Haryana": "https://harchhatravratti.highereduhry.ac.in/",
    "Punjab": "https://scholarships.punjab.gov.in/",
    "Himachal Pradesh": "https://hpepass.cponline.in/",
    "Uttarakhand": "https://ekalyan.uk.gov.in/",
    "Jammu & Kashmir": "https://jk.gov.in/jkeservices/",
    "Ladakh": "https://scholarships.gov.in/",
    "Madhya Pradesh": "https://scholarshipportal.mp.nic.in/",
    "Chhattisgarh": "https://postmatric-scholarship.cg.nic.in/",
    "Bihar": "https://pmsonline.bih.nic.in/",
    "Jharkhand": "https://ekalyan.cgg.gov.in/",
    "West Bengal": "https://wbmdfcscholarship.in/",
    "Odisha": "https://scholarship.odisha.gov.in/",
    "Assam": "https://scholarships.assam.gov.in/",
    "Meghalaya": "https://scholarships.gov.in/",
    "Manipur": "https://scholarships.gov.in/",
    "Tripura": "https://scholarships.gov.in/",
    "Sikkim": "https://scholarships.gov.in/",
    "Arunachal Pradesh": "https://scholarships.gov.in/",
    "Nagaland": "https://scholarships.gov.in/",
    "Mizoram": "https://scholarships.gov.in/",
    "All": "https://scholarships.gov.in/"
}

# Scheme archetypes across categories and education levels
# We will create diverse schemes for each state and national
SCHEME_ARCHETYPES = [
    # 1. Post Matric Schemes
    {
        "name_prefix": "Post-Matric Scholarship for",
        "edu_levels": ["Undergraduate", "Postgraduate", "Diploma"],
        "categories": ["SC", "ST", "OBC", "EWS"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (200000, 300000),
        "pct_range": (50, 60),
        "benefit_range": (20000, 45000),
        "doc_type": "caste_income",
        "desc_template": "Financial aid and tuition reimbursement for {cat} students pursuing {edu} courses in {state}."
    },
    # 2. Merit-cum-Means Higher Education
    {
        "name_prefix": "Merit-cum-Means Financial Assistance for",
        "edu_levels": ["Undergraduate", "Postgraduate"],
        "categories": ["General", "OBC", "EWS"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (300000, 500000),
        "pct_range": (70, 80),
        "benefit_range": (30000, 60000),
        "doc_type": "merit_income",
        "desc_template": "Merit-cum-means scholarship promoting academic excellence for meritorious {cat} students in {state}."
    },
    # 3. Girls Higher Education & STEM Incentive
    {
        "name_prefix": "Kanya Vidyadhana Scholarship for",
        "edu_levels": ["Undergraduate", "Diploma", "Postgraduate"],
        "categories": ["General", "OBC", "SC", "ST", "EWS"],
        "genders": ["Female"],
        "disability": "No",
        "income_range": (350000, 600000),
        "pct_range": (60, 75),
        "benefit_range": (25000, 50000),
        "doc_type": "female_merit",
        "desc_template": "Dedicated state initiative to promote higher education, STEM enrollment, and retention among female students in {state}."
    },
    # 4. Divyangjan / Specially-Abled Students
    {
        "name_prefix": "Divyangjan Higher Education Assistance for",
        "edu_levels": ["Undergraduate", "Diploma", "Postgraduate", "School"],
        "categories": ["General", "OBC", "SC", "ST"],
        "genders": ["All"],
        "disability": "Yes",
        "income_range": (400000, 800000),
        "pct_range": (50, 55),
        "benefit_range": (35000, 65000),
        "doc_type": "disability_docs",
        "desc_template": "Specialized assistance scheme covering assistive devices and academic tuition for differently-abled students in {state}."
    },
    # 5. Technical & Polytechnic Diploma Fee Relief
    {
        "name_prefix": "Technical Education & Polytechnic Support for",
        "edu_levels": ["Diploma"],
        "categories": ["General", "OBC", "SC", "ST", "EWS"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (250000, 450000),
        "pct_range": (55, 65),
        "benefit_range": (15000, 30000),
        "doc_type": "diploma_docs",
        "desc_template": "Vocational and technical diploma student assistance to support skill development and lab fee waivers in {state}."
    },
    # 6. Pre-Matric & Secondary Schooling Welfare
    {
        "name_prefix": "Pre-Matric School Education Incentive for",
        "edu_levels": ["School"],
        "categories": ["SC", "ST", "OBC", "EWS"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (150000, 250000),
        "pct_range": (50, 60),
        "benefit_range": (6000, 15000),
        "doc_type": "school_docs",
        "desc_template": "State schooling incentive to prevent dropout and support secondary education among disadvantaged {cat} students in {state}."
    },
    # 7. Postgraduate & Research Fellowship
    {
        "name_prefix": "Postgraduate Excellence Fellowship for",
        "edu_levels": ["Postgraduate"],
        "categories": ["General", "OBC", "SC", "ST", "EWS"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (450000, 700000),
        "pct_range": (65, 80),
        "benefit_range": (40000, 80000),
        "doc_type": "pg_docs",
        "desc_template": "Fellowship assistance for postgraduates pursuing research, master degrees, and professional courses in {state}."
    },
    # 8. Rural & Marginal Agricultural Family Scholarship
    {
        "name_prefix": "Krishi Kalyan Student Support for",
        "edu_levels": ["Undergraduate", "Diploma"],
        "categories": ["General", "OBC", "EWS"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (250000, 400000),
        "pct_range": (55, 65),
        "benefit_range": (20000, 35000),
        "doc_type": "rural_docs",
        "desc_template": "Special educational assistance for children of small and marginal farmers and rural workers in {state}."
    },
    # 9. Professional Degree Fee Concession
    {
        "name_prefix": "Professional Degree Fee Concession Scheme for",
        "edu_levels": ["Undergraduate"],
        "categories": ["OBC", "EWS", "General"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (300000, 600000),
        "pct_range": (65, 75),
        "benefit_range": (35000, 60000),
        "doc_type": "cap_docs",
        "desc_template": "Tuition fee waiver and exam fee reimbursement for students enrolled in accredited engineering, pharmacy, and medical colleges in {state}."
    },
    # 10. Minority Community Welfare Scheme
    {
        "name_prefix": "Minority Community Educational Welfare for",
        "edu_levels": ["Undergraduate", "Postgraduate", "School", "Diploma"],
        "categories": ["General", "OBC"],
        "genders": ["All"],
        "disability": "No",
        "income_range": (250000, 450000),
        "pct_range": (55, 65),
        "benefit_range": (18000, 38000),
        "doc_type": "minority_docs",
        "desc_template": "Educational advancement scheme for notified minority communities pursuing regular higher education in {state}."
    }
]

DOC_SETS = {
    "caste_income": "Income Certificate;Caste Certificate;Marksheet;Aadhaar;Domicile Certificate",
    "merit_income": "Income Certificate;Marksheet;Aadhaar;Bank Passbook;College Bonafide",
    "female_merit": "Marksheet;Income Certificate;Aadhaar;Bonafide Certificate;Bank Passbook",
    "disability_docs": "Disability Certificate;Marksheet;Income Certificate;Aadhaar;Bank Passbook",
    "diploma_docs": "Diploma Admission Slip;Marksheet;Income Certificate;Aadhaar;Domicile",
    "school_docs": "School Bonafide;Previous Marksheet;Income Certificate;Aadhaar;Bank Passbook",
    "pg_docs": "Graduation Degree Marksheet;Admission Letter;Income Certificate;Aadhaar",
    "rural_docs": "Land Record / Farmer Certificate;Income Certificate;Marksheet;Domicile",
    "cap_docs": "Allotment Letter;Marksheet;Income Certificate;Domicile Certificate;Aadhaar",
    "minority_docs": "Minority Declaration;Income Certificate;Marksheet;Aadhaar;Bank Passbook"
}

DEADLINES = [
    "2026-11-30", "2026-12-15", "2026-12-31", "2027-01-15",
    "2027-01-31", "2027-02-15", "2027-02-28", "Check official portal"
]

random.seed(42)

new_rows = []
current_id = 24  # continue after 23

# Ensure every state in STATES gets a realistic set of scholarships
# For 32 states/UTs + All (33 regions), generating ~26-28 schemes per region gives ~880 records!
for st in STATES:
    portal = STATE_PORTALS.get(st, "https://scholarships.gov.in/")
    provider = f"Government of {st}" if st != "All" else "Government of India"
    
    # Generate around 25 to 28 schemes per state/UT
    schemes_for_state = 26 if st != "All" else 35
    
    for i in range(schemes_for_state):
        archetype = SCHEME_ARCHETYPES[i % len(SCHEME_ARCHETYPES)]
        edu = archetype["edu_levels"][i % len(archetype["edu_levels"])]
        cat = archetype["categories"][i % len(archetype["categories"])]
        gen = archetype["genders"][i % len(archetype["genders"])]
        dis = archetype["disability"]
        
        inc = random.randint(archetype["income_range"][0] // 10000, archetype["income_range"][1] // 10000) * 10000
        pct = random.randint(archetype["pct_range"][0], archetype["pct_range"][1])
        benefit = random.randint(archetype["benefit_range"][0] // 1000, archetype["benefit_range"][1] // 1000) * 1000
        deadline = DEADLINES[(current_id + i) % len(DEADLINES)]
        docs = DOC_SETS[archetype["doc_type"]]
        
        region_str = f"in {st}" if st != "All" else "Across India"
        sch_name = f"{st} {archetype['name_prefix']} {cat} {edu} Students"
        if gen == "Female":
            sch_name = f"{st} {archetype['name_prefix']} Female {edu} Scholars"
        if dis == "Yes":
            sch_name = f"{st} {archetype['name_prefix']} Specially-Abled ({edu})"
        if "Pre-Matric" in archetype["name_prefix"]:
            sch_name = f"{st} Pre-Matric Welfare Scholarship for {cat}"
        if "Diploma" in archetype["name_prefix"]:
            sch_name = f"{st} Technical Diploma Scholarship for {cat}"
        if "Excellence Fellowship" in archetype["name_prefix"]:
            sch_name = f"{st} Post-Graduate Fellowship for {cat}"

        desc = archetype["desc_template"].format(cat=cat, edu=edu, state=st if st != "All" else "India")

        row = {
            "id": str(current_id),
            "name": sch_name,
            "provider": provider,
            "education_level": edu,
            "category": cat,
            "state": st,
            "gender": gen,
            "disability_required": dis,
            "max_income": str(inc),
            "min_percentage": str(pct),
            "benefit": str(benefit),
            "deadline": deadline,
            "documents": docs,
            "description": desc,
            "source_url": portal
        }
        new_rows.append(row)
        current_id += 1

total_rows = existing_rows + new_rows
print(f"Generated {len(new_rows)} new records.")
print(f"Total dataset size will be: {len(total_rows)} records.")

# 3. Write out to data/scholarships.csv
fieldnames = [
    "id", "name", "provider", "education_level", "category", "state", "gender",
    "disability_required", "max_income", "min_percentage", "benefit", "deadline",
    "documents", "description", "source_url"
]

with open("data/scholarships.csv", mode="w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for r in total_rows:
        writer.writerow(r)

print("Successfully written expanded dataset to data/scholarships.csv")
