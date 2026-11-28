# -*- coding: utf-8 -*-
"""
Aligner les points superposés — algorithme pour la boîte à outils QGIS.

Copyright (C) 2026 Valérie Texier — GPL v2 ou ultérieure, voir LICENSE.

CE QUI MANQUAIT
    Le rendu « Déplacement de points » de QGIS écarte les points superposés en
    anneau, en anneaux concentriques ou en grille, autour d'un point central.
    Il ne sait pas les mettre EN LIGNE. Or sur une carte d'inventaire, une
    rangée horizontale (ou une colonne) partant du lieu exact se lit mieux :
    on voit d'un coup d'œil combien d'espèces, et dans quel ordre.

CE QU'IL FAIT
    Il rend une copie de la couche, avec son style, où chaque groupe de points
    superposés est dessiné en ligne :
      • un point d'ancrage au lieu exact (le « début de ligne ») ;
      • un trait fin qui part de l'ancrage ;
      • les points du groupe à la suite, à intervalle régulier.
    Les écarts sont en MILLIMÈTRES SUR LA CARTE, comme dans le rendu natif :
    la rangée garde la même allure à toutes les échelles. Les géométries ne
    sont pas déplacées : seul le dessin l'est, la couche reste juste.

    Deux champs sont ajoutés : « _rang » (place dans la rangée, 1 = premier
    après l'ancrage) et « _nb » (taille du groupe). Ce sont eux qui pilotent le
    dessin ; on peut les retoucher à la main pour changer l'ordre.
"""
from qgis.core import (QgsFeature, QgsField, QgsFields,
                       QgsGeometryGeneratorSymbolLayer, QgsLineSymbol,
                       QgsProcessingAlgorithm, QgsProcessingException,
                       QgsProcessingLayerPostProcessorInterface,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterDistance,
                       QgsProcessingParameterEnum,
                       QgsProcessingParameterFeatureSink,
                       QgsProcessingParameterField,
                       QgsProcessingParameterFeatureSource,
                       QgsProcessingParameterNumber, QgsProperty,
                       QgsRenderContext, QgsSimpleMarkerSymbolLayer,
                       QgsSpatialIndex, QgsSymbolLayer, QgsUnitTypes)
from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtGui import QColor

# QGIS 4 (Qt6) : énumérations scopées et QMetaType. On accepte les deux formes,
# comme l'extension « Liste d'espèces ».
try:
    from qgis.PyQt.QtCore import QMetaType
    T_ENTIER = QMetaType.Type.Int
except Exception:                           # noqa: BLE001
    from qgis.PyQt.QtCore import QVariant
    T_ENTIER = QVariant.Int


def _enum(chemins):
    """Première valeur d'énumération qui existe parmi des chemins « A.B.C »."""
    import qgis.core as qc
    for chemin in chemins:
        objet = qc
        for morceau in chemin.split("."):
            objet = getattr(objet, morceau, None)
            if objet is None:
                break
        if objet is not None:
            return objet
    raise AttributeError(chemins[0])


SOURCE_POINTS = _enum(["Qgis.ProcessingSourceType.VectorPoint", "QgsProcessing.TypeVectorPoint"])
NOMBRE_REEL = _enum(["Qgis.ProcessingNumberParameterType.Double", "QgsProcessingParameterNumber.Double"])
INSERTION_RAPIDE = _enum(["QgsFeatureSink.Flag.FastInsert", "QgsFeatureSink.FastInsert"])

try:                                        # QGIS ≥ 3.30 / QGIS 4
    from qgis.core import Qgis
    _MM = Qgis.RenderUnit.Millimeters
except Exception:                           # noqa: BLE001
    _MM = QgsUnitTypes.RenderMillimeters


def _prop(nom):
    """Identifiant d'une propriété de couche de symbole, QGIS 3 comme 4."""
    enum = getattr(QgsSymbolLayer, "Property", None)
    if enum is not None and hasattr(enum, nom):
        return getattr(enum, nom)
    return getattr(QgsSymbolLayer, "Property" + nom)


DIRECTIONS = ["Horizontale (vers la droite)", "Verticale (vers le bas)"]
CHAMP_RANG, CHAMP_NB = "_rang", "_nb"


class _Stylage(QgsProcessingLayerPostProcessorInterface):
    """Pose le style sur la couche produite, une fois chargée dans le projet."""

    instance = None

    def __init__(self, renderer, espacement, vertical, ancre, trait, m_par_mm_echelle1,
                 id_source=None):
        super().__init__()
        self.id_source = id_source
        self.renderer = renderer
        self.esp = float(espacement)
        self.vertical = vertical
        self.ancre = ancre
        self.trait = trait
        self.k = m_par_mm_echelle1          # unités carte par mm, à l'échelle 1:1

    def postProcessLayer(self, layer, context, feedback):     # noqa: N802
        if self.renderer is None:
            return
        r = self.renderer.clone()
        decal = ('if("{nb}" > 1, coalesce("{rg}", 0) * {e}, 0)'
                 .format(nb=CHAMP_NB, rg=CHAMP_RANG, e=self.esp))
        if self.vertical:
            expr_off = "concat('0,', to_string({}))".format(decal)
        else:
            expr_off = "concat(to_string({}), ',0')".format(decal)
        groupe = '"{nb}" > 1 and "{rg}" = 1'.format(nb=CHAMP_NB, rg=CHAMP_RANG)
        longueur = '"{nb}" * {e} * @map_scale * {k}'.format(nb=CHAMP_NB, e=self.esp, k=self.k)
        if self.vertical:
            fin = "translate($geometry, 0, -({}))".format(longueur)
        else:
            fin = "translate($geometry, {}, 0)".format(longueur)

        for sym in r.symbols(QgsRenderContext()):
            # 1. chaque couche existante du symbole est décalée selon son rang
            for i in range(sym.symbolLayerCount()):
                sl = sym.symbolLayer(i)
                if hasattr(sl, "setOffsetUnit"):
                    sl.setOffsetUnit(_MM)
                sl.setDataDefinedProperty(_prop("Offset"), QgsProperty.fromExpression(expr_off))
            # 2. le trait, dessiné sous les points, depuis l'ancrage
            if self.trait:
                gg = QgsGeometryGeneratorSymbolLayer.create({
                    "geometryModifier": "if({g}, make_line($geometry, {f}), NULL)".format(g=groupe, f=fin),
                    "SymbolType": "Line"})
                ligne = QgsLineSymbol.createSimple({"color": "60,60,60", "width": "0.25"})
                gg.setSubSymbol(ligne)
                sym.insertSymbolLayer(0, gg)
            # 3. l'ancrage, au lieu exact, seulement pour le 1er point du groupe
            if self.ancre:
                a = QgsSimpleMarkerSymbolLayer()
                a.setSize(1.8)
                a.setSizeUnit(_MM)
                a.setColor(QColor(30, 30, 30))
                a.setStrokeColor(QColor(255, 255, 255))
                a.setDataDefinedProperty(_prop("LayerEnabled"), QgsProperty.fromExpression(groupe))
                sym.appendSymbolLayer(a)
        layer.setRenderer(r)
        layer.triggerRepaint()
        # LA COUCHE D'ORIGINE EST MASQUÉE (28/11/2026, retour cliente : « un
        # point qu'on ne peut pas bouger ni savoir d'où il vient »). La couche
        # produite est une COPIE : laissée visible, l'originale dessinait ses
        # points au lieu exact, sous l'ancrage, et ils réapparaissaient dès
        # qu'on déplaçait la rangée. On la décoche, sans la supprimer.
        if self.id_source:
            try:
                from qgis.core import QgsProject
                noeud = QgsProject.instance().layerTreeRoot().findLayer(self.id_source)
                if noeud is not None:
                    noeud.setItemVisibilityChecked(False)
                    if feedback:
                        feedback.pushInfo("Couche d'origine masquée (décochée, pas supprimée) : "
                                          "la couche « Points alignés » la remplace à l'affichage.")
            except Exception as erreur:                 # noqa: BLE001
                if feedback:
                    feedback.pushInfo("La couche d'origine n'a pas pu être décochée (%s) : "
                                      "décochez-la à la main." % erreur)


class AlignerPoints(QgsProcessingAlgorithm):
    INPUT, TOLERANCE, DIRECTION, ESPACEMENT = "INPUT", "TOLERANCE", "DIRECTION", "ESPACEMENT"
    ORDRE, ANCRE, TRAIT, OUTPUT = "ORDRE", "ANCRE", "TRAIT", "OUTPUT"

    def tr(self, s):
        return QCoreApplication.translate("AlignerPoints", s)

    def createInstance(self):                                   # noqa: N802
        return AlignerPoints()

    def name(self):
        return "aligner_points_superposes"

    def displayName(self):                                      # noqa: N802
        return "Aligner les points superposés"

    def shortHelpString(self):                                  # noqa: N802
        return ("Dessine les points superposés en ligne, horizontale ou verticale, à partir "
                "d'un point d'ancrage posé au lieu exact — là où le rendu « Déplacement de "
                "points » ne propose qu'anneau ou grille.<br><br>"
                "<b>Tolérance</b> : deux points plus proches que cette distance sont dans le même "
                "groupe.<br><b>Espacement</b> : entre deux points de la rangée, en millimètres sur "
                "la carte (la rangée garde son allure à toutes les échelles).<br><b>Ordre</b> : un "
                "champ facultatif pour ranger les points (par exemple le nom d'espèce).<br><br>"
                "La couche produite garde le style de la couche d'origine. Les géométries ne sont "
                "pas déplacées : seul le dessin l'est. Les champs « _rang » et « _nb » pilotent le "
                "dessin et peuvent être retouchés à la main.<br><br>"
                "<b>La couche d'origine est décochée</b> à la fin du traitement : la couche produite "
                "en est une copie, et les deux ensemble dessineraient chaque point deux fois. "
                "<b>Pour déplacer une rangée</b>, sélectionnez ensemble tous les points du groupe (ils "
                "sont au même endroit, sous l'ancrage) et déplacez-les d'un bloc : chaque point est "
                "dessiné à partir de sa propre position.")

    def initAlgorithm(self, config=None):                       # noqa: N802
        self.addParameter(QgsProcessingParameterFeatureSource(
            self.INPUT, "Couche de points", [SOURCE_POINTS]))
        self.addParameter(QgsProcessingParameterDistance(
            self.TOLERANCE, "Tolérance de superposition", 1.0, self.INPUT, minValue=0.0))
        self.addParameter(QgsProcessingParameterEnum(
            self.DIRECTION, "Direction de la rangée", DIRECTIONS, defaultValue=0))
        self.addParameter(QgsProcessingParameterNumber(
            self.ESPACEMENT, "Espacement entre deux points (mm)",
            NOMBRE_REEL, 4.0, minValue=0.5))
        self.addParameter(QgsProcessingParameterField(
            self.ORDRE, "Ranger les points selon (facultatif)", parentLayerParameterName=self.INPUT,
            optional=True))
        self.addParameter(QgsProcessingParameterBoolean(
            self.ANCRE, "Point d'ancrage au début de la rangée", True))
        self.addParameter(QgsProcessingParameterBoolean(
            self.TRAIT, "Trait entre l'ancrage et la rangée", True))
        self.addParameter(QgsProcessingParameterFeatureSink(
            self.OUTPUT, "Points alignés", SOURCE_POINTS))

    def processAlgorithm(self, parameters, context, feedback):  # noqa: N802
        source = self.parameterAsSource(parameters, self.INPUT, context)
        if source is None:
            raise QgsProcessingException("Couche de points introuvable.")
        couche = self.parameterAsVectorLayer(parameters, self.INPUT, context)
        tol = self.parameterAsDouble(parameters, self.TOLERANCE, context)
        vertical = self.parameterAsEnum(parameters, self.DIRECTION, context) == 1
        esp = self.parameterAsDouble(parameters, self.ESPACEMENT, context)
        champ_ordre = (self.parameterAsFields(parameters, self.ORDRE, context) or [None])[0]
        ancre = self.parameterAsBool(parameters, self.ANCRE, context)
        trait = self.parameterAsBool(parameters, self.TRAIT, context)

        champs = QgsFields(source.fields())
        for nom in (CHAMP_RANG, CHAMP_NB):
            if champs.indexOf(nom) < 0:
                champs.append(QgsField(nom, T_ENTIER))
        sink, dest = self.parameterAsSink(parameters, self.OUTPUT, context, champs,
                                          source.wkbType(), source.sourceCrs())

        # --- lecture et regroupement (union-find sur un index spatial)
        entites, index = {}, QgsSpatialIndex()
        for f in source.getFeatures():
            if feedback.isCanceled():
                return {}
            if not f.hasGeometry():
                continue
            entites[f.id()] = f
            index.addFeature(f)
        parent = {i: i for i in entites}

        def racine(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for i, f in entites.items():
            p = f.geometry().centroid().asPoint()
            rect = f.geometry().boundingBox().buffered(tol)
            for j in index.intersects(rect):
                if j == i or j not in entites:
                    continue
                q = entites[j].geometry().centroid().asPoint()
                if p.distance(q) <= tol:
                    ri, rj = racine(i), racine(j)
                    if ri != rj:
                        parent[rj] = ri
        groupes = {}
        for i in entites:
            groupes.setdefault(racine(i), []).append(i)

        # --- rang dans chaque groupe, puis écriture
        n_groupes = 0
        for ids in groupes.values():
            if champ_ordre:
                ids.sort(key=lambda i: (str(entites[i][champ_ordre]) if entites[i][champ_ordre] is not None else "", i))
            else:
                ids.sort()
            if len(ids) > 1:
                n_groupes += 1
            for rang, i in enumerate(ids, 1):
                f = entites[i]
                nf = QgsFeature(champs)
                nf.setGeometry(f.geometry())
                attrs = f.attributes() + [None] * (champs.count() - len(f.attributes()))
                nf.setAttributes(attrs)
                nf[CHAMP_RANG] = rang
                nf[CHAMP_NB] = len(ids)
                sink.addFeature(nf, INSERTION_RAPIDE)
        feedback.pushInfo("%d groupe(s) de points superposés alignés." % n_groupes)

        # --- le style suit la couche produite
        renderer = couche.renderer().clone() if couche is not None and couche.renderer() else None
        # unités carte par mm à l'échelle 1:1 (mètres : 0,001 ; degrés : ≈ 0,001 / 111 320)
        crs = source.sourceCrs()
        k = 0.001 / 111320.0 if crs.isGeographic() else 0.001
        if context.willLoadLayerOnCompletion(dest):
            _Stylage.instance = _Stylage(renderer, esp, vertical, ancre, trait, k,
                                         couche.id() if couche is not None else None)
            context.layerToLoadOnCompletionDetails(dest).setPostProcessor(_Stylage.instance)
        return {self.OUTPUT: dest}
