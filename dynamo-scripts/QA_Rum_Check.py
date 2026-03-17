# -*- coding: utf-8 -*-
"""
QA_Rum_Check.py
===============
Dynamo Python Script Node – Room Quality Assurance
Rum-kvalitetskontrol / Room Quality Check

Scriptname : QA_Rum_Check
Date        : <DATO>
Project     : <PROJEKTNAVN>

Checks / Kontroller:
  1. All Rooms have non-empty Name and Number
     (Alle rum har udfyldt Navn og Nummer)
  2. All Rooms have Area > 0 – not unplaced/redundant
     (Alle rum har Areal > 0 – ikke uplacerede/redundante)
  3. All Rooms have Upper Limit set
     (Alle rum har Øvre Grænse sat)
  4. All Rooms have Room Bounding elements
     (Alle rum har rumbegrænsende elementer)
  5. Check for duplicate Room Numbers
     (Kontrol for dublerede rumnumre)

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
    SpatialElementBoundaryOptions,
)
from Autodesk.Revit.DB.Architecture import Room

# ───────────────────────── Document ────────────────────────
doc = DocumentManager.Instance.CurrentDBDocument

# ───────────────────────── Helpers ─────────────────────────
def eid(element):
    """Return element Id as string."""
    return str(element.Id.IntegerValue)


def safe_param_value(element, param_name):
    """Safely retrieve a parameter value by name. Returns None on failure."""
    try:
        p = element.LookupParameter(param_name)
        if p is None:
            return None
        if p.HasValue:
            return p.AsValueString() or p.AsString()
        return None
    except Exception:
        return None

# ───────────────────────── Collect rooms ───────────────────
rooms = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_Rooms)
    .WhereElementIsNotElementType()
    .ToElements()
)

# ───────────────────────── Results containers ──────────────
report_lines = []
total_rooms = len(rooms)
fail_counts = {
    "name_number": 0,
    "area": 0,
    "upper_limit": 0,
    "bounding": 0,
}
duplicate_numbers = {}

missing_name_number_ids = []
zero_area_ids = []
no_upper_limit_ids = []
no_bounding_ids = []

# ───────────────────────── Check each room ─────────────────
try:
    for room in rooms:
        rid = eid(room)

        # 1. Name and Number / Navn og Nummer
        try:
            r_name = room.get_Parameter(
                __import__("Autodesk.Revit.DB", fromlist=["BuiltInParameter"])
                .BuiltInParameter.ROOM_NAME
            )
            r_number = room.get_Parameter(
                __import__("Autodesk.Revit.DB", fromlist=["BuiltInParameter"])
                .BuiltInParameter.ROOM_NUMBER
            )
            name_val = r_name.AsString() if r_name and r_name.HasValue else ""
            number_val = r_number.AsString() if r_number and r_number.HasValue else ""

            if not name_val or not name_val.strip():
                missing_name_number_ids.append(rid + " (Name missing)")
                fail_counts["name_number"] += 1
            if not number_val or not number_val.strip():
                missing_name_number_ids.append(rid + " (Number missing)")
                fail_counts["name_number"] += 1

            # Collect numbers for duplicate check / Saml numre til dublettjek
            if number_val and number_val.strip():
                duplicate_numbers.setdefault(number_val.strip(), []).append(rid)
        except Exception as ex:
            missing_name_number_ids.append(rid + " (Error: " + str(ex) + ")")
            fail_counts["name_number"] += 1

        # 2. Area > 0 / Areal > 0
        try:
            area = room.Area  # sq feet internally
            if area is None or area <= 0:
                zero_area_ids.append(rid)
                fail_counts["area"] += 1
        except Exception as ex:
            zero_area_ids.append(rid + " (Error: " + str(ex) + ")")
            fail_counts["area"] += 1

        # 3. Upper Limit / Øvre Grænse
        try:
            upper_limit = room.get_Parameter(
                __import__("Autodesk.Revit.DB", fromlist=["BuiltInParameter"])
                .BuiltInParameter.ROOM_UPPER_LEVEL
            )
            if upper_limit is None or not upper_limit.HasValue:
                no_upper_limit_ids.append(rid)
                fail_counts["upper_limit"] += 1
            else:
                val = upper_limit.AsElementId()
                from Autodesk.Revit.DB import ElementId
                if val == ElementId.InvalidElementId:
                    no_upper_limit_ids.append(rid)
                    fail_counts["upper_limit"] += 1
        except Exception as ex:
            no_upper_limit_ids.append(rid + " (Error: " + str(ex) + ")")
            fail_counts["upper_limit"] += 1

        # 4. Room Bounding elements / Rumbegrænsende elementer
        try:
            opts = SpatialElementBoundaryOptions()
            segments = room.GetBoundarySegments(opts)
            if segments is None or segments.Count == 0:
                no_bounding_ids.append(rid)
                fail_counts["bounding"] += 1
        except Exception as ex:
            no_bounding_ids.append(rid + " (Error: " + str(ex) + ")")
            fail_counts["bounding"] += 1

except Exception as ex:
    report_lines.append("*** CRITICAL ERROR during room checks: " + str(ex))

# ───────────────────── 5. Duplicate Numbers / Dublerede numre ───────
dup_lines = []
dup_count = 0
for num, ids in duplicate_numbers.items():
    if len(ids) > 1:
        dup_count += len(ids)
        dup_lines.append("  Number '{}': Element IDs {}".format(num, ", ".join(ids)))

# ───────────────────────── Build report ────────────────────
report_lines.append("=" * 60)
report_lines.append("  QA RUM CHECK / RUM-KVALITETSKONTROL")
report_lines.append("  Project / Projekt: " + doc.Title)
report_lines.append("=" * 60)
report_lines.append("")
report_lines.append("Total rooms found / Rum fundet i alt: {}".format(total_rooms))
report_lines.append("")

# 1
report_lines.append("--- 1. Name & Number / Navn & Nummer ---")
if missing_name_number_ids:
    report_lines.append("  FAIL – {} issues found:".format(fail_counts["name_number"]))
    for item in missing_name_number_ids:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS – All rooms have Name and Number filled.")
report_lines.append("")

# 2
report_lines.append("--- 2. Area > 0 / Areal > 0 ---")
if zero_area_ids:
    report_lines.append("  FAIL – {} rooms with zero/no area:".format(fail_counts["area"]))
    for item in zero_area_ids:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS – All rooms have Area > 0.")
report_lines.append("")

# 3
report_lines.append("--- 3. Upper Limit / Øvre Grænse ---")
if no_upper_limit_ids:
    report_lines.append("  FAIL – {} rooms without Upper Limit:".format(fail_counts["upper_limit"]))
    for item in no_upper_limit_ids:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS – All rooms have Upper Limit set.")
report_lines.append("")

# 4
report_lines.append("--- 4. Room Bounding / Rumbegrænsning ---")
if no_bounding_ids:
    report_lines.append("  FAIL – {} rooms without bounding elements:".format(fail_counts["bounding"]))
    for item in no_bounding_ids:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS – All rooms have bounding elements.")
report_lines.append("")

# 5
report_lines.append("--- 5. Duplicate Numbers / Dublerede Numre ---")
if dup_lines:
    report_lines.append("  FAIL – {} rooms share duplicate numbers:".format(dup_count))
    for line in dup_lines:
        report_lines.append(line)
else:
    report_lines.append("  PASS – No duplicate room numbers found.")
report_lines.append("")

report_lines.append("=" * 60)
report_lines.append("  END OF ROOM CHECK / SLUT PÅ RUM-KONTROL")
report_lines.append("=" * 60)

# ───────────────────────── Output ──────────────────────────
OUT = "\n".join(report_lines)
