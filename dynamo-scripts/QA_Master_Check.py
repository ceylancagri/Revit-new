# -*- coding: utf-8 -*-
"""
QA_Master_Check.py
===================
Dynamo Python Script Node – Master Quality Assurance Report
Samlet kvalitetskontrolrapport / Master QA Report

Scriptname : QA_Master_Check
Date        : <DATO>
Project     : <PROJEKTNAVN>

This script runs ALL QA checks in sequence and outputs a combined report
with a summary section showing pass/fail counts per category.

Dette script korer ALLE QA-kontroller i raekkefolge og udskriver en
samlet rapport med opsummeringssektion der viser godkendt/fejl pr. kategori.

Output: Formatted multi-line string for a Dynamo Watch node.
"""

# ───────────────────────── Imports ─────────────────────────
import clr

clr.AddReference("RevitAPI")
clr.AddReference("RevitServices")

from RevitServices.Persistence import DocumentManager
from Autodesk.Revit.DB import (
    FilteredElementCollector,
    BuiltInCategory,
    BuiltInParameter,
    SpatialElementBoundaryOptions,
    WallType,
    FloorType,
    ViewSheet,
    ElementId,
)
from Autodesk.Revit.DB.Architecture import Room

# Try CeilingType import (may not exist in older Revit versions)
try:
    from Autodesk.Revit.DB import CeilingType
    HAS_CEILING_TYPE = True
except ImportError:
    HAS_CEILING_TYPE = False

# ───────────────────────── Document ────────────────────────
doc = DocumentManager.Instance.CurrentDBDocument

# ───────────────────────── Helpers ─────────────────────────
def eid(element):
    return str(element.Id.IntegerValue)


def get_param_string(element, bip):
    try:
        p = element.get_Parameter(bip)
        if p and p.HasValue:
            return p.AsString() or p.AsValueString() or ""
        return None
    except Exception:
        return None


def get_param_double(element, bip):
    try:
        p = element.get_Parameter(bip)
        if p and p.HasValue:
            return p.AsDouble()
        return None
    except Exception:
        return None


def get_type_name(elem_type):
    try:
        p = elem_type.get_Parameter(BuiltInParameter.ALL_MODEL_TYPE_NAME)
        if p and p.HasValue:
            return p.AsString()
    except Exception:
        pass
    try:
        return elem_type.Name
    except Exception:
        return "ID:" + eid(elem_type)


def lookup_param_exists(element, names):
    for name in names:
        try:
            p = element.LookupParameter(name)
            if p and p.HasValue:
                return True
        except Exception:
            continue
    return False


def check_compound_layers(elem_type):
    try:
        cs = elem_type.GetCompoundStructure()
        if cs is None:
            return (0, [])
        layer_count = cs.LayerCount
        default_mat_indices = []
        for i in range(layer_count):
            mat_id = cs.GetMaterialId(i)
            if mat_id == ElementId.InvalidElementId:
                default_mat_indices.append(i)
            else:
                mat = doc.GetElement(mat_id)
                if mat is None or (mat.Name or "").lower() in ("default", ""):
                    default_mat_indices.append(i)
        return (layer_count, default_mat_indices)
    except Exception:
        return (0, [])

# ───────────────────────── Report ──────────────────────────
report = []
summary = {}  # category -> (pass_count, fail_count)

def add_check(category, check_name, failed_items, is_warning=False):
    """Add a check result to the report and summary."""
    if category not in summary:
        summary[category] = [0, 0]
    if failed_items:
        summary[category][1] += 1
        label = "WARNING" if is_warning else "FAIL"
        report.append("  {} – {}: {} issues".format(label, check_name, len(failed_items)))
        for item in failed_items[:10]:
            report.append("    " + str(item))
        if len(failed_items) > 10:
            report.append("    ... +{} more".format(len(failed_items) - 10))
    else:
        summary[category][0] += 1
        report.append("  PASS – {}".format(check_name))

# ═══════════════════════════════════════════════════════════
# CATEGORY 1: ROOMS / RUM
# ═══════════════════════════════════════════════════════════
report.append("")
report.append(">> 1. RUM / ROOMS")
report.append("-" * 40)

try:
    rooms = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_Rooms)
        .WhereElementIsNotElementType()
        .ToElements()
    )
    report.append("  Rooms found / Rum fundet: {}".format(len(rooms)))

    # 1a. Name & Number
    missing = []
    number_map = {}
    for room in rooms:
        rid = eid(room)
        r_name = get_param_string(room, BuiltInParameter.ROOM_NAME)
        r_number = get_param_string(room, BuiltInParameter.ROOM_NUMBER)
        if not r_name or not r_name.strip():
            missing.append(rid + " (Name)")
        if not r_number or not r_number.strip():
            missing.append(rid + " (Number)")
        elif r_number.strip():
            number_map.setdefault(r_number.strip(), []).append(rid)
    add_check("Rum", "Name & Number filled", missing)

    # 1b. Area > 0
    zero_area = [eid(r) for r in rooms if r.Area is None or r.Area <= 0]
    add_check("Rum", "Area > 0", zero_area)

    # 1c. Upper Limit
    no_upper = []
    for room in rooms:
        ul = room.get_Parameter(BuiltInParameter.ROOM_UPPER_LEVEL)
        if ul is None or not ul.HasValue or ul.AsElementId() == ElementId.InvalidElementId:
            no_upper.append(eid(room))
    add_check("Rum", "Upper Limit set", no_upper)

    # 1d. Room Bounding
    no_bound = []
    opts = SpatialElementBoundaryOptions()
    for room in rooms:
        segs = room.GetBoundarySegments(opts)
        if segs is None or segs.Count == 0:
            no_bound.append(eid(room))
    add_check("Rum", "Room Bounding elements", no_bound)

    # 1e. Duplicate numbers
    dups = []
    for num, ids in number_map.items():
        if len(ids) > 1:
            dups.append("'{}' x{}: IDs {}".format(num, len(ids), ", ".join(ids)))
    add_check("Rum", "No duplicate room numbers", dups)

except Exception as ex:
    report.append("  *** ERROR in room checks: " + str(ex))

# ═══════════════════════════════════════════════════════════
# CATEGORY 2: DOORS & WINDOWS / DORE & VINDUER
# ═══════════════════════════════════════════════════════════
report.append("")
report.append(">> 2. DORE & VINDUER / DOORS & WINDOWS")
report.append("-" * 40)

try:
    doors = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_Doors)
        .WhereElementIsNotElementType()
        .ToElements()
    )
    windows = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_Windows)
        .WhereElementIsNotElementType()
        .ToElements()
    )
    report.append("  Doors / Dore: {}  |  Windows / Vinduer: {}".format(len(doors), len(windows)))

    # 2a. Door Mark
    no_mark = [eid(d) for d in doors if not (get_param_string(d, BuiltInParameter.ALL_MODEL_MARK) or "").strip()]
    add_check("Dore/Vinduer", "Door Mark filled", no_mark)

    # 2b. Door Type validity
    no_type = []
    for d in doors:
        tid = d.GetTypeId()
        if tid is None or tid == ElementId.InvalidElementId or doc.GetElement(tid) is None:
            no_type.append(eid(d))
    add_check("Dore/Vinduer", "Door valid type", no_type)

    # 2c. Window Mark
    win_no_mark = [eid(w) for w in windows if not (get_param_string(w, BuiltInParameter.ALL_MODEL_MARK) or "").strip()]
    add_check("Dore/Vinduer", "Window Mark filled", win_no_mark)

    # 2d. Window U-value
    u_names = ["U-værdi", "U-vaerdi", "U-value", "U Value", "Thermal Transmittance", "Uf", "Ug", "Uw"]
    win_no_u = []
    for w in windows:
        if not lookup_param_exists(w, u_names):
            wt = doc.GetElement(w.GetTypeId())
            if wt is None or not lookup_param_exists(wt, u_names):
                win_no_u.append(eid(w))
    add_check("Dore/Vinduer", "Window U-value parameter", win_no_u)

except Exception as ex:
    report.append("  *** ERROR in door/window checks: " + str(ex))

# ═══════════════════════════════════════════════════════════
# CATEGORY 3: WALLS, FLOORS, CEILINGS / VEGGE, GULVE, LOFTER
# ═══════════════════════════════════════════════════════════
report.append("")
report.append(">> 3. VEGGE, GULVE & LOFTER / WALLS, FLOORS & CEILINGS")
report.append("-" * 40)

try:
    wall_types = FilteredElementCollector(doc).OfClass(WallType).ToElements()
    floor_types = FilteredElementCollector(doc).OfClass(FloorType).ToElements()
    report.append("  Wall types: {}  |  Floor types: {}".format(len(wall_types), len(floor_types)))

    # 3a. Wall compound layers >= 2
    few_layers = []
    wall_def_mat = []
    for wt in wall_types:
        name = get_type_name(wt)
        lc, defs = check_compound_layers(wt)
        if lc < 2:
            few_layers.append("{} ({} layers)".format(name, lc))
        if defs:
            wall_def_mat.append("{} – layers {}".format(name, defs))
    add_check("Bygningsdele", "Wall types >= 2 layers", few_layers)

    # 3b. Floor compound structure
    no_struct = []
    for ft in floor_types:
        lc, _ = check_compound_layers(ft)
        if lc == 0:
            no_struct.append(get_type_name(ft))
    add_check("Bygningsdele", "Floor compound structure", no_struct)

    # 3c. Material assignment
    add_check("Bygningsdele", "Materials not Default (walls)", wall_def_mat)

except Exception as ex:
    report.append("  *** ERROR in building element checks: " + str(ex))

# ═══════════════════════════════════════════════════════════
# CATEGORY 4: SHEETS / ARK
# ═══════════════════════════════════════════════════════════
report.append("")
report.append(">> 4. ARK / SHEETS")
report.append("-" * 40)

try:
    sheets = FilteredElementCollector(doc).OfClass(ViewSheet).ToElements()
    report.append("  Sheets found / Ark fundet: {}".format(len(sheets)))

    no_number = []
    no_name = []
    sheet_nums = {}
    no_tb = []
    no_views = []

    for sheet in sheets:
        sid = eid(sheet)
        snum = get_param_string(sheet, BuiltInParameter.SHEET_NUMBER) or ""
        sname = get_param_string(sheet, BuiltInParameter.SHEET_NAME) or ""

        if not snum.strip():
            no_number.append(sid)
        else:
            sheet_nums.setdefault(snum.strip(), []).append(sid)

        if not sname.strip():
            no_name.append(sid + " (" + snum + ")")

        # Titleblock
        tbs = (
            FilteredElementCollector(doc, sheet.Id)
            .OfCategory(BuiltInCategory.OST_TitleBlocks)
            .WhereElementIsNotElementType()
            .ToElements()
        )
        if not tbs or len(tbs) == 0:
            no_tb.append(sid + " (" + snum + ")")

        # Views
        pvs = sheet.GetAllPlacedViews()
        if pvs is None or pvs.Count == 0:
            scheds = (
                FilteredElementCollector(doc, sheet.Id)
                .OfCategory(BuiltInCategory.OST_ScheduleGraphics)
                .ToElements()
            )
            if not scheds or len(scheds) == 0:
                no_views.append(sid + " (" + snum + ")")

    add_check("Ark", "Sheet Number filled", no_number)
    add_check("Ark", "Sheet Name filled", no_name)

    dup_sheets = []
    for num, ids in sheet_nums.items():
        if len(ids) > 1:
            dup_sheets.append("'{}' x{}".format(num, len(ids)))
    add_check("Ark", "No duplicate sheet numbers", dup_sheets)
    add_check("Ark", "Titleblock placed", no_tb)
    add_check("Ark", "Views placed on sheets", no_views, is_warning=True)

except Exception as ex:
    report.append("  *** ERROR in sheet checks: " + str(ex))

# ═══════════════════════════════════════════════════════════
# SUMMARY / OPSUMMERING
# ═══════════════════════════════════════════════════════════
header = []
header.append("=" * 60)
header.append("  MASTER QA REPORT / SAMLET KVALITETSKONTROL")
header.append("  Project / Projekt: " + doc.Title)
header.append("=" * 60)
header.append("")
header.append(">> OPSUMMERING / SUMMARY")
header.append("-" * 40)

total_pass = 0
total_fail = 0
for cat in ["Rum", "Dore/Vinduer", "Bygningsdele", "Ark"]:
    if cat in summary:
        p, f = summary[cat]
        total_pass += p
        total_fail += f
        status = "OK" if f == 0 else "!! {} ISSUES".format(f)
        header.append("  {} : {} passed, {} failed  [{}]".format(cat, p, f, status))

header.append("")
header.append("  TOTAL: {} passed, {} failed".format(total_pass, total_fail))
if total_fail == 0:
    header.append("  STATUS: ALL CHECKS PASSED")
else:
    header.append("  STATUS: {} CHECK(S) NEED ATTENTION".format(total_fail))
header.append("")

# ───────────────────────── Output ──────────────────────────
OUT = "\n".join(header + report + ["", "=" * 60, "  END OF MASTER QA REPORT", "=" * 60])
