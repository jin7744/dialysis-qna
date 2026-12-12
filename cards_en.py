# English (United States) cards, 2026-12-12.
# Same rule as the Korean site: quote the public source in whole units only.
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
WHO = {"all": "Everyone on dialysis", "hd": "Hemodialysis", "pd": "Peritoneal dialysis"}

CARDS = [
    # ── Call your care team now ──
    {
        "id": "peritonitis", "topic": "warn", "who": "pd",
        "q": "My used dialysis solution is cloudy, my belly hurts, or I have a fever.",
        "keys": "peritonitis infection cloudy fluid belly pain abdominal fever nausea vomiting exit site antibiotics",
        "units": [("pd", "sec", "Infection")],
        "ask": ["Who do I call, day or night, if I think I have an infection?",
                "Should I bring the bag of used solution with me?"],
    },
    {
        "id": "hd_problems", "topic": "warn", "who": "hd",
        "q": "What problems can happen during hemodialysis?",
        "keys": "problems cramps low blood pressure hypotension dizzy blood loss needle access clot infection",
        "units": [("hd", "sec", "What are possible problems from hemodialysis?")],
        "ask": ["Which problems should I report right away, and to whom?",
                "What should I do at home if I feel dizzy or cramp after a treatment?"],
    },
    # ── Food and fluids ──
    {
        "id": "water", "topic": "food", "who": "hd",
        "q": "Why do I have to limit how much I drink?",
        "keys": "water fluid liquid drink thirst swelling weight gain blood pressure breathe",
        "units": [("hdfood", "sec", "Why is it important to keep track of how much liquid I eat or drink?")],
        "ask": ["How much liquid can I have each day?",
                "How much weight gain between treatments is too much for me?"],
    },
    {
        "id": "dryweight", "topic": "food", "who": "hd",
        "q": "What is my dry weight?",
        "keys": "dry weight target weight fluid removal",
        "units": [("hdfood", "lead", "What is my dry weight?")],
        "ask": ["What is my dry weight right now?", "When will my dry weight be checked again?"],
    },
    {
        "id": "potassium", "topic": "food", "who": "hd",
        "q": "What do I need to know about potassium?",
        "keys": "potassium banana avocado potato fruit vegetable heart",
        "note": 'If your care team tells you your potassium is high, or you have muscle weakness or an irregular heartbeat, '
                'contact them right away. Do not wait to fix it with food alone.',
        "note_first": True,
        "units": [("hdfood", "lead", "What do I need to know about potassium?")],
        "ask": ["What was my last potassium result, and is anything needed now?",
                "Which foods I eat often are high in potassium?"],
    },
    {
        "id": "phosphorus", "topic": "food", "who": "hd",
        "q": "Why do I have to watch phosphorus?",
        "keys": "phosphorus phosphate binder bones itch calcium dairy",
        "units": [("hdfood", "lead", "What do I need to know about phosphorus?")],
        "ask": ["Do I need a phosphate binder, and when should I take it?"],
    },
    {
        "id": "protein", "topic": "food", "who": "hd",
        "q": "How much protein should I eat on hemodialysis?",
        "keys": "protein meat chicken fish eggs milk",
        "units": [("hdfood", "lead", "What do I need to know about protein?")],
        "ask": ["How many servings of protein should I aim for each day?"],
    },
    {
        "id": "salt", "topic": "food", "who": "hd",
        "q": "Why should I eat less salt (sodium)?",
        "keys": "salt sodium thirst canned frozen fast food salt substitute spices",
        "units": [("hdfood", "lead", "What do I need to know about sodium?")],
        "ask": ["Which salt-free seasonings are safe for me?"],
    },
    {
        "id": "pd_diet", "topic": "pd", "who": "pd",
        "q": "Do I need to change what I eat on peritoneal dialysis?",
        "keys": "peritoneal diet food eating plan less strict",
        "units": [("pdfood", "sec", "How does what I eat and drink affect me while on peritoneal dialysis?"),
                  ("pdfood", "lead", "What do I need to know about protein?")],
        "ask": ["How much protein should I eat each day?", "Can I meet with the dietitian at my center?"],
    },
    # ── Peritoneal dialysis ──
    {
        "id": "exitsite", "topic": "pd", "who": "pd",
        "q": "How do I take care of my catheter exit site?",
        "keys": "exit site catheter clean infection wash hands mask supplies",
        "units": [("pd", "sec", "Take care of your exit site, supplies, and catheter to prevent infections")],
        "ask": ["When can I shower after my catheter surgery?", "What should I use to clean my exit site?"],
    },
    {
        "id": "pd_daily", "topic": "pd", "who": "pd",
        "q": "How will peritoneal dialysis change my daily routine?",
        "keys": "daily routine schedule exchanges work",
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
        "keys": "hernia bulge belly button groin",
        "note": 'Do not stop or change your dialysis on your own. Call your PD nurse first and ask what to do. '
                'If the bulge becomes painful or hard, call right away.',
        "note_first": True,
        "units": [("pd", "sec", "Hernia")],
        "ask": ["Who should look at this bulge, and how soon?", "How should I do my next exchange?"],
    },
    {
        "id": "pd_weight", "topic": "pd", "who": "pd",
        "q": "I am gaining weight on peritoneal dialysis.",
        "keys": "weight gain dextrose sugar dwell",
        "units": [("pd", "sec", "Weight gain from fluid and dextrose")],
        "ask": ["Is my weight gain from fluid, from dextrose, or something else?"],
    },
    # ── Hemodialysis access ──
    {
        "id": "prearm", "topic": "access", "who": "hd",
        "q": "Before access surgery, how do I protect the veins in my arm?",
        "keys": "veins arm blood draw iv protect before",
        "units": [("hd", "sec", "Take care of the blood vessels in your arms")],
        "ask": ["Which arm should be saved for my access?"],
    },
    {
        "id": "access", "topic": "access", "who": "hd",
        "q": "What is the difference between a fistula, a graft, and a catheter?",
        "keys": "fistula graft catheter vascular access surgery",
        "note": 'If you can no longer feel the vibration (thrill) in your fistula or graft, call your dialysis center right away. '
                'If bleeding will not stop, call 911.',
        "note_first": True,
        "units": [("hd", "sec", "Vascular access surgery")],
        "ask": ["Which type of access do I have, and what should I watch for?"],
    },
    {
        "id": "access_care", "topic": "access", "who": "hd",
        "q": "How do I take care of my vascular access every day?",
        "keys": "access care wash infection vibration thrill buzz",
        "units": [("hd", "sec", "Take care of your access")],
        "ask": ["How should I check my access each day?"],
    },
    # ── Living with dialysis ──
    {
        "id": "forever", "topic": "life", "who": "all",
        "q": "Does dialysis cure kidney failure?",
        "keys": "cure forever lifelong transplant",
        "units": [("choose", "sec", "Does dialysis cure kidney failure?")],
        "ask": ["Am I a candidate for a kidney transplant?"],
    },
    {
        "id": "start", "topic": "life", "who": "all",
        "q": "When do I have to start dialysis?",
        "keys": "start begin when gfr kidney function symptoms",
        "units": [("choose", "sec", "When do I have to start dialysis?")],
        "ask": ["Looking at my symptoms and tests together, when should I prepare for dialysis?"],
    },
]
