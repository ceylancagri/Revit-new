# -*- coding: utf-8 -*-
"""
QA_Vaeg_Gulv_Loft_Check.py
============================
Dynamo Python Script Node – Wall, Floor & Ceiling Quality Assurance
Væg-, gulv- og loftkontrol / Wall, Floor & Ceiling Quality Check

Scriptname : QA_Vaeg_Gulv_Loft_Check
Date        : <DATO>
Project     : <PROJEKTNAVN>

Checks / Kontroller:
  1. All Wall types have compound structure with at least 2 layers
     (Alle vægtyper har sammensat struktur med mindst 2 lag)
  2. All Floor types have compound structure defined
     (Alle gulvtyper har sammensat struktur defineret)
  3. All Ceiling types exist and are placed
     (Alle lofttyper findes og er placerede)
  4. Materials are assigned to layers – not "Default"
     (Materialer er tildelt lag – ikke "Default")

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
    WallType,
    FloorType,
    CeilingType,
    CompoundStructure,
    ElementId,
)

# ───────────────────────── Document ────────────────────────
doc = DocumentManager.Instance.CurrentDBDocument

# ───────────────────────── Helpers ─────────────────────────
def eid(element):
    """Return element Id as string."""
    return str(element.Id.IntegerValue)


def get_type_name(elem_type):
    """Get the type name safely."""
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


def check_compound_layers(elem_type, min_layers=1):
    """
    Check compound structure of a type.
    Returns (layer_count, list_of_default_material_indices).
    Returns (0, []) if no compound structure.
    Kontrollerer sammensat struktur af en type.
    """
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
                if mat is None:
                    default_mat_indices.append(i)
                else:
                    mat_name = mat.Name if mat.Name else ""
                    # Check for "Default" or empty material name
                    # Tjek for "Default" eller tomt materialenavn
                    if mat_name.lower() in ("default", ""):
                        default_mat_indices.append(i)
        return (layer_count, default_mat_indices)
    except Exception:
        return (0, [])

# ───────────────────────── Collect types and instances ─────
wall_types = (
    FilteredElementCollector(doc)
    .OfClass(WallType)
    .ToElements()
)

floor_types = (
    FilteredElementCollector(doc)
    .OfClass(FloorType)
    .ToElements()
)

# Ceiling types – try both CeilingType class and category collector
# Lofttyper – prøv både CeilingType-klasse og kategoriopsamler
try:
    ceiling_types = (
        FilteredElementCollector(doc)
        .OfClass(CeilingType)
        .ToElements()
    )
except Exception:
    ceiling_types = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_Ceilings)
        .WhereElementIsElementType()
        .ToElements()
    )

ceiling_instances = (
    FilteredElementCollector(doc)
    .OfCategory(BuiltInCategory.OST_Ceilings)
    .WhereElementIsNotElementType()
    .ToElements()
)

# ───────────────────────── Results containers ──────────────
report_lines = []
wall_few_layers = []
wall_default_mat = []
floor_no_structure = []
floor_default_mat = []
ceiling_unplaced_types = []
ceiling_default_mat = []

# ════════════════════ 1. WALL TYPES / VÆGTYPER ═════════════
try:
    for wt in wall_types:
        name = get_type_name(wt)
        layer_count, defaults = check_compound_layers(wt, min_layers=2)
        if layer_count < 2:
            wall_few_layers.append("{} ({} layers, ID:{})".format(name, layer_count, eid(wt)))
        if defaults:
            layers_str = ", ".join([str(d) for d in defaults])
            wall_default_mat.append("{} – layer(s) {} (ID:{})".format(name, layers_str, eid(wt)))
except Exception as ex:
    report_lines.append("*** Error checking wall types: " + str(ex))

# ════════════════════ 2. FLOOR TYPES / GULVTYPER ═══════════
try:
    for ft in floor_types:
        name = get_type_name(ft)
        layer_count, defaults = check_compound_layers(ft, min_layers=1)
        if layer_count == 0:
            floor_no_structure.append("{} (ID:{})".format(name, eid(ft)))
        if defaults:
            layers_str = ", ".join([str(d) for d in defaults])
            floor_default_mat.append("{} – layer(s) {} (ID:{})".format(name, layers_str, eid(ft)))
except Exception as ex:
    report_lines.append("*** Error checking floor types: " + str(ex))

# ════════════════════ 3. CEILING TYPES / LOFTTYPER ═════════
try:
    # Find placed ceiling type IDs / Find placerede lofttype-ID'er
    placed_type_ids = set()
    for ci in ceiling_instances:
        try:
            placed_type_ids.add(ci.GetTypeId().IntegerValue)
        except Exception:
            pass

    for ct in ceiling_types:
        name = get_type_name(ct)
        if ct.Id.IntegerValue not in placed_type_ids:
            ceiling_unplaced_types.append("{} (ID:{})".format(name, eid(ct)))

        # Check materials / Tjek materialer
        layer_count, defaults = check_compound_layers(ct, min_layers=1)
        if defaults:
            layers_str = ", ".join([str(d) for d in defaults])
            ceiling_default_mat.append("{} – layer(s) {} (ID:{})".format(name, layers_str, eid(ct)))
except Exception as ex:
    report_lines.append("*** Error checking ceiling types: " + str(ex))

# ───────────────────────── Build report ────────────────────
report_lines.append("=" * 60)
report_lines.append("  QA VÆG, GULV & LOFT CHECK / WALL, FLOOR & CEILING QA")
report_lines.append("  Project / Projekt: " + doc.Title)
report_lines.append("=" * 60)
report_lines.append("")
report_lines.append("Wall types / Vægtyper: {}".format(len(wall_types)))
report_lines.append("Floor types / Gulvtyper: {}".format(len(floor_types)))
report_lines.append("Ceiling types / Lofttyper: {}".format(len(ceiling_types)))
report_lines.append("Ceiling instances / Loftforekomster: {}".format(len(ceiling_instances)))
report_lines.append("")

# 1 – Wall layers / Væglag
report_lines.append("--- 1. Wall Compound Structure / Væg Sammensat Struktur ---")
report_lines.append("  (Minimum 2 layers required / Minimum 2 lag påkrævet)")
if wall_few_layers:
    report_lines.append("  FAIL – {} wall types with fewer than 2 layers:".format(len(wall_few_layers)))
    for item in wall_few_layers:
        report_lines.append("    " + item)
else:
    report_lines.append("  PASS – All wall types have at least 2 layers.")
report_lines.append("")

# 2 – Floor structure / Gulvstruktur
report_lines.append("--- 2. Floor Compound Structure / Gulv Sammensat Struktur ---")
if floor_no_structure:
    report_lines.append("  FAIL – {} floor types with no compound structure:".format(len(floor_no_structure)))
    for item in floor_no_structure:
        report_lines.append("    " + item)
else:
    report_lines.append("  PASS – All floor types have compound structure defined.")
report_lines.append("")

# 3 – Ceiling placed / Loft placeret
report_lines.append("--- 3. Ceiling Types Placed / Lofttyper Placeret ---")
if ceiling_unplaced_types:
    report_lines.append("  WARNING – {} ceiling types not placed in model:".format(len(ceiling_unplaced_types)))
    for item in ceiling_unplaced_types:
        report_lines.append("    " + item)
else:
    report_lines.append("  PASS – All ceiling types are placed in the model.")
report_lines.append("")

# 4 – Materials / Materialer
report_lines.append("--- 4. Material Assignment / Materialetildeling ---")
report_lines.append("  (Checking for 'Default' or missing materials)")
report_lines.append("  (Kontrollerer for 'Default' eller manglende materialer)")
all_defaults = wall_default_mat + floor_default_mat + ceiling_default_mat
if all_defaults:
    report_lines.append("  FAIL – Elements with default/missing materials:")
    if wall_default_mat:
        report_lines.append("  Walls / Vægge:")
        for item in wall_default_mat:
            report_lines.append("    " + item)
    if floor_default_mat:
        report_lines.append("  Floors / Gulve:")
        for item in floor_default_mat:
            report_lines.append("    " + item)
    if ceiling_default_mat:
        report_lines.append("  Ceilings / Lofter:")
        for item in ceiling_default_mat:
            report_lines.append("    " + item)
else:
    report_lines.append("  PASS – All layers have proper materials assigned.")
report_lines.append("")

report_lines.append("=" * 60)
report_lines.append("  END OF WALL, FLOOR & CEILING CHECK")
report_lines.append("  SLUT PÅ VÆG-, GULV- & LOFTKONTROL")
report_lines.append("=" * 60)

# ───────────────────────── Output ──────────────────────────
OUT = "\n".join(report_lines)
