"""Presentation names verified against the June 2026 DESE directory.

Expand abbreviations and correct capitalization; never change DESE identifiers.
The directory remains authoritative for IHS 1920 / IMS 1910 and City Garden 6956.
"""
import unicodedata

DISPLAY_NAMES = {
    'Academie Lafayette Armour Ihs': 'Académie Lafayette Armour IHS',
    'Academie Lafayette Armour IHS': 'Académie Lafayette Armour IHS',
    'Academie Lafayette Armour IMS': 'Académie Lafayette Armour IMS',
    'Academie Lafayette Cherry Elem': 'Académie Lafayette Cherry Elementary',
    'Academie Lafayette Oak Elem': 'Académie Lafayette Oak Elementary',
    'City Garden Montessori Eaec': 'City Garden Montessori EAEC',
    'City Garden Montessori Ecec': 'City Garden Montessori ECEC',
    'Frontier Schl Of Excellence-M': 'Frontier School of Excellence — Middle',
    'Frontier Schl Of Excellence-U': 'Frontier School of Excellence — Upper',
    'Frontier Schl Of Innovation-M': 'Frontier School of Innovation — Middle',
    'Frontier School Of Innovation': 'Frontier School of Innovation — Elementary',
    'Frontier Stem High School': 'Frontier STEM High School',
}


def _key(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value)
                   if not unicodedata.combining(c)).casefold()


_NAMES = {_key(k): v for k, v in DISPLAY_NAMES.items()}
_NAMES.update({_key(v): v for v in DISPLAY_NAMES.values()})
_NAMES.update({_key('City Garden Montessori Elementary and Adolescent Education Center'): 'City Garden Montessori EAEC', _key('City Garden Montessori Early Childhood Education Center'): 'City Garden Montessori ECEC', _key('The Biome'): 'The Biome School', _key('Genesis School Inc.'): 'Genesis School'})
_NAMES.update({_key(v): v for v in ('Hope Leadership Academy', 'The Biome School', 'Genesis School')})


def display_names(value):
    if isinstance(value, dict):
        return {k: display_names(v) for k, v in value.items()}
    if isinstance(value, list):
        return [display_names(v) for v in value]
    return _NAMES.get(_key(value), value) if isinstance(value, str) else value
