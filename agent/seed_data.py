"""Seed Redis with OEB Command Centre data from Anjali's original HTML app."""
import copy
from redis_store import FounderStore

DEFAULT_TASKS = [
    {"id": "t1",  "title": "VAT Registration",               "priority": "urgent", "category": "work",     "duration": 60,  "notes": "Deadline 30 Jun. UNASSIGNED — needs owner."},
    {"id": "t2",  "title": "PVA Registration",                "priority": "urgent", "category": "work",     "duration": 60,  "notes": "Deadline 30 Jun. UNASSIGNED."},
    {"id": "t3",  "title": "EORI Registration",               "priority": "urgent", "category": "work",     "duration": 60,  "notes": "Customs ID — deadline 30 Jun. UNASSIGNED."},
    {"id": "t4",  "title": "NFC Board Order — MOQ 1 Pallet",  "priority": "urgent", "category": "work",     "duration": 60,  "notes": "Confirm order by 30 Jun. MOQ = 1 pallet."},
    {"id": "t5",  "title": "Risk Assessment + Poster for JP", "priority": "urgent", "category": "work",     "duration": 120, "notes": "Must be done THIS WEEK."},
    {"id": "t6",  "title": "Email Sojan — Brochure",          "priority": "high",   "category": "work",     "duration": 30,  "notes": ""},
    {"id": "t7",  "title": "Msg Vijyat (30 min)",             "priority": "high",   "category": "work",     "duration": 30,  "notes": "30 min session: what to build, then send notes after."},
    {"id": "t8",  "title": "Visit Building Centre",           "priority": "medium", "category": "work",     "duration": 120, "notes": "buildingcentre.co.uk"},
    {"id": "t9",  "title": "Visit B&Q",                       "priority": "medium", "category": "work",     "duration": 90,  "notes": ""},
    {"id": "t10", "title": "Get Insurance Cost",              "priority": "medium", "category": "work",     "duration": 30,  "notes": ""},
    {"id": "t11", "title": "OEG Feedback Session (5-6 hrs)",  "priority": "medium", "category": "work",     "duration": 360, "notes": "Block a full day."},
    {"id": "t12", "title": "Comprehensive Business Goals Timeline", "priority": "medium", "category": "work", "duration": 120, "notes": ""},
    {"id": "t13", "title": "Meeting with Shree",              "priority": "medium", "category": "meetings", "duration": 60,  "notes": "After 19th June."},
    {"id": "t14", "title": "Meeting with Pragati",            "priority": "medium", "category": "meetings", "duration": 60,  "notes": "After 19th June."},
]

DEFAULT_EVENTS = [
    # ── 9 Jun (Tue) ──
    {"id": "e1",  "date": "2026-06-09", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "urgent", "done": False, "notes": "Chase Indowud, Shreyash, Yash. MOU must be signed by 15th June."},
    {"id": "e2",  "date": "2026-06-09", "start": "11:00", "end": "11:20", "title": "Sangeeta — Supplier Name",     "category": "work",     "priority": "high",   "done": False, "notes": "10-15 mins. Get the name."},
    {"id": "e3",  "date": "2026-06-09", "start": "15:00", "end": "15:30", "title": "LinkedIn Post — TODAY",        "category": "work",     "priority": "urgent", "done": False, "notes": "15-20 mins. Post now."},
    # ── 10 Jun (Wed) ──
    {"id": "e10", "date": "2026-06-10", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "urgent", "done": False, "notes": "Daily morning chase."},
    {"id": "e11", "date": "2026-06-10", "start": "10:00", "end": "10:45", "title": "Interview Ujaan",              "category": "meetings", "priority": "high",   "done": False, "notes": "10:00 – 10:45."},
    {"id": "e12", "date": "2026-06-10", "start": "11:00", "end": "12:00", "title": "STANDEE — Without Fail",       "category": "work",     "priority": "urgent", "done": False, "notes": "Must be completed today. No exceptions."},
    {"id": "e13", "date": "2026-06-10", "start": "13:00", "end": "13:45", "title": "Instagram Post + Photos Upload","category": "work",    "priority": "high",   "done": False, "notes": "Post on 10th June."},
    {"id": "e14", "date": "2026-06-10", "start": "18:00", "end": "21:00", "title": "Canary Wharf Event",           "category": "events",   "priority": "medium", "done": False, "notes": "6 PM onwards."},
    # ── 11 Jun (Thu) ──
    {"id": "e20", "date": "2026-06-11", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "urgent", "done": False, "notes": ""},
    {"id": "e21", "date": "2026-06-11", "start": "19:00", "end": "21:00", "title": "Dinner with Jona",             "category": "events",   "priority": "medium", "done": False, "notes": ""},
    # ── 12 Jun (Fri) ──
    {"id": "e30", "date": "2026-06-12", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "urgent", "done": False, "notes": ""},
    # ── 13 Jun (Sat) ──
    {"id": "e40", "date": "2026-06-13", "start": "09:00", "end": "20:00", "title": "Hackathon — All Day",          "category": "events",   "priority": "medium", "done": False, "notes": "Full Saturday hackathon."},
    # ── 14 Jun (Sun) ──
    {"id": "e50", "date": "2026-06-14", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "urgent", "done": False, "notes": ""},
    {"id": "e51", "date": "2026-06-14", "start": "10:00", "end": "12:00", "title": "Pitch Deck — Session 1",       "category": "work",     "priority": "urgent", "done": False, "notes": "2 hrs deep work. Must finish before Kings Trust 18th."},
    # ── 15 Jun (Mon) ──
    {"id": "e60", "date": "2026-06-15", "start": "09:00", "end": "09:30", "title": "MOU Follow-up — DEADLINE",     "category": "work",     "priority": "urgent", "done": False, "notes": "MOU MUST be signed today by Indowud!"},
    # ── 16 Jun (Tue) ──
    {"id": "e70", "date": "2026-06-16", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "high",   "done": False, "notes": "Post-deadline check."},
    {"id": "e71", "date": "2026-06-16", "start": "10:00", "end": "12:00", "title": "Pitch Deck — Session 2",       "category": "work",     "priority": "urgent", "done": False, "notes": "Final polish before Kings Trust."},
    # ── 17 Jun (Wed) ──
    {"id": "e80", "date": "2026-06-17", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "medium", "done": False, "notes": ""},
    # ── 18 Jun (Thu) ──
    {"id": "e90", "date": "2026-06-18", "start": "09:00", "end": "09:30", "title": "MOU Follow-up",               "category": "work",     "priority": "medium", "done": False, "notes": ""},
    {"id": "e91", "date": "2026-06-18", "start": "13:00", "end": "14:30", "title": "Kings Trust Session",          "category": "meetings", "priority": "urgent", "done": False, "notes": "BRING PITCH DECK. Prepare the night before!"},
    # ── 19 Jun (Fri) ──
    {"id": "e100","date": "2026-06-19", "start": "09:00", "end": "09:30", "title": "MOU Follow-up (Final)",        "category": "work",     "priority": "medium", "done": False, "notes": "Last in the 2-week series."},
    # ── 20 Jun (Sat) ──
    {"id": "e110","date": "2026-06-20", "start": "10:00", "end": "16:00", "title": "OEG Feedback Session (5-6 hrs)","category": "work",   "priority": "medium", "done": False, "notes": "Block the full afternoon."},
    # ── 21 Jun (Sun) ──
    {"id": "e120","date": "2026-06-21", "start": "10:00", "end": "12:00", "title": "Business Goals Timeline",       "category": "work",     "priority": "medium", "done": False, "notes": "Comprehensive roadmap."},
]

DEFAULT_TEAM = [
    # Shreyash
    {"id": "s1",   "assignee": "shreyash", "title": "Decking",                             "done": False, "notes": ""},
    {"id": "s2",   "assignee": "shreyash", "title": "Flute panels",                        "done": False, "notes": ""},
    {"id": "s3",   "assignee": "shreyash", "title": "Take samples from Indowud Mumbai",    "done": False, "notes": "Coordinate with contact."},
    {"id": "s4",   "assignee": "shreyash", "title": "Get brochure printed",                "done": False, "notes": ""},
    {"id": "s5",   "assignee": "shreyash", "title": "Enquire flight extra weight cost",    "done": False, "notes": "For samples transport."},
    # Yash
    {"id": "y1",   "assignee": "yash",     "title": "Penstand making from blocks",         "done": False, "notes": "Ongoing."},
    {"id": "y2",   "assignee": "yash",     "title": "Jenga making",                        "done": False, "notes": "Ongoing."},
    {"id": "y3",   "assignee": "yash",     "title": "Record every expense on Excel",       "done": False, "notes": "Send to Anjali regularly."},
    # Leena
    {"id": "l1",   "assignee": "leena",    "title": "Paintings — sourcing from people",    "done": False, "notes": ""},
    {"id": "l2",   "assignee": "leena",    "title": "Coasters — sourcing",                 "done": False, "notes": ""},
    {"id": "l3",   "assignee": "leena",    "title": "Other items — general sourcing",      "done": False, "notes": ""},
    # Gaurav
    {"id": "gw1",  "assignee": "gaurav",   "title": "Update One Earth website",            "done": False, "notes": ""},
    {"id": "gw2",  "assignee": "gaurav",   "title": "Connect payment gateway — One Earth Gifting", "done": False, "notes": ""},
    # Arjun
    {"id": "ar1",  "assignee": "arjun",    "title": "Jenga finishing",                     "done": False, "notes": ""},
    {"id": "ar2",  "assignee": "arjun",    "title": "Connect with EXIM industry, India",   "done": False, "notes": ""},
    {"id": "ar3",  "assignee": "arjun",    "title": "Arrange viewing with bhaji market guy, UK", "done": False, "notes": ""},
]

DEFAULT_GOALS = [
    {"id": "g1",  "title": "MOU signed — Indowud",                 "deadline": "2026-06-15", "status": "in-progress", "progress": 40, "notes": "Already sent. Chase daily at 9am."},
    {"id": "g2",  "title": "Pitch Deck complete",                   "deadline": "2026-06-17", "status": "in-progress", "progress": 20, "notes": "4-5 hrs. Sessions 14th & 16th."},
    {"id": "g3",  "title": "Kings Trust Presentation",              "deadline": "2026-06-18", "status": "upcoming",    "progress": 0,  "notes": "13:00 — prepare night before."},
    {"id": "g4",  "title": "Risk Assessment + JP Poster",           "deadline": "2026-06-13", "status": "in-progress", "progress": 0,  "notes": "This week!"},
    {"id": "g5",  "title": "Brochure printed",                      "deadline": "2026-06-20", "status": "upcoming",    "progress": 0,  "notes": "Shreyash responsible."},
    {"id": "g6",  "title": "Expense tracking live",                 "deadline": "2026-06-25", "status": "upcoming",    "progress": 0,  "notes": "Yash sends Excel to Anjali."},
    {"id": "g7",  "title": "Product sourcing complete",             "deadline": "2026-06-30", "status": "upcoming",    "progress": 0,  "notes": "Leena: paintings, coasters, other items."},
    {"id": "g8",  "title": "OEG Feedback session",                  "deadline": "2026-06-21", "status": "upcoming",    "progress": 0,  "notes": "5-6 hour session."},
    {"id": "g9",  "title": "Business Goals Timeline",               "deadline": "2026-06-21", "status": "upcoming",    "progress": 0,  "notes": "Comprehensive org roadmap."},
    {"id": "g10", "title": "NFC Board Order Finalised — MOQ 1 Pallet","deadline": "2026-06-30","status": "upcoming",   "progress": 0,  "notes": "1 order confirmed, minimum order quantity 1 pallet."},
    {"id": "g11", "title": "VAT + PVA + EORI Registered",           "deadline": "2026-06-30", "status": "upcoming",   "progress": 0,  "notes": "All three registrations completed. Unassigned — needs owner."},
    {"id": "g12", "title": "Exhibition Sale — £50 × 30 Products",   "deadline": "2026-07-16", "status": "upcoming",   "progress": 0,  "notes": "Target ~£1,500 at exhibition on 16th July."},
    {"id": "g13", "title": "£5k Gifting Sales + Corporate Warm Leads","deadline": "2026-07-31","status": "upcoming",  "progress": 0,  "notes": "£5k in gifting product sales and warm leads pipeline for corporate gifting clients."},
]


async def seed_if_empty(store: FounderStore) -> None:
    if await store.is_seeded():
        return
    await store.save_tasks(copy.deepcopy(DEFAULT_TASKS))
    await store.save_events(copy.deepcopy(DEFAULT_EVENTS))
    await store.save_team(copy.deepcopy(DEFAULT_TEAM))
    await store.save_goals(copy.deepcopy(DEFAULT_GOALS))
    await store.mark_seeded()
    print("✅ Redis seeded with OEB Command Centre data")
