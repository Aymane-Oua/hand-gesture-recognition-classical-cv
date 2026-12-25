# Audit visuel complet du dataset

**923 images inspectées individuellement sur 38 planches agrandies par voisin le plus proche.**

L'inspection utilise les silhouettes binaires présentes, à la date de cet audit. Chaque image possède une catégorie et une observation. Le fichier CSV est exhaustif.

| Catégorie | Nombre |
|---|---:|
| VALIDE | 534 |
| LABEL INCORRECT | 5 |
| SEGMENTATION INCORRECTE | 162 |
| QUALITÉ INSUFFISANTE | 199 |
| INCERTAINE | 23 |
| Total suspectes, toutes catégories hors VALIDE | 389 |

## Critères d'inspection

VALIDE signifie que le geste correspond visuellement au label et que le masque reste exploitable. De petites irrégularités peuvent être tolérées. LABEL INCORRECT signifie qu'un autre geste est clairement apparent. SEGMENTATION INCORRECTE signale une extraction incomplète ou de grandes zones parasites. QUALITÉ INSUFFISANTE signale des trous, fragments ou déformations gênants. INCERTAINE signifie que la silhouette seule ne permet pas de trancher.

Les catégories sont des décisions de revue visuelle, sujettes à confirmation humaine. Un doigt fusionné reçoit INCERTAINE lorsque le masque ne permet pas de départager un geste différent et une erreur d'extraction. La normalisation remplit souvent au moins un bord du carré 64x64. Toucher ce bord seul ne suffit donc pas à conclure à une main tronquée.

Les images ont été vues par groupe participant, session, geste, jusqu'à 30 images par planche. La galerie conserve les chemins et labels actuels, avec accès agrandi à chaque silhouette.

## Répartition par participant, session et geste

| Participant | Session | Geste | Inspectées | VALIDE | Label incorrect | Segmentation incorrecte | Qualité insuffisante | Incertaine |
|---|---|---|---:|---:|---:|---:|---:|---:|
| participant_01 | inconnue | fist | 50 | 15 | 0 | 1 | 34 | 0 |
| participant_01 | inconnue | thumbs_up | 30 | 20 | 0 | 0 | 10 | 0 |
| participant_01 | inconnue | two_fingers | 22 | 13 | 0 | 0 | 9 | 0 |
| participant_01 | session1 | fist | 25 | 18 | 0 | 5 | 0 | 2 |
| participant_01 | session1 | one_finger | 25 | 12 | 0 | 4 | 9 | 0 |
| participant_01 | session1 | open_hand | 25 | 11 | 0 | 2 | 12 | 0 |
| participant_01 | session1 | thumbs_up | 25 | 18 | 0 | 1 | 4 | 2 |
| participant_01 | session1 | two_fingers | 25 | 15 | 0 | 5 | 3 | 2 |
| participant_01 | session2 | fist | 25 | 24 | 0 | 1 | 0 | 0 |
| participant_01 | session2 | one_finger | 25 | 15 | 0 | 10 | 0 | 0 |
| participant_01 | session2 | open_hand | 25 | 21 | 0 | 1 | 2 | 1 |
| participant_01 | session2 | thumbs_up | 25 | 10 | 0 | 13 | 2 | 0 |
| participant_01 | session2 | two_fingers | 25 | 19 | 0 | 1 | 0 | 5 |
| participant_02 | session1 | fist | 30 | 17 | 0 | 3 | 10 | 0 |
| participant_02 | session1 | one_finger | 34 | 13 | 0 | 11 | 10 | 0 |
| participant_02 | session1 | open_hand | 64 | 24 | 0 | 17 | 16 | 7 |
| participant_02 | session1 | thumbs_up | 26 | 3 | 0 | 13 | 10 | 0 |
| participant_02 | session1 | two_fingers | 42 | 23 | 0 | 3 | 16 | 0 |
| participant_02 | session2 | fist | 25 | 22 | 0 | 0 | 2 | 1 |
| participant_02 | session2 | one_finger | 25 | 9 | 0 | 9 | 7 | 0 |
| participant_02 | session2 | open_hand | 25 | 14 | 0 | 6 | 5 | 0 |
| participant_02 | session2 | thumbs_up | 25 | 14 | 0 | 3 | 8 | 0 |
| participant_02 | session2 | two_fingers | 25 | 22 | 0 | 1 | 1 | 1 |
| participant_03 | session1 | fist | 25 | 24 | 0 | 1 | 0 | 0 |
| participant_03 | session1 | one_finger | 25 | 24 | 0 | 0 | 0 | 1 |
| participant_03 | session1 | open_hand | 25 | 18 | 0 | 7 | 0 | 0 |
| participant_03 | session1 | thumbs_up | 25 | 25 | 0 | 0 | 0 | 0 |
| participant_03 | session1 | two_fingers | 25 | 21 | 4 | 0 | 0 | 0 |
| participant_03 | session2 | fist | 25 | 24 | 0 | 1 | 0 | 0 |
| participant_03 | session2 | one_finger | 25 | 6 | 0 | 13 | 6 | 0 |
| participant_03 | session2 | open_hand | 25 | 5 | 0 | 10 | 10 | 0 |
| participant_03 | session2 | thumbs_up | 25 | 7 | 1 | 10 | 7 | 0 |
| participant_03 | session2 | two_fingers | 25 | 8 | 0 | 10 | 6 | 1 |

## Comparaison entre sessions

| Participant | Session | Images | Suspectes | Proportion suspecte |
|---|---|---:|---:|---:|
| participant_01 | inconnue | 102 | 54 | 52.9 % |
| participant_01 | session1 | 125 | 51 | 40.8 % |
| participant_01 | session2 | 125 | 36 | 28.8 % |
| participant_02 | session1 | 196 | 116 | 59.2 % |
| participant_02 | session2 | 125 | 44 | 35.2 % |
| participant_03 | session1 | 125 | 13 | 10.4 % |
| participant_03 | session2 | 125 | 75 | 60.0 % |

Ces taux décrivent les masques conservés et ne prouvent pas à eux seuls un effet du lieu ou de la session. Les anciennes captures à session inconnue restent dans leur propre groupe de rapport.

## Labels apparemment incorrects

- [participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175818_0006.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175818_0006.png) — Silhouette de poing fermé visible, aucun signe en V.
- [participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175820_0007.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175820_0007.png) — Silhouette de poing fermé visible, aucun signe en V.
- [participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175822_0008.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175822_0008.png) — Silhouette de poing fermé visible, aucun signe en V.
- [participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175825_0009.png](../dataset/participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175825_0009.png) — Silhouette de poing fermé visible, aucun signe en V.
- [participant_03/thumbs_up/participant_03_thumbs_up_session2_20261225_180045_0017.png](../dataset/participant_03/thumbs_up/participant_03_thumbs_up_session2_20261225_180045_0017.png) — Cinq doigts visibles en main ouverte dans la classe thumbs_up.

## Doublons et images presque identiques

Aucun doublon exact sur les 923 masques. Toutes les paires ont été comparées. Le critère de proximité est une distance de Hamming d'au plus 81 pixels sur 4096 (environ 2 %). Il ne tient pas compte d'un recalage, d'une rotation ou d'un changement d'échelle. Une proximité ne suffit pas à rendre une image invalide.
- `participant_01/two_fingers/two_fingers_002.png` et `participant_01/two_fingers/two_fingers_003.png` — 79/4096 pixels différents.

## Résultat de collecte et statut de qualité

Les quotas officiels sont atteints sur les 923 images techniquement valides. Le résultat de cet audit visuel reste À VALIDER avant l'entraînement, car les images signalées demandent une décision humaine. Les chiffres de validité visuelle ne remplacent pas les effectifs officiels et aucune image n'a été automatiquement exclue.

Les 250 images synthétiques exclues du corpus officiel ne font pas partie des 923 inspections. Aucune classe, session ou entrée du manifeste n'a été corrigée. Aucun entraînement n'a été exécuté.

[Ouvrir la galerie](audit_visuel_complet.html) · [Rapport CSV exhaustif](audit_visuel_complet.csv)
