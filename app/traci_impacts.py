"""CAMPD inventory × exact TRACI 2.2 air-emission factors.

Only explicit workbook identifiers are accepted: NOx is matched to the
workbook's NITROGEN OXIDES aggregate, *not* nitric/nitrogen dioxide.
"""
from math import isfinite

SHORT_TON_TO_KG = 907.18474
TRACI_VERSION = '2.2'

# The substance identifiers below were verified in data/traci_2_2.xlsx.
POLLUTANTS = {
    'co2': ('CO₂', 'co2_mass', '124389', 'CARBON DIOXIDE'),
    'so2': ('SO₂', 'so2_mass', '7446095', 'SULFUR DIOXIDE'),
    'nox': ('NOₓ', 'nox_mass', 'x', 'NITROGEN OXIDES'),
}

# Each impact category is calculated separately, in its own unit.
CATEGORIES = {
    'global_climate_air': ('Global warming', 'kg CO₂-eq'),
    'acidification_air': ('Acidification', 'kg SO₂-eq'),
    'photochemical_oxidation_air': ('Photochemical smog', 'kg O₃-eq'),
    'human_health_particulate_air': ('Particulate health potential', 'kg PM₂.₅-eq'),
}


def exact_factors(records):
    """Build an exact pollutant -> category mapping; fail closed on duplicate records."""
    result = {}
    for code, (_, _, cas, name) in POLLUTANTS.items():
        matches = [r for r in records
                   if str(r.cas_number or '').strip().lower() == cas.lower()
                   and str(r.substance_name or '').strip().upper() == name]
        if len(matches) != 1:
            result[code] = None  # never silently substitute a similar chemical
            continue
        source = matches[0]
        result[code] = {
            'name': name, 'cas': cas,
            'factors': {category: float(getattr(source, category))
                        for category in CATEGORIES
                        if getattr(source, category, None) is not None
                        and isfinite(float(getattr(source, category)))}
        }
    return result


def calculate_impact(emissions, factors, category):
    """Return computed components, total, excluded pollutants and mass coverage.

    Null emissions remain unavailable, not zero. Zero is a valid measured value.
    Do not report an impact total if *no* valid contributions exist.
    """
    if category not in CATEGORIES:
        raise ValueError('Unknown TRACI category')
    components, excluded = [], []
    for code, (label, _, _, _) in POLLUTANTS.items():
        mass = emissions.get(code)
        factor_record = factors.get(code)
        if mass is None or not isfinite(float(mass)) or float(mass) < 0:
            excluded.append(f'{label}: missing or invalid emissions')
            continue
        factor = factor_record and factor_record['factors'].get(category)
        if factor is None:
            excluded.append(f'{label}: no verified TRACI factor for this category')
            continue
        kilograms = float(mass) * SHORT_TON_TO_KG
        components.append({
            'pollutant': label, 'code': code, 'mass_tons': float(mass),
            'mass_kg': kilograms, 'factor': factor,
            'impact': kilograms * factor,
            'substance': factor_record['name'], 'cas': factor_record['cas'],
        })
    return {'total': sum(x['impact'] for x in components) if components else None,
            'components': components, 'excluded': excluded}
