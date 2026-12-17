"""Procedural painter for the site's background artwork.

The layers, bottom up:

* ``core``: noise, colour helpers and the pinhole camera;
* ``sky``: skies, clouds, haze and smoke;
* ``terrain``: the heightfield ground renderer;
* ``sdf``: the signed-distance raymarcher for buildings and machines;
* ``props``, ``built`` and ``monuments``: the model library;
* ``render``: composites the ground, models and water;
* ``post``: the painterly finishing pass and the SVG wrapper (WebP inside ``<svg>``).

``scenes`` holds the scene archetypes, and ``scripts/paint_art.py`` maps every artwork file to one of them.
Requires numpy and Pillow (``python -m pip install -r scripts/requirements-art.txt``).
"""
