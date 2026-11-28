# -*- coding: utf-8 -*-
"""Le groupe « Aligner les points » dans la boîte à outils.

Copyright (C) 2026 Valérie Texier — GPL v2 ou ultérieure, voir LICENSE.
"""
import os

from qgis.core import QgsProcessingProvider
from qgis.PyQt.QtGui import QIcon

from .algorithme import AlignerPoints


class FournisseurAlignerPoints(QgsProcessingProvider):
    def loadAlgorithms(self):              # noqa: N802
        self.addAlgorithm(AlignerPoints())

    def id(self):
        return "aligner_points"

    def name(self):
        return "Aligner les points"

    def longName(self):                    # noqa: N802
        return "Aligner les points superposés"

    def icon(self):
        chemin = os.path.join(os.path.dirname(__file__), "icon.png")
        return QIcon(chemin) if os.path.isfile(chemin) else QgsProcessingProvider.icon(self)
