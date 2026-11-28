# Aligner les points superposés — QGIS plugin

Draws overlapping points as a **horizontal or vertical row**, starting from an
**anchor point** at their exact location — the layout QGIS's *Point
displacement* renderer does not offer (it only has ring, concentric rings and
grid).

Compatible with QGIS 3.22 and QGIS 4. Interface in French.

![Before, ring, row](aligner_points/docs/illustration.png)

## What it does

A Processing algorithm (*Processing ▸ Toolbox ▸ Aligner les points*) produces a
copy of your point layer where each group of overlapping points is drawn as:

- an **anchor point** at the exact location (the start of the row);
- an optional thin **leader line** from the anchor;
- the points of the group, one after the other, **to the right** or
  **downwards**.

Spacing is set in **millimetres on the map**, like the native renderer: the row
keeps its look at every scale.

- The output layer **keeps the style of the source layer**, categories included.
- **Geometries are not moved** — only the drawing is. The layer stays correct
  for any analysis.
- Two fields, `_rang` (position in the row) and `_nb` (group size), drive the
  drawing. Edit `_rang` by hand to change the order of a row.

## Parameters

| Parameter | Meaning |
|---|---|
| Couche de points | The point layer |
| Tolérance de superposition | Two points closer than this distance belong to the same group |
| Direction de la rangée | Horizontal (to the right) or vertical (downwards) |
| Espacement (mm) | Gap between two points of the row, in map millimetres |
| Ranger les points selon | Optional field used to order each row (e.g. species name) |
| Point d'ancrage / Trait | Show the anchor point and the leader line, or not |

## Known limits

- **Labels** stay at the exact location; they do not follow the shifted points.
- The leader line length assumes a **projected CRS in metres** (e.g. Lambert-93).
  In geographic coordinates it is approximate.

## Installation

**From QGIS** — Plugins ▸ Manage and Install Plugins ▸ search
« Aligner les points superposés ».

**From this repository** — download the `aligner_points` folder, zip it, then
Plugins ▸ Install from ZIP.

## Licence

GPL v2 or later — see [LICENSE](LICENSE).

---

## En français

Dessine les points superposés **en ligne, horizontale ou verticale**, à partir
d'un **point d'ancrage** posé au lieu exact — ce que le rendu « Déplacement de
points » de QGIS ne propose pas (anneau, anneaux concentriques ou grille
seulement).

L'algorithme (Traitement ▸ Boîte à outils ▸ « Aligner les points ») rend une
copie de la couche, avec son style, où chaque groupe est dessiné en rangée :
ancrage, trait facultatif, puis les points à la suite. L'espacement est en
millimètres sur la carte. Les géométries ne sont pas déplacées : seul le dessin
l'est. Les champs `_rang` et `_nb` pilotent le dessin et se retouchent à la
main.

Limites : les étiquettes restent au lieu exact ; la longueur du trait suppose
une projection en mètres (Lambert-93, par exemple).

Auteure : Valérie Texier — [naturellement vôtre](https://naturellementvotre.eco/plugin-qgis/)
