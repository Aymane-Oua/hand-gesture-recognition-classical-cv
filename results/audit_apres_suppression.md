# Audit quantitatif après suppression manuelle

Audit effectué le 2026-12-25 19:29:42 sur les fichiers présents.

**Statut selon le seuil demandé de 25 images par geste et par session — INCOMPLET.**

Nombre total d'images réelles techniquement valides présentes — **897**.
Quotas atteints — **23/30**.
Captures à collecter pour les quotas par session — **24**.

Cet audit applique le seuil demandé ici de 25 images par geste et par session. La validité technique exige une signature PNG, un masque 2D uint8 de dimensions 64×64, uniquement des pixels 0 ou 255 et au moins un pixel de main. Elle ne confirme pas la qualité visuelle ou l'exactitude sémantique du geste.

Les images synthétiques, les noms de gestes incohérents et les origines inconnues sont exclus. Les captures réelles sans session documentée sont comptées à part. Leur session n'est pas déduite ni réattribuée.

## Effectifs par participant

| Participant | Session 1 | Session 2 | Session inconnue | Total valide |
|---|---:|---:|---:|---:|
| participant_01 | 120 | 123 | 102 | 345 |
| participant_02 | 193 | 124 | 0 | 317 |
| participant_03 | 110 | 125 | 0 | 235 |

## Effectifs détaillés par session et geste

| Participant | Session | Geste | Images valides | Manque pour 25 | Quota |
|---|---|---|---:|---:|---|
| participant_01 | session1 | fist | 25 | 0 | ATTEINT |
| participant_01 | session1 | one_finger | 21 | 4 | NON ATTEINT |
| participant_01 | session1 | two_fingers | 25 | 0 | ATTEINT |
| participant_01 | session1 | open_hand | 25 | 0 | ATTEINT |
| participant_01 | session1 | thumbs_up | 24 | 1 | NON ATTEINT |
| participant_01 | session2 | fist | 25 | 0 | ATTEINT |
| participant_01 | session2 | one_finger | 25 | 0 | ATTEINT |
| participant_01 | session2 | two_fingers | 23 | 2 | NON ATTEINT |
| participant_01 | session2 | open_hand | 25 | 0 | ATTEINT |
| participant_01 | session2 | thumbs_up | 25 | 0 | ATTEINT |
| participant_02 | session1 | fist | 30 | 0 | ATTEINT |
| participant_02 | session1 | one_finger | 33 | 0 | ATTEINT |
| participant_02 | session1 | two_fingers | 42 | 0 | ATTEINT |
| participant_02 | session1 | open_hand | 64 | 0 | ATTEINT |
| participant_02 | session1 | thumbs_up | 24 | 1 | NON ATTEINT |
| participant_02 | session2 | fist | 25 | 0 | ATTEINT |
| participant_02 | session2 | one_finger | 25 | 0 | ATTEINT |
| participant_02 | session2 | two_fingers | 25 | 0 | ATTEINT |
| participant_02 | session2 | open_hand | 25 | 0 | ATTEINT |
| participant_02 | session2 | thumbs_up | 24 | 1 | NON ATTEINT |
| participant_03 | session1 | fist | 14 | 11 | NON ATTEINT |
| participant_03 | session1 | one_finger | 25 | 0 | ATTEINT |
| participant_03 | session1 | two_fingers | 21 | 4 | NON ATTEINT |
| participant_03 | session1 | open_hand | 25 | 0 | ATTEINT |
| participant_03 | session1 | thumbs_up | 25 | 0 | ATTEINT |
| participant_03 | session2 | fist | 25 | 0 | ATTEINT |
| participant_03 | session2 | one_finger | 25 | 0 | ATTEINT |
| participant_03 | session2 | two_fingers | 25 | 0 | ATTEINT |
| participant_03 | session2 | open_hand | 25 | 0 | ATTEINT |
| participant_03 | session2 | thumbs_up | 25 | 0 | ATTEINT |

## Nouvelles captures nécessaires

- participant_01 / session1 / one_finger — **4 nouvelles images** (21/25 présentes).
- participant_01 / session1 / thumbs_up — **1 nouvelles images** (24/25 présentes).
- participant_01 / session2 / two_fingers — **2 nouvelles images** (23/25 présentes).
- participant_02 / session1 / thumbs_up — **1 nouvelles images** (24/25 présentes).
- participant_02 / session2 / thumbs_up — **1 nouvelles images** (24/25 présentes).
- participant_03 / session1 / fist — **11 nouvelles images** (14/25 présentes).
- participant_03 / session1 / two_fingers — **4 nouvelles images** (21/25 présentes).

## Contrôles techniques et exclusions

- Fichiers contrôlés dans les classes — 1147.
- Propriétés techniques — {'valide': 1147}.
- Provenance des fichiers — {'real': 897, 'synthetic': 250}.
- Images réelles valides à session inconnue — 102.

## Synchronisation du manifeste

Références obsolètes, fichier absent du chemin indiqué — **25**.
Ces absences sont signalées sans conclure à leur cause.

- Ligne 101 — `participant_01/one_finger/participant_01_one_finger_session1_20261224_203451_0009.png`.
- Ligne 102 — `participant_01/one_finger/participant_01_one_finger_session1_20261224_203505_0013.png`.
- Ligne 112 — `participant_01/one_finger/participant_01_one_finger_session1_20261224_203602_0038.png`.
- Ligne 113 — `participant_01/one_finger/participant_01_one_finger_session1_20261224_203603_0039.png`.
- Ligne 167 — `participant_01/two_fingers/participant_01_two_fingers_session2_20261225_174515_0040.png`.
- Ligne 168 — `participant_01/two_fingers/participant_01_two_fingers_session2_20261225_174520_0041.png`.
- Ligne 476 — `participant_02/one_finger/participant_02_one_finger_session1_20261225_015044_0004.png`.
- Ligne 793 — `participant_02/thumbs_up/participant_02_thumbs_up_session1_20261225_013941_0010.png`.
- Ligne 812 — `participant_02/thumbs_up/participant_02_thumbs_up_session1_20261225_014015_0046.png`.
- Ligne 827 — `participant_02/thumbs_up/participant_02_thumbs_up_session2_20261225_142853_0123.png`.
- Ligne 890 — `participant_03/fist/participant_03_fist_session1_20261225_144103_0000.png`.
- Ligne 900 — `participant_03/fist/participant_03_fist_session1_20261225_144157_0011.png`.
- Ligne 901 — `participant_03/fist/participant_03_fist_session1_20261225_144200_0012.png`.
- Ligne 902 — `participant_03/fist/participant_03_fist_session1_20261225_144201_0013.png`.
- Ligne 903 — `participant_03/fist/participant_03_fist_session1_20261225_144220_0015.png`.
- Ligne 904 — `participant_03/fist/participant_03_fist_session1_20261225_144229_0017.png`.
- Ligne 905 — `participant_03/fist/participant_03_fist_session1_20261225_144233_0018.png`.
- Ligne 906 — `participant_03/fist/participant_03_fist_session1_20261225_144234_0019.png`.
- Ligne 907 — `participant_03/fist/participant_03_fist_session1_20261225_144236_0020.png`.
- Ligne 908 — `participant_03/fist/participant_03_fist_session1_20261225_144255_0023.png`.
- Ligne 914 — `participant_03/fist/participant_03_fist_session1_20261225_175815_0005.png`.
- Ligne 1009 — `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175818_0006.png`.
- Ligne 1010 — `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175820_0007.png`.
- Ligne 1011 — `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175822_0008.png`.
- Ligne 1012 — `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175825_0009.png`.

Fichiers présents sans entrée dans le manifeste — **34**.

- `participant_01/fist/participant_01_fist_session1_20261225_184734_0000.png`.
- `participant_01/fist/participant_01_fist_session1_20261225_184737_0001.png`.
- `participant_01/fist/participant_01_fist_session1_20261225_184739_0002.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184743_0003.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184746_0004.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184748_0005.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184751_0006.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184753_0007.png`.
- `participant_01/two_fingers/participant_01_two_fingers_session1_20261225_184759_0008.png`.
- `participant_01/two_fingers/participant_01_two_fingers_session1_20261225_184801_0009.png`.
- `participant_01/two_fingers/participant_01_two_fingers_session1_20261225_184804_0010.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184808_0011.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184811_0012.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184814_0013.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184816_0014.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184818_0015.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184821_0016.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184824_0017.png`.
- `participant_01/open_hand/participant_01_open_hand_session1_20261225_184829_0018.png`.
- `participant_01/open_hand/participant_01_open_hand_session2_20261225_185026_0000.png`.
- `participant_01/open_hand/participant_01_open_hand_session2_20261225_185029_0001.png`.
- `participant_01/open_hand/participant_01_open_hand_session2_20261225_185031_0002.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_184903_0020.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_184906_0021.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_184910_0022.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_184913_0023.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_184915_0024.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session1_20261225_184918_0025.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session2_20261225_185044_0003.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session2_20261225_185046_0004.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session2_20261225_185050_0005.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session2_20261225_185052_0006.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session2_20261225_185055_0007.png`.
- `participant_01/thumbs_up/participant_01_thumbs_up_session2_20261225_185059_0008.png`.

Les nouvelles captures non référencées sont comptées si leur origine n'est pas synthétique, si leur PNG est valide et si le nom complet identifie de manière cohérente le participant, le geste et la session. Les fichiers non référencés sans session identifiable restent à session inconnue, conformément au résolveur actuel du projet.

Autres erreurs de manifeste — **0**.


Le chargeur habituel du projet peut s'arrêter sur les références obsolètes. Cet audit lit les lignes du manifeste directement pour pouvoir compter les PNG encore présents sans corriger le manifeste.

## Fichiers invalides et structure

Aucune anomalie technique des fichiers présents ou de la structure attendue détectée.

## Préservation du dataset

Le dataset et le manifeste ont été lus uniquement. Aucun fichier supprimé n'a été recréé. Aucun entraînement n'a été exécuté. Ce rapport est le seul fichier créé. Les chemins et empreintes SHA-256 du dataset ont été comparés avant et après la rédaction.
