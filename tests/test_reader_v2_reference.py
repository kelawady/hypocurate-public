"""Reader version 2, reference values (owner, 2026-11-28): which Marsh entry a record's material takes. Alloys by exact
name only; an element by its name or symbol; a commercially pure grade (99% or more of one element, as the record
states it) mapped to the element's entry or its commercially pure grade (aluminium: ALUMINUM, 1100). Made-up text."""
import pytest

from hypocurate import profiles as P
from hypocurate.reader.v2 import reference as RF

PROFILE = P.load("spall_strength_v2")


@pytest.mark.parametrize("material, others, entry", [
    ("1100-O aluminum", [], "ALUMINUM, 1100"),
    ("AZ31B-4E", [], "MAGNESIUM, AZ31B"),
    ("304 stainless steel", [], "STEEL, 304"),
    ("6061-20", ["Al: 97.9 wt%"], "ALUMINUM, 6061"),
    ("Cu", [], "COPPER"),
    ("vanadium", ["cut from a plate of vanadium of 99.38% purity"], "VANADIUM"),
    ("pure annealed polycrystalline nickel", [], "NICKEL"),
])
def test_exact_names(material, others, entry):
    m = RF.match(material, others, PROFILE)
    assert (m.marsh_name, m.kind) == (entry, RF.EXACT)


@pytest.mark.parametrize("material, others, entry, element, purity", [
    ("aluminum AD1", ["The aluminum AD1 contains wt % Al: 99.3; Fe: 0.3; Si: 0.3"], "ALUMINUM, 1100", "Al", 99.3),
    ("magnesium Mg95", ["cast magnesium which contains wt % Mg: 99.95; Fe: 0.0004"], "MAGNESIUM", "Mg", 99.95),
    ("1060", ["commercially pure aluminum (99.6%)"], "ALUMINUM, 1100", "Al", 99.6),
    ("Pure", ["ultrapure polycrystalline aluminum (99.9998% Al)"], "ALUMINUM, 1100", "Al", 99.9998),
    ("[100]", ["single-crystal Al (99.999% pure)"], "ALUMINUM, 1100", "Al", 99.999),
    ("Mo plate", ["99.95 wt% Mo"], "MOLYBDENUM", "Mo", 99.95),
    ("aluminium sheet", ["Al: 99.0 wt%"], "ALUMINUM, 1100", "Al", 99.0),                 # 99% exactly
    ("OFHC copper", ["oxygen-free high-conductivity copper, 99.99% Cu"], "COPPER", "Cu", 99.99),   # an acronym, not a formula
])
def test_commercially_pure_grades_are_mapped(material, others, entry, element, purity):
    m = RF.match(material, others, PROFILE)
    assert (m.marsh_name, m.kind, m.element) == (entry, RF.MAPPED, element)
    assert m.purity == pytest.approx(purity)


@pytest.mark.parametrize("material, others", [
    ("304L", []),                                          # another alloy: no borrowing from STEEL, 304
    ("Al 5083", ["Al 94.8%"]),                             # an alloy below 99%
    ("aluminum AD1", []),                                  # purity not stated: the rule cannot be applied
    ("pure aluminum", ["chosen because it is commercially pure"]),   # no number
    ("CuAg (Cu-24 wt. %Ag)", ["99.99% Cu"]),               # names another element
    ("Fe (Q235)", []),
    ("bimetal", ["99.9% Cu", "99.9% Ni"]),                 # two elements
    ("Ni3Al", ["99.9% Ni"]),                               # a formula naming another element
    ("titanium", ["99.6% Ti"]),
    ("aluminium sheet", ["Al: 98.9 wt%"]),                 # just below 99%                            # an element Marsh covers but the table does not transcribe
    (None, []),
])
def test_no_reference_value(material, others):
    assert RF.match(material, others, PROFILE) is None


def test_values_for_a_match():
    m = RF.match("aluminum AD1", ["wt % Al: 99.3"], PROFILE)
    assert RF.values_for(m, PROFILE) == {"initial_density": ("2.712", "g/cm³", 165),
                                         "bulk_sound_speed": ("5.38", "km/s", 165)}
    assert "bulk_sound_speed" not in RF.values_for(RF.match("Fe", [], PROFILE), PROFILE)   # iron: no c0 printed
