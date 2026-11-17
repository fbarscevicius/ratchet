"""Generate fixture/staff.csv and fixture/quote-furniture.csv (deterministic, no randomness needed)."""
import csv
from pathlib import Path

FIX = Path(__file__).resolve().parent.parent / "fixture"

# name, team, role, start, end, location, leave_from, leave_to, deputy name
STAFF = [
    ("Ines Calloway", "LDR", "Chief Operating Officer", "2019-03-04", "", "office", "", "", ""),
    ("Marcus Pell", "LDR", "Chief Executive Officer", "2017-06-01", "", "office", "", "", ""),
    ("Hester Lund", "LDR", "Chief Technology Officer", "2018-01-15", "", "office", "2026-12-21", "2027-01-01", ""),
    ("Vikram Soto", "LDR", "Chief Financial Officer", "2019-09-02", "", "office", "", "", ""),
    ("Tobias Hale", "FIN", "Finance Director", "2018-04-09", "", "office", "2026-10-19", "2026-10-23", "Wen Tran"),
    ("Wen Tran", "FIN", "Financial Controller", "2020-02-17", "", "office", "", "", "Tobias Hale"),
    ("Ophelia Marsh", "FIN", "Accountant", "2022-08-01", "", "office", "", "", ""),
    ("Sunita Vance", "PPL", "People Lead", "2019-05-13", "", "office", "2026-11-23", "2026-11-27", "Bram Ostrow"),
    ("Bram Ostrow", "PPL", "People Partner", "2023-01-09", "", "office", "", "", ""),
    ("Rafael Dunmore", "FAC", "Facilities Manager", "2018-10-01", "", "office", "2026-12-28", "2027-01-04", "Imogen Fraser"),
    ("Imogen Fraser", "FAC", "Facilities Coordinator", "2021-03-22", "", "office", "", "", "Rafael Dunmore"),
    ("Priya Nair", "FAC", "Facilities Assistant", "2024-05-06", "", "office", "", "", "Imogen Fraser"),
    ("Callum Reyes", "FAC", "Facilities Officer", "2020-11-02", "2026-09-30", "office", "", "", "Imogen Fraser"),
    ("Mei-Lin Okoro", "PLT", "IT Lead", "2018-07-16", "", "office", "2026-11-02", "2026-11-06", "Dev Anand"),
    ("Dev Anand", "PLT", "Network Engineer", "2021-09-13", "", "office", "", "", "Mei-Lin Okoro"),
    ("Kofi Mensah", "PLT", "Platform Engineer", "2020-01-20", "", "office", "", "", ""),
    ("Ludmila Brandt", "PLT", "Platform Engineer", "2021-04-12", "", "office", "2026-12-14", "2026-12-18", ""),
    ("Tariq Haddad", "PLT", "Site Reliability Engineer", "2022-02-07", "", "office", "", "", ""),
    ("Noor Elias", "PLT", "Platform Engineer", "2022-10-03", "", "office", "", "", ""),
    ("Piet Vanderhoek", "PLT", "Security Engineer", "2023-03-13", "", "office", "", "", ""),
    ("Saoirse Quill", "PLT", "Platform Engineer", "2024-01-08", "", "hybrid", "", "", ""),
    ("Jun Ito", "PLT", "Platform Engineer", "2027-02-01", "", "office", "", "", ""),
    ("Greta Ahlberg", "DAT", "Data Lead", "2018-02-05", "", "office", "2026-12-21", "2027-01-03", "Anselm Roche"),
    ("Anselm Roche", "DAT", "Senior Analyst", "2019-11-18", "", "office", "", "", ""),
    ("Beatrix Holm", "DAT", "Data Scientist", "2020-06-08", "", "office", "", "", ""),
    ("Cyrus Dahl", "DAT", "Data Engineer", "2021-01-11", "", "office", "", "", ""),
    ("Delphine Ruiz", "DAT", "Data Scientist", "2021-08-23", "", "office", "", "", ""),
    ("Emeka Obi", "DAT", "Analyst", "2022-05-16", "", "office", "", "", ""),
    ("Fiona Marchetti", "DAT", "Data Engineer", "2023-02-06", "", "hybrid", "", "", ""),
    ("Gustav Lindqvist", "DAT", "Analyst", "2023-09-18", "", "office", "", "", ""),
    ("Hana Kobayashi", "DAT", "Data Scientist", "2027-01-11", "", "office", "", "", ""),
    ("Idris Faulkner", "DAT", "Data Scientist", "2022-03-14", "", "remote", "", "", ""),
    ("Jasper Quinn", "SAL", "Head of Sales", "2018-09-03", "", "office", "", "", "Keira Doyle"),
    ("Keira Doyle", "SAL", "Account Executive", "2020-03-02", "", "office", "", "", ""),
    ("Lorenzo Bianchi", "SAL", "Account Executive", "2021-06-14", "", "office", "", "", ""),
    ("Mirela Stan", "SAL", "Sales Engineer", "2022-01-24", "", "office", "", "", ""),
    ("Nikolai Orlov", "SAL", "Account Executive", "2022-09-12", "", "hybrid", "", "", ""),
    ("Odette Laurent", "SAL", "Sales Development Rep", "2024-02-19", "", "office", "", "", ""),
    ("Pascal Verne", "SAL", "Account Executive", "2020-10-05", "2026-11-30", "office", "", "", ""),
    ("Quentin Ayo", "SAL", "Account Executive", "2023-05-08", "", "remote", "", "", ""),
    ("Rosalind Achebe", "SUP", "Head of Support", "2019-01-14", "", "office", "", "", "Soren Pike"),
    ("Soren Pike", "SUP", "Support Engineer", "2020-08-17", "", "office", "", "", ""),
    ("Talia Mbeki", "SUP", "Support Engineer", "2021-11-08", "", "office", "", "", ""),
    ("Ulrich Vega", "SUP", "Support Analyst", "2022-06-20", "", "office", "", "", ""),
    ("Valentina Cruz", "SUP", "Support Analyst", "2023-07-10", "2027-03-31", "hybrid", "", "", ""),
    ("Wilhelmina Strand", "SUP", "Support Engineer", "2022-04-04", "", "remote", "", "", ""),
    ("Xavier Odom", "SUP", "Support Analyst", "2027-01-19", "", "office", "", "", ""),
]


def staff_rows():
    ids = {r[0]: f"S{i + 1:03d}" for i, r in enumerate(STAFF)}
    out = []
    for r in STAFF:
        out.append([ids[r[0]], r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], ids.get(r[8], "")])
    return out


FURN = []


def add(code, desc, fam, price, mn, tq="", tp=""):
    FURN.append([code, desc, fam, price, mn, tq, tp])


for i, (w, p) in enumerate([(120, 36800), (140, 41200), (160, 44900), (180, 49800)]):
    add(f"DSK-SIT-{w}", f"Sit-stand desk {w}cm electric", "desk", p, 10, 45, 6)
for w, p in [(120, 21900), (140, 24400), (160, 27800)]:
    add(f"DSK-FIX-{w}", f"Fixed height desk {w}cm", "desk", p, 10, 45, 6)
add("DSK-BNCH-240", "Bench desk 240cm, four seats", "desk", 98000, 2)
add("CHR-ERG-200", "Ergonomic task chair, 4D arms, lumbar", "chair", 24500, 10, 42, 8)
add("CHR-MESH-150", "Mesh task chair, fixed arms", "chair", 17800, 10, 42, 8)
add("CHR-MESH-120", "Mesh task chair, no arms", "chair", 13900, 10, 42, 8)
add("CHR-EXEC-300", "Executive chair, leather", "chair", 61500, 2)
add("CHR-VST-90", "Visitor chair", "chair", 9800, 4)
add("CHR-STL-65", "Counter stool", "chair", 8700, 4)
add("MTG-CHR-STK", "Stacking meeting chair", "meeting", 5400, 40)
add("MTG-CHR-PAD", "Padded stacking meeting chair", "meeting", 7200, 40)
add("MTG-TBL-6", "Meeting table 6 seats", "meeting", 58000, 1)
add("MTG-TBL-8", "Meeting table 8 seats", "meeting", 74500, 1)
add("MTG-TBL-12", "Boardroom table 12 seats", "meeting", 189000, 1)
add("MTG-TBL-FLD", "Folding training table", "meeting", 21500, 6)
for n, p in [(2, 18900), (4, 24900), (6, 33800)]:
    add(f"LKR-{n}", f"Personal locker bank, {n} doors", "storage", p, 5, 10, 5)
for n, p in [(2, 31200), (3, 38700), (4, 45900)]:
    add(f"CAB-FIL-{n}", f"Filing cabinet, {n} drawers", "storage", p, 2)
for w, p in [(80, 16800), (120, 22400)]:
    add(f"SHF-OPEN-{w}", f"Open shelving unit {w}cm", "storage", p, 2)
add("PED-MOB-3", "Mobile pedestal, 3 drawers", "storage", 14200, 10, 40, 5)
add("PED-MOB-2", "Mobile pedestal, 2 drawers", "storage", 11800, 10, 40, 5)
for n, p in [(1, 5600), (2, 7900)]:
    add(f"MON-ARM-{n}", f"Monitor arm, {n} screen", "accessory", p, 10, 40, 6)
add("MON-RSR-1", "Monitor riser", "accessory", 3400, 10)
add("WB-1800", "Whiteboard 180cm", "accessory", 12900, 2)
add("WB-1200", "Whiteboard 120cm", "accessory", 8400, 2)
add("WB-MOB", "Mobile whiteboard", "accessory", 21800, 1)
add("PNL-ACS-1200", "Acoustic desk panel 120cm", "accessory", 9600, 10, 30, 7)
add("PNL-ACS-1600", "Acoustic desk panel 160cm", "accessory", 11800, 10, 30, 7)
add("SOF-LNG-2", "Lounge sofa, two seat", "lounge", 78000, 1)
add("SOF-LNG-3", "Lounge sofa, three seat", "lounge", 99500, 1)
add("SOF-MOD-4", "Modular lounge set, four pieces", "lounge", 164000, 1)
add("TBL-COF-1", "Coffee table", "lounge", 16400, 2)
add("TBL-SDE-1", "Side table", "lounge", 9200, 2)
add("PUF-RND", "Round pouffe", "lounge", 6800, 4)
add("KIT-TBL-4", "Kitchen high table, four stools", "kitchen", 52000, 1)
add("KIT-STL-1", "Kitchen stool", "kitchen", 7400, 8)
add("KIT-BIN-3", "Recycling bin station, three stream", "kitchen", 8800, 2)
add("RCP-DSK-1", "Reception desk, modular", "reception", 215000, 1)
add("RCP-CHR-1", "Reception chair", "reception", 29800, 1)
add("RCP-SGN-1", "Reception wall sign, brushed steel", "reception", 38000, 1)
add("PHN-BTH-1", "Phone booth, single person", "booth", 289000, 1)
add("PHN-BTH-4", "Meeting pod, four person", "booth", 465000, 1)
add("CBL-TRY-1", "Under-desk cable tray", "accessory", 2100, 20, 60, 5)
add("PWR-DSK-4", "Desk power module, four outlets", "accessory", 4600, 20, 60, 5)
add("RUG-AR-2", "Acoustic rug 200cm", "lounge", 31000, 2)
add("CLK-WL-1", "Wall clock, 40cm", "accessory", 2400, 4)
add("COT-RK-10", "Coat rack, ten hooks", "storage", 11200, 2)
add("UMB-ST-1", "Umbrella stand", "storage", 2900, 2)
add("FLR-MAT-1", "Anti-fatigue floor mat", "accessory", 4900, 10, 40, 5)
add("PLN-LRG-1", "Large planter with insert", "lounge", 14500, 2)
add("PLN-SML-1", "Small desk planter", "lounge", 2300, 10)
add("FRM-ART-1", "Framed print, large", "lounge", 12600, 2)
add("DSK-HOT-100", "Hot-desk pedestal-free desk 100cm", "desk", 29800, 10, 45, 6)
add("DSK-CPT-80", "Compact desk 80cm", "desk", 19800, 10, 45, 6)
add("CHR-TRN-1", "Training room chair with tablet arm", "chair", 15400, 10, 42, 8)
add("TBL-CAF-4", "Cafe table, four seat", "lounge", 24800, 2)
add("STL-HGH-1", "Height-adjustable drafting stool", "chair", 14800, 4)
add("SCR-FLR-1", "Freestanding screen divider", "accessory", 17600, 2)
add("SCR-DSK-1", "Desk-mounted privacy screen", "accessory", 5800, 10, 40, 6)
add("LMP-DSK-1", "LED desk lamp", "accessory", 3900, 10, 40, 5)
add("LMP-FLR-1", "Floor uplighter", "lounge", 11900, 2)
add("BIN-DSK-1", "Under-desk waste bin", "accessory", 1500, 20)
add("TRL-AV-1", "AV trolley, lockable", "accessory", 33500, 1)
add("SHF-LIB-1", "Library shelving, tall", "storage", 39600, 2)
add("TBL-ADJ-1", "Height-adjustable standing table", "meeting", 52800, 1)
add("CHR-BNCH-1", "Waiting bench, two seat", "reception", 44700, 1)


def main():
    FIX.mkdir(exist_ok=True)
    with open(FIX / "staff.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["staff_id", "name", "team", "role", "start_date", "end_date", "location", "leave_from", "leave_to", "deputy_id"])
        w.writerows(staff_rows())
    with open(FIX / "quote-furniture.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["quote_id", "valid_until", "item_code", "description", "family", "unit_price_minor", "min_order_qty", "tier_qty", "tier_pct_off"])
        for r in FURN:
            w.writerow(["OOS-Q-4471", "2026-11-13"] + r)


if __name__ == "__main__":
    main()
