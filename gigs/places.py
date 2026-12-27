"""Towns within 150 km of Gothenburg, and the distance between them.

A gig in any other town is left out by the sites that cover all of Sweden. Add a town here to
include it. The positions are from Wikidata.
"""
import math

HOME = "Göteborg"
TOWNS = {
    "Göteborg": (57.71, 11.97),
    "Mölndal": (57.65, 12.01),
    "Partille": (57.74, 12.10),
    "Mölnlycke": (57.65, 12.12),
    "Surte": (57.84, 12.02),
    "Landvetter": (57.69, 12.22),
    "Kungälv": (57.87, 11.98),
    "Lerum": (57.77, 12.27),
    "Kungsbacka": (57.49, 12.08),
    "Älvängen": (57.95, 12.12),
    "Marstrand": (57.89, 11.58),
    "Stenungsund": (58.06, 11.84),
    "Alingsås": (57.93, 12.53),
    "Skene": (57.48, 12.63),
    "Kinna": (57.50, 12.68),
    "Veddige": (57.27, 12.33),
    "Borås": (57.72, 12.95),
    "Henån": (58.23, 11.67),
    "Vårgårda": (58.03, 12.81),
    "Trollhättan": (58.28, 12.29),
    "Nossebro": (58.19, 12.72),
    "Varberg": (57.10, 12.27),
    "Lysekil": (58.28, 11.44),
    "Uddevalla": (58.35, 11.94),
    "Svenljunga": (57.50, 13.11),
    "Herrljunga": (58.08, 13.02),
    "Vänersborg": (58.37, 12.32),
    "Ullared": (57.14, 12.72),
    "Grästorp": (58.33, 12.68),
    "Kungshamn": (58.36, 11.26),
    "Vara": (58.26, 12.96),
    "Tranemo": (57.48, 13.36),
    "Ulricehamn": (57.79, 13.42),
    "Munkedal": (58.48, 11.70),
    "Hunnebostrand": (58.44, 11.30),
    "Falkenberg": (56.90, 12.50),
    "Brålanda": (58.56, 12.35),
    "Gislaved": (57.30, 13.56),
    "Falköping": (58.17, 13.56),
    "Hyltebruk": (57.00, 13.24),
    "Lidköping": (58.50, 13.15),
    "Mellerud": (58.70, 12.46),
    "Skara": (58.38, 13.43),
    "Mullsjö": (57.92, 13.88),
    "Grebbestad": (58.70, 11.25),
    "Tanumshede": (58.73, 11.32),
    "Halmstad": (56.67, 12.86),
    "Götene": (58.53, 13.48),
    "Habo": (57.91, 14.09),
    "Tidaholm": (58.18, 13.96),
    "Bankeryd": (57.86, 14.12),
    "Jönköping": (57.78, 14.17),
    "Vaggeryd": (57.49, 14.14),
    "Skövde": (58.40, 13.85),
    "Huskvarna": (57.79, 14.28),
    "Värnamo": (57.18, 14.06),
    "Strömstad": (58.94, 11.19),
    "Bengtsfors": (59.03, 12.23),
    "Laholm": (56.50, 13.04),
}


def distance(a, b=HOME):
    """Kilometres in a straight line, or None if either town is unknown."""
    if a not in TOWNS or b not in TOWNS:
        return None
    (lat_a, lon_a), (lat_b, lon_b) = (map(math.radians, TOWNS[t]) for t in (a, b))
    h = (math.sin((lat_b - lat_a) / 2) ** 2
         + math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2)
    return round(2 * 6371 * math.asin(math.sqrt(h)))


def close(a, b):
    """Whether a gig listed in both towns can be the same one, as some sites name a larger town nearby."""
    km = distance(a, b)
    return a == b or km is None or km <= 40
