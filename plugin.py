# -*- coding: utf-8 -*-
"""Point d'entrée : un fournisseur Processing, rien d'autre (comme « Liste d'espèces »).

Copyright (C) 2026 Valérie Texier — GPL v2 ou ultérieure, voir LICENSE.
"""
from qgis.core import QgsApplication

from .provider import FournisseurAlignerPoints


class AlignerPointsPlugin:
    def __init__(self):
        self.fournisseur = None

    def initProcessing(self):              # noqa: N802
        self.fournisseur = FournisseurAlignerPoints()
        QgsApplication.processingRegistry().addProvider(self.fournisseur)

    def initGui(self):                     # noqa: N802
        self.initProcessing()

    def unload(self):
        if self.fournisseur is not None:
            QgsApplication.processingRegistry().removeProvider(self.fournisseur)
            self.fournisseur = None
