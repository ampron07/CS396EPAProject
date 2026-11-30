"""Run with: py -m unittest discover -s tests"""
import unittest
from types import SimpleNamespace

from app.traci_impacts import exact_factors, calculate_impact, SHORT_TON_TO_KG


def source(name, cas, **kwargs):
    return SimpleNamespace(substance_name=name, cas_number=cas,
                           global_climate_air=kwargs.get('climate'),
                           acidification_air=kwargs.get('acid'),
                           photochemical_oxidation_air=None,
                           human_health_particulate_air=None)


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.factors = exact_factors([
            source('CARBON DIOXIDE', '124389', climate=1.0),
            source('SULFUR DIOXIDE', '7446095', acid=1.0),
            source('NITROGEN OXIDES', 'x', acid=0.7),
        ])

    def test_co2_conversion(self):
        result = calculate_impact({'co2':100, 'so2':None, 'nox':None}, self.factors, 'global_climate_air')
        self.assertAlmostEqual(result['total'], 100*SHORT_TON_TO_KG)

    def test_null_not_zero(self):
        result = calculate_impact({'co2':None, 'so2':None, 'nox':None}, self.factors, 'global_climate_air')
        self.assertIsNone(result['total'])

    def test_zero_is_valid(self):
        self.assertEqual(calculate_impact({'co2':0, 'so2':None, 'nox':None}, self.factors, 'global_climate_air')['total'],0)

    def test_acidification_contributions(self):
        result=calculate_impact({'co2':None, 'so2':1, 'nox':2},self.factors,'acidification_air')
        self.assertAlmostEqual(result['total'], (1+2*.7)*SHORT_TON_TO_KG)

    def test_inexact_match_is_not_used(self):
        factors=exact_factors([source('NITRIC OXIDE','10102439',acid=1.07)])
        self.assertIsNone(factors['nox'])


if __name__=='__main__':
    unittest.main()
