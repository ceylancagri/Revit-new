# -*- coding: utf-8 -*-
"""
QA_Sheets_Check.py
===================
Dynamo Python Script Node – Sheet Quality Assurance
Sheet-kvalitetskontrol / Sheet Quality Check

Scriptname : QA_Sheets_Check
Date        : <DATO>
Project     : <PROJEKTNAVN>

Checks / Kontroller:
  1. All sheets have non-empty Sheet Number and Sheet Name
     (Alle sheets har udfyldt Arknummer og Arknavn)
  2. Check for duplicate sheet numbers
     (Kontrol for dublerede arknumre)
  3. Verify titleblock is placed on sheets
     (Verificer at titelblok er placeret paa sheets)
  4. Check that views are placed on sheets (no empty sheets)
     (Kontrol for at views er placeret paa sheets)

Output: Formatted multi-line string for a Dynamo Watch node.
"""

# Imports
import clr

clr.AddReference("RevitAPI")
clr.AddReference("RevitServices")

from RevitServices.Persistence import DocumentManager
from Autodesk.Revit.DB import (
    FilteredElementCollector,
    BuiltInCategory,
    BuiltInParameter,
    ViewSheet,
    ElementId,
)

# Document
doc = DocumentManager.Instance.CurrentDBDocument

# Helpers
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

# Collect sheets
sheets = (
    FilteredElementCollector(doc)
    .OfClass(ViewSheet)
    .ToElements()
)

# Results
report_lines = []
no_number = []
no_name = []
duplicate_numbers = {}
no_titleblock = []
no_views = []

# Check each sheet
try:
    for sheet in sheets:
        sid = eid(sheet)

        # 1. Sheet Number / Arknummer
        try:
            number = get_param_string(sheet, BuiltInParameter.SHEET_NUMBER)
            if number is None or not number.strip():
                no_number.append(sid)
                number = ""
            else:
                number = number.strip()
                duplicate_numbers.setdefault(number, []).append(sid)
        except Exception as ex:
            no_number.append(sid + " (Error: " + str(ex) + ")")

        # Sheet Name / Arknavn
        try:
            name = get_param_string(sheet, BuiltInParameter.SHEET_NAME)
            if name is None or not name.strip():
                no_name.append(sid + " (Sheet: " + number + ")")
        except Exception as ex:
            no_name.append(sid + " (Error: " + str(ex) + ")")

        # 3. Titleblock check / Titelblok-kontrol
        try:
            titleblocks = (
                FilteredElementCollector(doc, sheet.Id)
                .OfCategory(BuiltInCategory.OST_TitleBlocks)
                .WhereElementIsNotElementType()
                .ToElements()
            )
            if titleblocks is None or len(titleblocks) == 0:
                no_titleblock.append(sid + " (Sheet: " + number + ")")
        except Exception as ex:
            no_titleblock.append(sid + " (Error: " + str(ex) + ")")

        # 4. Views on sheet / Views paa sheet
        try:
            placed_views = sheet.GetAllPlacedViews()
            if placed_views is None or placed_views.Count == 0:
                schedules = (
                    FilteredElementCollector(doc, sheet.Id)
                    .OfCategory(BuiltInCategory.OST_ScheduleGraphics)
                    .ToElements()
                )
                if schedules is None or len(schedules) == 0:
                    no_views.append(sid + " (Sheet: " + number + ")")
        except Exception as ex:
            no_views.append(sid + " (Error: " + str(ex) + ")")

except Exception as ex:
    report_lines.append("*** CRITICAL ERROR during sheet checks: " + str(ex))

# 2. Duplicate Numbers
dup_lines = []
dup_count = 0
for num, ids in duplicate_numbers.items():
    if len(ids) > 1:
        dup_count += len(ids)
        dup_lines.append("  Number '{}': Element IDs {}".format(num, ", ".join(ids)))

# Build report
report_lines.append("=" * 60)
report_lines.append("  QA SHEET CHECK / ARK-KVALITETSKONTROL")
report_lines.append("  Project / Projekt: " + doc.Title)
report_lines.append("=" * 60)
report_lines.append("")
report_lines.append("Total sheets found / Ark fundet i alt: {}".format(len(sheets)))
report_lines.append("")

# 1
report_lines.append("--- 1. Sheet Number & Name / Arknummer & Arknavn ---")
issues_1 = no_number + no_name
if issues_1:
    if no_number:
        report_lines.append("  FAIL - {} sheets missing Sheet Number:".format(len(no_number)))
        for item in no_number:
            report_lines.append("    Element ID: " + item)
    if no_name:
        report_lines.append("  FAIL - {} sheets missing Sheet Name:".format(len(no_name)))
        for item in no_name:
            report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS - All sheets have Number and Name filled.")
report_lines.append("")

# 2
report_lines.append("--- 2. Duplicate Sheet Numbers / Dublerede Arknumre ---")
if dup_lines:
    report_lines.append("  FAIL - {} sheets share duplicate numbers:".format(dup_count))
    for line in dup_lines:
        report_lines.append(line)
else:
    report_lines.append("  PASS - No duplicate sheet numbers found.")
report_lines.append("")

# 3
report_lines.append("--- 3. Titleblock / Titelblok ---")
if no_titleblock:
    report_lines.append("  FAIL - {} sheets without titleblock:".format(len(no_titleblock)))
    for item in no_titleblock:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS - All sheets have a titleblock placed.")
report_lines.append("")

# 4
report_lines.append("--- 4. Views on Sheets / Views paa Ark ---")
if no_views:
    report_lines.append("  WARNING - {} sheets with no views or schedules:".format(len(no_views)))
    for item in no_views:
        report_lines.append("    Element ID: " + item)
else:
    report_lines.append("  PASS - All sheets have at least one view or schedule.")
report_lines.append("")

report_lines.append("=" * 60)
report_lines.append("  END OF SHEET CHECK / SLUT PAA ARK-KONTROL")
report_lines.append("=" * 60)

# Output
OUT = "\n".join(report_lines)
