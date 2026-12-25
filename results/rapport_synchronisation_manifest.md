# Rapport de synchronisation du manifeste

**Synchronisation réussie. Tous les contrôles d'inventaire passent.**

Sauvegarde exacte — [provenance_avant_synchronisation_20261225_193807.csv](provenance_avant_synchronisation_20261225_193807.csv).
SHA-256 du manifeste avant correction et de sa sauvegarde — `163212aaf01b7e2d4768dad544fd54cc73b79c40453c1589a81e034184898f64`.
SHA-256 du manifeste synchronisé — `81c281e16ed69430f20af6e8f9f86c8d7b74385d65fe3a2c01b51a7a566f9c22`.

| Contrôle | Avant | Après |
|---|---:|---:|
| Lignes du manifeste | 1138 | 1147 |
| Références obsolètes | 25 | 0 |
| Fichiers présents non référencés | 34 | 0 |
| Images réelles valides référencées | 863 | 897 |
| Images réelles valides présentes | 897 | 897 |
| Exclusions synthétiques référencées | 250 | 250 |
| Captures réelles à session inconnue préservées | 102 | 102 |

Les 1113 lignes conservées sont identiques champ par champ. Les sessions, origines, statuts, colonnes supplémentaires et preuves existantes sont préservés. Les 25 retraits correspondent exactement au rapport autorisé. Les 34 ajouts correspondent exactement aux fichiers contrôlés dans ce rapport.

## Association des nouvelles entrées

| Participant | Session | Geste | Entrées ajoutées |
|---|---|---|---:|
| participant_01 | session1 | fist | 3 |
| participant_01 | session1 | one_finger | 5 |
| participant_01 | session1 | open_hand | 8 |
| participant_01 | session1 | thumbs_up | 6 |
| participant_01 | session1 | two_fingers | 3 |
| participant_01 | session2 | open_hand | 3 |
| participant_01 | session2 | thumbs_up | 6 |

Les nouvelles entrées reprennent les métadonnées du nom complet horodaté après comparaison au dossier. Leur statut valide décrit les contrôles techniques. Le champ evidence indique explicitement que la synchronisation ne confirme pas leur qualité visuelle.

## Contrôles après publication

- 897 images réelles admissibles référencées et chargées chacune exactement une fois.
- Zéro référence vers un fichier absent et zéro fichier de classe oublié.
- Les 34 nouvelles associations participant/session/geste correspondent aux noms et dossiers.
- Les 102 captures réelles à session inconnue conservent leurs informations. Les 250 lignes synthétiques gardent leur champ session vide. Ces 352 lignes ont été conservées intégralement.
- Les empreintes des 1147 PNG sont identiques avant et après.
- Les scripts Python contrôlés sont identiques avant et après.
- La sauvegarde existe et correspond octet pour octet au manifeste original.
- load_provenance(), verify_dataset() et load_dataset() réussissent leur lecture.

## Effectifs après synchronisation

| Participant | Session 1 | Session 2 | Session inconnue | Total réel valide |
|---|---:|---:|---:|---:|
| participant_01 | 120 | 123 | 102 | 345 |
| participant_02 | 193 | 124 | 0 | 317 |
| participant_03 | 110 | 125 | 0 | 235 |

## Anomalies restantes

Aucune anomalie de synchronisation détectée. Les images à session inconnue restent documentées comme telles.

Les quotas de collecte demeurent distincts du succès de la synchronisation. Avec le seuil de 25 images par geste et par session demandé lors du dernier audit, 23 quotas sur 30 sont atteints et 24 captures restent à collecter. Ce constat n'est pas un échec de synchronisation.

La qualité visuelle demande sa propre validation. Aucun entraînement n'a été exécuté. Le rapport attend la validation de l'utilisateur.

## Références retirées

- `participant_01/one_finger/participant_01_one_finger_session1_20261224_203451_0009.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261224_203505_0013.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261224_203602_0038.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261224_203603_0039.png`.
- `participant_01/two_fingers/participant_01_two_fingers_session2_20261225_174515_0040.png`.
- `participant_01/two_fingers/participant_01_two_fingers_session2_20261225_174520_0041.png`.
- `participant_02/one_finger/participant_02_one_finger_session1_20261225_015044_0004.png`.
- `participant_02/thumbs_up/participant_02_thumbs_up_session1_20261225_013941_0010.png`.
- `participant_02/thumbs_up/participant_02_thumbs_up_session1_20261225_014015_0046.png`.
- `participant_02/thumbs_up/participant_02_thumbs_up_session2_20261225_142853_0123.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144103_0000.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144157_0011.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144200_0012.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144201_0013.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144220_0015.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144229_0017.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144233_0018.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144234_0019.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144236_0020.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_144255_0023.png`.
- `participant_03/fist/participant_03_fist_session1_20261225_175815_0005.png`.
- `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175818_0006.png`.
- `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175820_0007.png`.
- `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175822_0008.png`.
- `participant_03/two_fingers/participant_03_two_fingers_session1_20261225_175825_0009.png`.

## Chemins ajoutés

- `participant_01/fist/participant_01_fist_session1_20261225_184734_0000.png`.
- `participant_01/fist/participant_01_fist_session1_20261225_184737_0001.png`.
- `participant_01/fist/participant_01_fist_session1_20261225_184739_0002.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184743_0003.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184746_0004.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184748_0005.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184751_0006.png`.
- `participant_01/one_finger/participant_01_one_finger_session1_20261225_184753_0007.png`.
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
- `participant_01/two_fingers/participant_01_two_fingers_session1_20261225_184759_0008.png`.
- `participant_01/two_fingers/participant_01_two_fingers_session1_20261225_184801_0009.png`.
- `participant_01/two_fingers/participant_01_two_fingers_session1_20261225_184804_0010.png`.