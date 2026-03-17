# Dynamo QA-scripts til Centraltandklinikken

## Oversigt

Disse Python-scripts er beregnet til brug i Dynamo for Revit. De udforer automatiserede kvalitetskontroller paa Revit-modellen i projektforslagsfasen.

## Scripts

| Script | Kontrollerer |
|--------|-------------|
| `QA_Rum_Check.py` | Rum: navn, nummer, areal, upper limit, room bounding, dubletter |
| `QA_Doer_Vindue_Check.py` | Doere og vinduer: mark, type, dimensioner, U-vaerdi |
| `QA_Vaeg_Gulv_Loft_Check.py` | Vaegtyper, gulvtyper, lofttyper: lagopbygning, materialer |
| `QA_Sheets_Check.py` | Sheets: nummer, navn, titelblok, placerede views |
| `QA_Master_Check.py` | Koerer ALLE ovenstaaende kontroller og giver en samlet rapport |

## Saadan bruger du scripts i Dynamo

1. Aabn Revit og aabn dit projekt
2. Aabn Dynamo (fanen Manage > Dynamo)
3. Opret en ny Dynamo-graf
4. Tilfoej en **Python Script** node (soeg efter "Python Script" i biblioteket)
5. Dobbeltklik paa Python Script-noden for at aabne editoren
6. Kopier indholdet af det oenskede `.py` script og indsaet det i editoren
7. Klik **Run** i Dynamo
8. Tilslut en **Watch** node til outputtet for at se rapporten

### Anbefaling
Start med `QA_Master_Check.py` for at faa et samlet overblik. Brug derefter de individuelle scripts for mere detaljerede rapporter.

## Saadan laeser du resultaterne

- **PASS** = Kontrollen er bestaaet. Ingen problemer fundet.
- **FAIL** = Der er fundet fejl. Element IDs vises saa du kan finde dem i Revit (brug "Select by ID").
- **WARNING** = Ikke noedvendigvis en fejl, men boer tjekkes manuelt.

Hvert fejlet element vises med sit Element ID. Du kan finde elementet i Revit ved:
1. Fanen Manage > Inquiry > Select by ID
2. Indtast Element ID
3. Klik "Show"

## Kompatibilitet

- Revit 2021, 2022, 2023, 2024, 2025
- Dynamo 2.x (IronPython 2.7)
- CeilingType-klassen kraever Revit 2022+. Scriptet haandterer aeldre versioner automatisk.

## Tilpasning

Du kan tilpasse scripts til jeres projekt:
- Aendr `min_layers` vaerdien i vaeg-tjekket hvis I har enkeltlags-vaegge
- Tilfoej flere U-vaerdi parameternavne i `u_value_names` listen
- Tilfoej ekstra parameternavne der skal tjekkes
