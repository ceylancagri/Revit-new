# -*- coding: utf-8 -*-
"""
QA_Doer_Vindue_Check.py
========================
Dynamo Python Script Node – Door & Window Quality Assurance
Dør- og vindueskontrol / Door & Window Quality Check

Scriptname : QA_Doer_Vindue_Check
Date        : <DATO>
Project     : <PROJEKTNAVN>

Checks / Kontroller:
  1. All Door instances have Mark parameter filled
     (Alle dørforekomster har udfyldt Mærke-parameter)
  2. All Door instances have a valid Type
     (Alle dørforekomster har en gyldig Type)
  3. All Door types have width and height defined
     (Alle dørtyper har bredde og højde defineret)
  4. All Window instances have Mark parameter filled
     (Alle vinduesforekomster har udfyldt Mærke-parameter)
  5. All Window types have width and height defined
     (Alle vinduestyper har bredde og højde defineret)
  6. Check for thermal parameter (U-værdi / U-value) on windows
     (Kontrol for termisk parameter på vinduer)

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
)

# ───────────────────────── Document ────────────────────────
doc = DocumentManager.Instance.CurrentDBDocument

# ───────────────────────── Helpers ─────────────────────────
def eid(element):
    """Return element Id as string."""
    return str(element.Id.IntegerValue)


def get_param_string(element, bip):
    """Get a BuiltInParameter value as string, or None."""
    try:
        p = element.get_Parameter(bip)
        if p and p.HasValue:
            return p.AsString() or p.AsValueString() or ""
        return None
    except Exception:
        return None


def get_param_double(element, bip):
    """Get a BuiltInParameter value as double, or None."""
    try:
        p = element.get_Parameter(bip)
        if p and p.HasValue:
            return p.AsDouble()
        return None
    except Exception:
        return None


def lookup_param_exists(element, names):
    """Check if any parameter from a list of names exists and has a value."""
    for name in names:
        try:
            p = element.LookupParameter(name)
            if p and p.HasValue:
                return True
        except Exception:
            continue
    return False

# ───────────────────────── Collect elements ────────────────
doors = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_Doors)
    .WhereElementIsNotElementType()
    .ToElements()
)

door_types = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_Doors)
    .WhereElementIsElementType()
    .ToElements()
)

windows = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_Windows)
    .WhereElementIsNotElementType()
    .ToElements()
)

window_types = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_Windows)
    .WhereElementIsElementType()
    .ToElements()
)

# ───────────────────────── Results containers ──────────────
report_lines = []
door_no_mark = []
door_no_type = []
door_type_no_dims = []
win_no_mark = []
win_type_no_dims = []
win_no_uvalue = []

# ═══════════════════════ DOOR CHECKS / DØR-KONTROL ════════
# 1. Door instances – Mark parameter / Dør – Mærke
try:
    for d in doors:
        mark = get_param_string(d, BuiltInParameter.ALL_MODEL_MARK)
        if mark is None or not mark.strip():
            door_no_mark.append(eid(d))
except Exception as ex:
    report_lines.append("*** Error checking door marks: " + str(ex))

# 2. Door instances – valid Type / Dør – gyldig Type
try:
    for d in doors:
        type_id = d.GetTypeId()
        from Autodesk.Revit.DB import ElementId
        if type_id is None or type_id == ElementId.InvalidElementId:
            door_no_type.append(eid(d))
        else:
            dt = doc.GetElement(type_id)
            if dt is None:
                door_no_type.append(eid(d))
except Exception as ex:
    report_lines.append("*** Error checking door types: " + str(ex))

# 3. Door types – width & height / Dørtyper – bredde & højde
try:
    for dt in door_types:
        w = get_param_double(dt, BuiltInParameter.DOOR_WIDTH) or \
            get_param_double(dt, BuiltInParameter.FAMILY_WIDTH_PARAM) or \
            get_param_double(dt, BuiltInParameter.GENERIC_WIDTH)
        h = get_param_double(dt, BuiltInParameter.DOOR_HEIGHT) or \
            get_param_double(dt, BuiltInParameter.FAMILY_HEIGHT_PARAM) or \
            get_param_double(dt, BuiltInParameter.GENERIC_HEIGHT)
        type_name = ""
        try:
            tn = dt.get_Parameter(BuiltInParameter.ALL_MODEL_TYPE_NAME)
            if tn and tn.HasValue:
                type_name = tn.AsString()
        except Exception:
            type_name = eid(dt)

        if w is None or h is None or w <= 0 or h <= 0:
            door_type_no_dims.append(type_name + " (ID:" + eid(dt) + ")")
except Exception as ex:
    report_lines.append("*** Error checking door type dims: " + str(ex))

# ═══════════════════════ WINDOW CHECKS / VINDUESKONTROL ════
# 4. Window instances – Mark / Vinduer – Mærke
try:
    for w in windows:
        mark = get_param_string(w, BuiltInParameter.ALL_MODEL_MARK)
        if mark is None or not mark.strip():
            win_no_mark.append(eid(w))
except Exception as ex:
    report_lines.append("*** Error checking window marks: " + str(ex))

# 5. Window types – width & height / Vinduestyper – bredde & højde
try:
    for wt in window_types:
        w_val = get_param_double(wt, BuiltInParameter.WINDOW_WIDTH) or \
                get_param_double(wt, BuiltInParameter.FAMILY_WIDTH_PARAM) or \
                get_param_double(wt, BuiltInParameter.GENERIC_WIDTH)
        h_val = get_param_double(wt, BuiltInParameter.WINDOW_HEIGHT) or \
                get_param_double(wt, BuiltInParameter.FAMILY_HEIGHT_PARAM) or \
                get_param_double(wt, BuiltInParameter.GENERIC_HEIGHT)
        type_name = ""
        try:
            tn = wt.get_Parameter(BuiltInParameter.ALL_MODEL_TYPE_NAME)
            if tn and tn.HasValue:
                type_name = tn.AsString()
        except Exception:
            type_name = eid(wt)

        if w_val is None or h_val is None or w_val <= 0 or h_val <= 0:
            win_type_no_dims.append(type_name + " (ID:" + eid(wt) + ")")
except Exception as ex:
    report_lines.append("*** Error checking window type dims: " + str(ex))

# 6. Thermal parameter – U-værdi / U-value on window instances
#    Søger efter flere mulige parameternavne
#    Searching for multiple possible parameter names
try:
    u_value_names = [
        "U-værdi", "U-vaerdi", "U-value", "U Value",
        "Thermal Transmittance", "Heat Transfer Coefficient",
        "Uf", "Ug", "Uw",
    ]
    for w in windows:
        if not lookup_param_exists(w, u_value_names):
            # Also check on the type / Tjek også på typen
            wt = doc.GetElement(w.GetTypeId())
            if wt is None or not lookup_param_exists(wt, u_value_names):
                win_no_uvalue.append(eid(w))
except Exception as ex:
    report_lines.append("*** Error checking window U-value: " + str(ex))

# ───────────────────────── Build report ────────────────────
report_lines.append("=" * 60)
report_lines.append("  QA DØR & VINDUE CHECK / DOOR & WINDOW QA")
report_lines.append("  Project / Projekt: " + doc.Title)
report_lines.append("=" * 60)
report_lines.append("")
report_lines.append("Doors found / Døre fundet: {}".format(len(doors)))
report_lines.append("Door types / Dørtyper: {}".format(len(door_types)))
report_lines.append("Windows found / Vinduer fundet: {}".format(len(windows)))
report_lines.append("Window types / Vinduestyper: {}".format(len(window_types)))
report_lines.append("")

# 1
report_lines.append("--- 1. Door Mark / Dør Mærke ---")
if door_no_mark:
    report_lines.append("  FAIL – {} doors missing Mark:".format(len(door_no_mark)))
    for item in door_no_mark:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS – All doors have Mark filled.")
report_lines.append("")

# 2
report_lines.append("--- 2. Door Valid Type / Dør Gyldig Type ---")
if door_no_type:
    report_lines.append("  FAIL – {} doors without valid type:".format(len(door_no_type)))
    for item in door_no_type:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS – All doors have a valid type.")
report_lines.append("")

# 3
report_lines.append("--- 3. Door Type Dimensions / Dørtype Dimensioner ---")
if door_type_no_dims:
    report_lines.append("  FAIL – {} door types missing width/height:".format(len(door_type_no_dims)))
    for item in door_type_no_dims:
        report_lines.append("    " + item)
else:
    report_lines.append("  PASS – All door types have width and height.")
report_lines.append("")

# 4
report_lines.append("--- 4. Window Mark / Vindue Mærke ---")
if win_no_mark:
    report_lines.append("  FAIL – {} windows missing Mark:".format(len(win_no_mark)))
    for item in win_no_mark:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS – All windows have Mark filled.")
report_lines.append("")

# 5
report_lines.append("--- 5. Window Type Dimensions / Vinduestype Dimensioner ---")
if win_type_no_dims:
    report_lines.append("  FAIL – {} window types missing width/height:".format(len(win_type_no_dims)))
    for item in win_type_no_dims:
        report_lines.append("    " + item)
else:
    report_lines.append("  PASS – All window types have width and height.")
report_lines.append("")

# 6
report_lines.append("--- 6. Window U-value / Vindue U-værdi ---")
if win_no_uvalue:
    report_lines.append("  FAIL – {} windows without U-value parameter:".format(len(win_no_uvalue)))
    for item in win_no_uvalue[:20]:  # Limit output / Begræns output
        report_lines.append("    Element ID: " + item)
    if len(win_no_uvalue) > 20:
        report_lines.append("    ... and {} more.".format(len(win_no_uvalue) - 20))
else:
    report_lines.append("  PASS – All windows have a U-value parameter.")
report_lines.append("")

report_lines.append("=" * 60)
report_lines.append("  END OF DOOR & WINDOW CHECK / SLUT PÅ DØR- & VINDUESKONTROL")
report_lines.append("=" * 60)

# ───────────────────────── Output ──────────────────────────
OUT = "\n".join(report_lines)
