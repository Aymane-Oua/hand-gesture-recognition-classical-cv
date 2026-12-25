# Audit visuel approfondi des 24 nouvelles captures

**Verdict — NON PRÊT POUR TRAINING.**

20 images classées VALIDE, 3 QUALITÉ INSUFFISANTE et 1 INCERTAINE. Aucun label définitivement incorrect ni défaut classé SEGMENTATION INCORRECTE n'a été confirmé dans ce lot. Les trois images de qualité insuffisante ont un cadrage ou un contour inférieur qui demande une décision humaine.

## Identification par provenance

La sélection repose sur une comparaison d'inventaire. La sauvegarde provenance_avant_synchronisation_20261225_193807.csv a été vérifiée par son SHA-256 163212aaf01b7e2d4768dad544fd54cc73b79c40453c1589a81e034184898f64. L'inventaire synchronisé de 1147 références a été reconstruit à partir de cette sauvegarde, des 25 retraits et des 34 ajouts listés dans rapport_synchronisation_manifest.md. Les références du manifeste actuel contiennent exactement 24 chemins supplémentaires.

Les 1113 anciennes lignes conservées correspondent aux informations de la sauvegarde. Les 34 chemins ajoutés lors de la synchronisation restent présents. Chacune des 24 nouvelles lignes indique origin=real et evidence=Capture webcam de cette session. Leur participant, session, geste et fichier ont été recoupés avec le dossier et le nom horodaté. Les sept effectifs du plan de collecte sont retrouvés exactement. Les noms de fichiers n'ont donc pas été utilisés seuls pour sélectionner les images.

## Contrôles techniques et revue visuelle

24 PNG lisibles, uint8 2D 64×64, pixels exclusivement 0/255 et au moins un pixel blanc. Les 24 références sont uniques. La validité technique a été contrôlée séparément de la catégorie visuelle.

Toutes les silhouettes ont été vues agrandies par voisin le plus proche. Les cas 5, 13, 14, 15, 19, 21 et 24 ont aussi été examinés à un agrandissement plus fort pour préciser les doigts, les trous et le contour. Les images sans défaut gênant gardent VALIDE, même avec une petite irrégularité périphérique. Un bord touché après normalisation ne prouve pas, à lui seul, un cadrage tronqué. Sans image brute, une main fusionnée ou très compacte ne permet pas toujours de distinguer la pose réelle d'un défaut d'extraction.

| Catégorie | Nombre |
|---|---:|
| VALIDE | 20 |
| LABEL INCORRECT | 0 |
| SEGMENTATION INCORRECTE | 0 |
| QUALITÉ INSUFFISANTE | 3 |
| INCERTAINE | 1 |

Le terme incorrectes regroupe ici les catégories LABEL INCORRECT et SEGMENTATION INCORRECTE, soit 0 image. Les 3 images de qualité insuffisante et l'image incertaine demandent néanmoins une revue avant l'entraînement.

## Répartition par participant, session et geste

| Participant | Session | Geste | Inspectées | Valides | Qualité insuffisante | Incertaines |
|---|---|---|---:|---:|---:|---:|
| participant_01 | session1 | one_finger | 4 | 4 | 0 | 0 |
| participant_01 | session1 | thumbs_up | 1 | 0 | 0 | 1 |
| participant_01 | session2 | two_fingers | 2 | 2 | 0 | 0 |
| participant_02 | session1 | thumbs_up | 1 | 1 | 0 | 0 |
| participant_02 | session2 | thumbs_up | 1 | 1 | 0 | 0 |
| participant_03 | session1 | fist | 11 | 8 | 3 | 0 |
| participant_03 | session1 | two_fingers | 4 | 4 | 0 | 0 |

## Liste exhaustive des images

| N° | Participant | Session | Geste actuel | Fichier | Catégorie | Observation |
|---:|---|---|---|---|---|---|
| 1 | participant_01 | session1 | one_finger | [participant_01_one_finger_session1_20261225_200103_0000.png](../dataset/participant_01/one_finger/participant_01_one_finger_session1_20261225_200103_0000.png) | VALIDE | Un doigt levé distinct, paume et poignet continus, masque exploitable. |
| 2 | participant_01 | session1 | one_finger | [participant_01_one_finger_session1_20261225_200107_0001.png](../dataset/participant_01/one_finger/participant_01_one_finger_session1_20261225_200107_0001.png) | VALIDE | Un doigt levé distinct, paume et poignet continus, masque exploitable. |
| 3 | participant_01 | session1 | one_finger | [participant_01_one_finger_session1_20261225_200109_0002.png](../dataset/participant_01/one_finger/participant_01_one_finger_session1_20261225_200109_0002.png) | VALIDE | Un doigt levé distinct, paume et poignet continus, masque exploitable. |
| 4 | participant_01 | session1 | one_finger | [participant_01_one_finger_session1_20261225_200113_0003.png](../dataset/participant_01/one_finger/participant_01_one_finger_session1_20261225_200113_0003.png) | VALIDE | Un doigt levé distinct, paume et poignet continus, masque exploitable. Très proche de l'image 5 au label différent, voir comparaison des paires. |
| 5 | participant_01 | session1 | thumbs_up | [participant_01_thumbs_up_session1_20261225_200119_0004.png](../dataset/participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_200119_0004.png) | INCERTAINE | La forme est visuellement compatible avec un index levé et presque identique à l'image 4 de classe one_finger (41 pixels différents). La silhouette seule ne permet pas de confirmer thumbs_up. |
| 6 | participant_01 | session2 | two_fingers | [participant_01_two_fingers_session2_20261225_200312_0000.png](../dataset/participant_01/two_fingers/participant_01_two_fingers_session2_20261225_200312_0000.png) | VALIDE | Deux doigts levés distincts, silhouette en V reconnaissable et contour exploitable. |
| 7 | participant_01 | session2 | two_fingers | [participant_01_two_fingers_session2_20261225_200315_0001.png](../dataset/participant_01/two_fingers/participant_01_two_fingers_session2_20261225_200315_0001.png) | VALIDE | Deux doigts levés distincts, silhouette en V reconnaissable et contour exploitable. |
| 8 | participant_02 | session1 | thumbs_up | [participant_02_thumbs_up_session1_20261225_200359_0000.png](../dataset/participant_02/thumbs_up/participant_02_thumbs_up_session1_20261225_200359_0000.png) | VALIDE | Pouce latéral levé et doigts repliés reconnaissables, silhouette exploitable. |
| 9 | participant_02 | session2 | thumbs_up | [participant_02_thumbs_up_session2_20261225_200430_0000.png](../dataset/participant_02/thumbs_up/participant_02_thumbs_up_session2_20261225_200430_0000.png) | VALIDE | Pouce latéral levé et doigts repliés reconnaissables, silhouette exploitable. |
| 10 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200510_0000.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200510_0000.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 11 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200514_0001.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200514_0001.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 12 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200518_0002.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200518_0002.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 13 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200524_0003.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200524_0003.png) | QUALITÉ INSUFFISANTE | Volume compact occupant environ 73 % du carré. Poignet non identifiable et cadrage très serré, contour complet de la main difficile à confirmer. |
| 14 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200528_0004.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200528_0004.png) | QUALITÉ INSUFFISANTE | Poing très compact occupant environ 71 % du carré, poignet mal défini et contour inférieur profondément découpé. |
| 15 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200533_0005.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200533_0005.png) | QUALITÉ INSUFFISANTE | Poing très compact, poignet mal défini, trou/découpe en croissant et fine bande blanche au bord inférieur. |
| 16 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200535_0006.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200535_0006.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 17 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200537_0007.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200537_0007.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 18 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200541_0008.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200541_0008.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 19 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200545_0009.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200545_0009.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 20 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_200550_0010.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_200550_0010.png) | VALIDE | Poing fermé reconnaissable, contour de main et poignet suffisamment continus. |
| 21 | participant_03 | session1 | two_fingers | [participant_03_two_fingers_session1_20261225_200559_0011.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_200559_0011.png) | VALIDE | Deux doigts levés distincts, silhouette en V reconnaissable et contour exploitable. |
| 22 | participant_03 | session1 | two_fingers | [participant_03_two_fingers_session1_20261225_200602_0012.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_200602_0012.png) | VALIDE | Deux doigts levés distincts, silhouette en V reconnaissable et contour exploitable. |
| 23 | participant_03 | session1 | two_fingers | [participant_03_two_fingers_session1_20261225_200604_0013.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_200604_0013.png) | VALIDE | Deux doigts levés distincts, silhouette en V reconnaissable et contour exploitable. |
| 24 | participant_03 | session1 | two_fingers | [participant_03_two_fingers_session1_20261225_200608_0014.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_200608_0014.png) | VALIDE | Deux doigts levés distincts, silhouette en V reconnaissable et contour exploitable. |

Les chemins complets relatifs à dataset, les preuves du manifeste et les empreintes individuelles sont disponibles dans le CSV et la galerie.

## Images presque identiques

Les 276 paires du lot ont été comparées pixel par pixel. Aucun doublon exact. Une seule paire diffère d'au plus 81 pixels sur 4096, seuil fort de proximité d'environ 2 %. Deux autres paires sont candidates au seuil exploratoire de 5 % (204 pixels). Les différences de position ou de rotation ne sont pas recalées.

| Images | Pixels différents | Pourcentage | IoU | Analyse |
|---|---:|---:|---:|---|
| 4 et 5 | 41 | 1.00 % | 0.9618 | Labels différents one_finger / thumbs_up, geste de l'image 5 à confirmer. |
| 6 et 22 | 161 | 3.93 % | 0.8812 | Même geste, variation visible de pose ou de contour. Proximité à vérifier, aucun doublon exact. |
| 12 et 19 | 162 | 3.96 % | 0.9289 | Même geste, variation visible de pose ou de contour. Proximité à vérifier, aucun doublon exact. |

La paire 4/5 partage environ 96 % d'intersection sur union de premier plan. Le geste de la capture 5 reste INCERTAINE. Aucune réattribution automatique n'est déduite de cette proximité.

## Décision attendue

Confirmer le geste de l'image 5. Examiner le cadrage et le poignet des images 13, 14 et 15 avant de décider de les garder ou de les collecter à nouveau. Les 20 autres images de ce lot sont visuellement exploitables selon cet audit. Le présent verdict porte sur ces 24 ajouts et ne remplace pas les décisions encore en attente d'un audit antérieur sur le reste du corpus.

Les 921 images réelles du dataset et leurs labels sont conservés dans l'état observé. Aucune image ni entrée de manifeste n'a été modifiée, déplacée, renommée ou supprimée. Les scripts n'ont pas été modifiés. Seuls ce rapport, le CSV et la galerie sont créés. Les noms et empreintes du dataset, manifeste compris, sont identiques avant et après la génération. Aucun entraînement n'a été lancé.

[Galerie des 24 images](audit_visuel_24_nouvelles.html) · [CSV exhaustif](audit_visuel_24_nouvelles.csv)
