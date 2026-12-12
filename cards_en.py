# English (United States) cards, 2026-12-12.
# Same rule as the Korean site: quote the public source in complete units only, without changes.
#   ("src", "sec", "Heading text")   the heading line and everything under it,
#                                    up to the next heading of the same or higher level.
#   ("src", "lead", "Heading text")  the heading line and its text up to its first sub-heading
#                                    (used to leave out fill-in worksheets such as "I can have ___").
# build_en.py checks this and stops on any violation.
# Our own words: question title (q), audience label (who), questions for the care team (ask),
# and notes marked "Our note". Notes only point people to their care team or 911.
# The Korean pages are NOT translated: KDCA text is licensed "no derivatives".

NIDDK_ORG = "National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK)"
NIDDK_BASE = "https://www.niddk.nih.gov/health-information/kidney-disease/kidney-failure/"
NIDDK_LICENSE = {
    "url": "https://www.niddk.nih.gov/copyright",
    "status": "ok",   # checked 2026-12-12: "copyright free and can be freely downloaded and reproduced",
                      # acknowledge NIDDK; remove NIDDK/NIH logos from edited content; no endorsement,
                      # no specific medical advice, treatments, or referrals implied.
    "summary": "Reproduced without changes. NIDDK content is copyright free; NIDDK is acknowledged as the source.",
}
SOURCES = {
    "hd":     {"file": "sources/en/niddk_hd.txt", "title": "Hemodialysis", "url": NIDDK_BASE + "hemodialysis",
               "reviewed": "January 2018"},
    "pd":     {"file": "sources/en/niddk_pd.txt", "title": "Peritoneal Dialysis", "url": NIDDK_BASE + "peritoneal-dialysis",
               "reviewed": "January 2018"},
    "hdfood": {"file": "sources/en/niddk_hdfood.txt", "title": "Eating & Nutrition for Hemodialysis",
               "url": NIDDK_BASE + "hemodialysis/eating-nutrition", "reviewed": "September 2016"},
    "pdfood": {"file": "sources/en/niddk_pdfood.txt", "title": "Eating & Nutrition for Peritoneal Dialysis",
               "url": NIDDK_BASE + "peritoneal-dialysis/eating-nutrition", "reviewed": "August 2018"},
    "choose": {"file": "sources/en/niddk_choose.txt", "title": "Choosing a Treatment for Kidney Failure",
               "url": NIDDK_BASE + "choosing-treatment", "reviewed": "January 2018"},
}
for _v in SOURCES.values():
    _v["org"] = NIDDK_ORG
    _v["license"] = NIDDK_LICENSE
CHECKED = "2026-12-12"

TOPICS = [("warn", "Call your care team now"), ("food", "Food and fluids"), ("pd", "Peritoneal dialysis"),
          ("access", "Hemodialysis access"), ("life", "Living with dialysis")]
WHO = {"all": "Everyone on dialysis", "hd": "Hemodialysis", "pd": "Peritoneal dialysis",
       "hd_fg": "Hemodialysis: fistula or graft", "hd_fg_healed": "Hemodialysis: healed fistula or graft", "hd_k": "Hemodialysis, told to limit potassium", "pre": "Preparing for dialysis", "ckd": "Chronic kidney failure"}

ACCESS_NOTE = ("If your access is bleeding heavily or the bleeding will not stop, call 911 now. "
               "If the buzzing or vibration in your fistula or graft stops or becomes much weaker, call your dialysis center right away.")

# Held back after review (2026-12-12, Codex 6.3): not shown, no page.
HOLD = [
    {"id": "hd_problems", "why": "The only unit includes a line saying the machine alarm catches needle or tube blood loss; "
                                 "read alone it can give false reassurance (alarms can miss venous needle dislodgement)."},
]

CARDS = [
    # ── Call your care team now ──
    {
        "id": "peritonitis", "topic": "warn", "who": "pd",
        "q": "My used dialysis solution is cloudy, my belly hurts, or I have a fever.",
        "keys": "peritonitis infection cloudy fluid belly pain abdominal fever nausea vomiting exit site antibiotics",
        "note": "If your used dialysis fluid is cloudy, you have belly pain or a fever, or you think you have an infection, "
                "call your peritoneal dialysis center now, day or night.",
        "note_first": True,
        "units": [("pd", "sec", "Infection")],
        "ask": ["Who do I call, day or night, if I think I have an infection?",
                "Should I bring the bag of used solution with me?"],
    },
    # ── Food and fluids ──
    {
        "id": "water", "topic": "food", "who": "hd",
        "q": "Why might I need to limit fluids on hemodialysis?",
        "keys": "water fluid liquid drink thirst swelling weight gain blood pressure breathe",
        "units": [("hdfood", "sec", "Why is it important to keep track of how much liquid I eat or drink?")],
        "ask": ["How much liquid can I have each day?",
                "How much weight gain between treatments is too much for me?"],
    },
    {
        "id": "dryweight", "topic": "food", "who": "hd",
        "q": "What does “dry weight” mean on hemodialysis?",
        "keys": "dry weight target weight fluid removal",
        "units": [("hdfood", "lead", "What is my dry weight?")],
        "ask": ["What is my dry weight right now?", "When will my dry weight be checked again?"],
    },
    {
        "id": "potassium", "topic": "food", "who": "hd_k",
        "q": "What should I know about limiting potassium on hemodialysis?",
        "keys": "potassium banana avocado potato fruit vegetable heart",
        "note": "If you have chest pain, trouble breathing, or an irregular heartbeat, call 911 now. "
                "If your care team tells you your potassium is high, contact them right away. "
                "Ask your renal dietitian how much potassium is right for you.",
        "note_first": True,
        "units": [("hdfood", "lead", "What do I need to know about potassium?")],
        "ask": ["What was my last potassium result, and is anything needed now?",
                "Which foods I eat often are high in potassium?"],
    },
    {
        "id": "phosphorus", "topic": "food", "who": "hd",
        "q": "Why do I have to watch phosphorus?",
        "keys": "phosphorus phosphate binder bones itch calcium dairy",
        "note": "Ask your dialysis care team whether you need a phosphate binder and which one is right for you. "
                "Ask your renal dietitian how much dairy fits your eating plan.",
        "note_first": True,
        "units": [("hdfood", "lead", "What do I need to know about phosphorus?")],
        "ask": ["Do I need a phosphate binder, and when should I take it?"],
    },
    {
        "id": "protein", "topic": "food", "who": "hd",
        "q": "What are some protein foods for people on hemodialysis?",
        "keys": "protein meat chicken fish eggs milk",
        "units": [("hdfood", "lead", "What do I need to know about protein?")],
        "ask": ["How many servings of protein should I aim for each day?",
                "Which plant-based protein foods would work for me?"],
    },
    {
        "id": "salt", "topic": "food", "who": "hd",
        "q": "Why should I eat less salt (sodium)?",
        "keys": "salt sodium thirst canned frozen fast food salt substitute spices",
        "units": [("hdfood", "lead", "What do I need to know about sodium?")],
        "ask": ["Which salt substitutes or seasonings, if any, are safe for me?"],
    },
    {
        "id": "pd_diet", "topic": "pd", "who": "pd",
        "q": "Do I need to change what I eat on peritoneal dialysis?",
        "keys": "peritoneal diet food eating plan protein sodium phosphorus potassium",
        "units": [("pd", "sec", "Make changes to what you eat and drink")],
        "ask": ["How much protein should I eat each day?", "Can I meet with the dietitian at my center?"],
    },
    # ── Peritoneal dialysis ──
    {
        "id": "exitsite", "topic": "pd", "who": "pd",
        "q": "How do I take care of my catheter exit site?",
        "keys": "exit site catheter clean infection wash hands mask supplies",
        "note": "If your catheter was recently placed, ask your PD nurse when and how to begin exit-site care.",
        "note_first": True,
        "units": [("pd", "sec", "Take care of your exit site, supplies, and catheter to prevent infections")],
        "ask": ["When can I shower after my catheter surgery?", "What should I use to clean my exit site?"],
    },
    {
        "id": "pd_daily", "topic": "pd", "who": "pd",
        "q": "How do manual (CAPD) and automated peritoneal dialysis fit into my day?",
        "keys": "daily routine schedule exchanges work capd cycler",
        "units": [("pd", "sec", "Daily routine")],
        "ask": ["Which exchange schedule fits my work and sleep?"],
    },
    {
        "id": "pd_exercise", "topic": "pd", "who": "pd",
        "q": "Can I exercise on peritoneal dialysis?",
        "keys": "exercise sports physical activity",
        "units": [("pd", "sec", "Physical activity")],
        "ask": ["Which activities should I avoid while my belly is full?"],
    },
    {
        "id": "pd_hernia", "topic": "pd", "who": "pd",
        "q": "There is a bulge near my belly button or groin.",
        "keys": "hernia bulge belly button groin lump swelling",
        "note": "If the bulge comes with sudden or severe pain or vomiting, call 911 now. "
                "For a new bulge, call your PD care team right away.",
        "note_first": True,
        "units": [("pd", "sec", "Hernia")],
        "ask": ["Who should look at this bulge, and how soon?", "How should I do my next exchange?"],
    },
    {
        "id": "pd_weight", "topic": "pd", "who": "pd",
        "q": "How can dextrose in peritoneal dialysis fluid affect my weight?",
        "keys": "weight gain dextrose sugar calories",
        "units": [("pdfood", "sec", "What do I need to know about calories?")],
        "ask": ["Is my weight gain from fluid, from dextrose, or something else?"],
    },
    # ── Hemodialysis access ──
    {
        "id": "prearm", "topic": "access", "who": "pre",
        "q": "Before access surgery, how do I protect the veins in my arm?",
        "keys": "veins arm blood draw iv protect before",
        "note": "Ask your kidney care team which veins to protect and where blood draws or IVs should go.",
        "note_first": True,
        "units": [("hd", "sec", "Take care of the blood vessels in your arms")],
        "ask": ["Which arm should be saved for my access?"],
    },
    {
        "id": "access", "topic": "access", "who": "hd",
        "q": "What is the difference between a fistula, a graft, and a catheter?",
        "keys": "fistula graft catheter vascular access surgery",
        "note": ACCESS_NOTE + " Ask your kidney care team which type of access fits your treatment plan.",
        "note_first": True,
        "units": [("hd", "sec", "Vascular access surgery")],
        "ask": ["Which type of access do I have, and what should I watch for?"],
    },
    {
        "id": "access_care", "topic": "access", "who": "hd_fg_healed",
        "q": "How do I care for my fistula or graft each day after it has healed?",
        "keys": "access care wash infection vibration thrill buzz fistula graft",
        "note": ACCESS_NOTE + " This daily care is for a fistula or graft whose surgery wound has healed. If your fistula or graft is new and the wound has not healed, follow the wound-care instructions from your surgeon or dialysis center instead. If you have a catheter, ask your dialysis center how to care for it; it needs different care.",
        "note_first": True,
        "units": [("hd", "sec", "Take care of your access")],
        "ask": ["How should I check my access each day?"],
    },
    # ── Living with dialysis ──
    {
        "id": "forever", "topic": "life", "who": "ckd",
        "q": "Does dialysis cure chronic kidney failure?",
        "keys": "cure transplant chronic",
        "units": [("choose", "sec", "Does dialysis cure kidney failure?")],
        "ask": ["Am I a candidate for a kidney transplant?"],
    },
    {
        "id": "start", "topic": "life", "who": "pre",
        "q": "When might someone with chronic kidney disease start dialysis?",
        "keys": "start begin when gfr kidney function symptoms",
        "note": "Ask your kidney care team when to start dialysis based on your symptoms, test results, and preferences.",
        "note_first": True,
        "units": [("choose", "sec", "When do I have to start dialysis?")],
        "ask": ["Looking at my symptoms and tests together, when should I prepare for dialysis?"],
    },
]
