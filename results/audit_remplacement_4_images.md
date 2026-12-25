# Audit visuel des quatre captures de remplacement

**Verdict pour le lot de remplacement — PRÊT POUR TRAINING.**

4 images VALIDE, 0 LABEL INCORRECT, 0 SEGMENTATION INCORRECTE, 0 QUALITÉ INSUFFISANTE et 0 INCERTAINE.

## Identification et provenance

La sélection compare le manifeste courant au manifeste archivé dans remplacement_4_captures_20261225_230849.zip. Les quatre anciens chemins sauvegardés ont été soustraits pour reconstituer l'inventaire après retrait. Le manifeste actuel contient exactement quatre autres chemins. Les autres lignes de cet inventaire correspondent au manifeste archivé. La sélection ne repose donc pas uniquement sur l'horodatage des noms.

Les nouvelles lignes portent origin=real et evidence=Capture webcam de cette session. Les métadonnées participant, session et geste ont été recoupées avec les dossiers et les noms complets de capture. Une référence unique existe pour chaque image.

## Résultats individuels

| N° | Participant | Session | Label actuel | Fichier exact | Catégorie | Observation |
|---:|---|---|---|---|---|---|
| 1 | participant_01 | session1 | thumbs_up | [participant_01_thumbs_up_session1_20261225_230937_0000.png](../dataset/participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_230937_0000.png) | VALIDE | Pouce nettement levé sur le côté du poing. Doigts repliés compatibles avec le geste. Silhouette continue, poignet visible, sans trou ni fragment gênant. Main exploitable dans le carré normalisé. |
| 2 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_231010_0000.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_231010_0000.png) | VALIDE | Poing fermé identifiable, silhouette continue et poignet suffisamment visible. Contour complet exploitable, sans trou ni fragment visible gênant. |
| 3 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_231013_0001.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_231013_0001.png) | VALIDE | Poing fermé incliné identifiable et raccord au poignet continu. Cadrage exploitable, sans trou ni bruit excessif visible. |
| 4 | participant_03 | session1 | fist | [participant_03_fist_session1_20261225_231017_0002.png](../dataset/participant_03/fist/participant_03_fist_session1_20261225_231017_0002.png) | VALIDE | Poing fermé identifiable et poignet visible. Léger crénelage normal à 64x64, sans découpe importante ni fragment gênant. |

Toutes les images sont PNG, lisibles, uint8 2D de dimensions 64×64, binaires 0/255 et non vides. Les silhouettes ont été examinées en taille native et agrandies par voisin le plus proche. Le CSV contient leurs chemins relatifs exacts, observations et empreintes.

La présence des doigts est appréciée selon le geste. Pour un poing et un pouce levé, plusieurs doigts sont repliés et leurs détails internes ne peuvent être vérifiés sur une silhouette pleine. Le masque est compatible visuellement avec les gestes attendus.

Le cadrage est évalué sur les PNG normalisés. Un contact avec un bord peut résulter de la normalisation du rectangle de contour à 64x64. L'examen ne montre pas de découpe importante. Les images brutes de la webcam ne sont pas disponibles dans cet audit.

## Quotas et cohérence du dataset

Le dataset contient 921 images réelles techniquement valides. Les 30 quotas de 25 images par geste et par session sont atteints. Le statut officiel de collecte est COMPLET. Les fichiers synthétiques restent exclus par le résolveur de provenance.

| Participant | Geste | Session 1 | Session 2 | Total par geste, sessions inconnues comprises |
|---|---|---:|---:|---:|
| participant_01 | fist | 25 | 25 | 100 |
| participant_01 | one_finger | 25 | 25 | 50 |
| participant_01 | two_fingers | 25 | 25 | 72 |
| participant_01 | open_hand | 25 | 25 | 50 |
| participant_01 | thumbs_up | 25 | 25 | 80 |
| participant_02 | fist | 30 | 25 | 55 |
| participant_02 | one_finger | 33 | 25 | 58 |
| participant_02 | two_fingers | 42 | 25 | 67 |
| participant_02 | open_hand | 64 | 25 | 89 |
| participant_02 | thumbs_up | 25 | 25 | 50 |
| participant_03 | fist | 25 | 25 | 50 |
| participant_03 | one_finger | 25 | 25 | 50 |
| participant_03 | two_fingers | 25 | 25 | 50 |
| participant_03 | open_hand | 25 | 25 | 50 |
| participant_03 | thumbs_up | 25 | 25 | 50 |

## Proximité des quatre images

Les six paires ont été comparées. Le seuil de proximité indicatif est 81 pixels différents sur 4096, environ 2 %, sans recalage de pose.

| Images | Pixels différents |
|---|---:|
| 1 et 2 | 1454 |
| 1 et 3 | 1531 |
| 1 et 4 | 1451 |
| 2 et 3 | 343 |
| 2 et 4 | 175 |
| 3 et 4 | 302 |

Doublons exacts — 0. Paires au seuil de proximité — 0.

## Portée et préservation

Le verdict visuel porte sur les quatre remplacements examinés, avec vérification des quotas sur le dataset actuel. Les autres images du corpus ne sont pas réinspectées dans ce rapport.

Les quatre fichiers, les autres images et le manifeste ont été lus uniquement. Leurs chemins et empreintes globaux sont identiques avant et après la création des rapports. Les scripts n'ont pas été modifiés et aucun entraînement n'a été exécuté. Seuls les trois livrables demandés ont été créés.

[Galerie visuelle](audit_remplacement_4_images.html) · [CSV détaillé](audit_remplacement_4_images.csv)
