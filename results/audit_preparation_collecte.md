# Audit de préparation de la collecte

**Verdict — NON PRÊT pour l'ensemble des exigences demandées.**

La collecte peut afficher les silhouettes et reprendre les sept quotas. Deux fonctions indispensables au protocole demandé sont toutefois absentes du parcours de collecte actuel, à savoir la mise à jour du manifeste à chaque capture et l'annulation de la dernière capture par une touche clavier.

## État du dataset et quotas ciblés

897 images réelles techniquement valides. Le manifeste actuel est lisible et verify_dataset() ne signale aucune erreur technique.

| Participant | Session du programme | Geste | Présentes | À collecter |
|---|---|---|---:|---:|
| participant_01 | session1 | one_finger | 21 | 4 |
| participant_01 | session1 | thumbs_up | 24 | 1 |
| participant_01 | session2 | two_fingers | 23 | 2 |
| participant_02 | session1 | thumbs_up | 24 | 1 |
| participant_02 | session2 | thumbs_up | 24 | 1 |
| participant_03 | session1 | fist | 14 | 11 |
| participant_03 | session1 | two_fingers | 21 | 4 |
| Total | | | | **24** |

La notation session_1 / session_2 du tableau utilisateur correspond aux sessions connues session1 / session2. Le parseur actuel refuse les noms avec underscore. Employer les noms canoniques session1 et session2 est nécessaire avec le code présent.

## Résultats des huit vérifications

| Point | Résultat | Constat |
|---|---|---|
| 1. Participant, session et geste | Conforme sous réserve de sélection correcte | Le chemin est dataset/participant/geste. Le nom inclut participant, geste et session actifs. Les choix de geste sont restreints aux classes incomplètes. |
| 2. PNG 64×64 binaire non vide | Conforme pour la chaîne normale, garde-fou insuffisant | segment_hand() produit une silhouette normalisée binaire de 64×64. La collecte exige result.present et une silhouette non None. save_capture() encode en PNG mais ne revalide pas explicitement les dimensions, le dtype, les pixels et la non-vacuité avant écriture. |
| 3. Entrée unique de manifeste par capture | NON CONFORME | run_collection() appelle save_capture() puis actualise uniquement son cache mémoire. Aucun ajout au manifeste n'est effectué à ce moment. |
| 4. Reprise des compteurs | Conforme en exécution unique | load_capture_history() relit les PNG réels valides du participant et du geste. Les compteurs sont filtrés par session identifiée. Les nombres retrouvés correspondent aux sept déficits indiqués. |
| 5. Limite de 25 | Conforme en exécution unique | incomplete contient les classes sous 25. À quota atteint, le geste est retiré du menu et un autre geste incomplet peut devenir actif. Quand tous sont remplis, Espace refuse une nouvelle prise. |
| 6. Sessions inconnues | Conforme | Une session vide reste vide. Ces images ne sont jamais ajoutées au compteur de session1 ou session2 sans preuve et déclaration correspondante. |
| 7. Séparation de participant_03 | Conforme pour les chemins, risque de sélection humaine | Les chemins et caches utilisent le participant. La touche p bascule entre les trois participants sans confirmation de l'identité physique. Une mauvaise sélection peut attribuer une prise à la mauvaise personne. |
| 8. Prévisualisation et annulation | PARTIELLEMENT CONFORME | La grille présente ROI, masque, contour et silhouette avant Espace. Aucune branche clavier de run_collection() n'appelle delete_last_capture(). |

## Blocages et corrections nécessaires

### Mise à jour du manifeste à chaque capture — collect_data.py, run_collection(), ligne 404

Ajouter une entrée unique dès que le PNG est enregistré et validé. Renseigner le chemin relatif réel, le participant, le geste, la session active, le nom, origin=real et un statut de validation technique. Préserver les lignes et les preuves antérieures. Contrôler l'absence de doublon de chemin et publier le CSV de façon atomique.

La seule écriture actuelle du manifeste se situe dans collect_data.py, write_provenance_reports(), ligne 307, appelée par le parcours --verify. La commande --verify réécrit le manifeste et le rapport. Elle ne sert donc pas à une consultation strictement en lecture seule. Elle reconstruit aussi un schéma fixe de colonnes, ce qui pourrait perdre des colonnes futures.

L'enregistrement de l'image et celui du manifeste doivent former une opération cohérente. En cas d'échec de synchronisation, interrompre les prises et signaler précisément le fichier nouvellement écrit pour réconciliation explicite. Une reprise ne doit ni ajouter deux lignes ni écraser une image.

### Annulation de la dernière capture — collect_data.py, delete_last_capture(), ligne 107

Le helper existe mais ne reçoit plus d'appel depuis la boucle webcam. Rétablir un historique des prises de l'exécution courante, indexé au moins par participant et session. Relier une touche explicite, par exemple d, à la dernière prise du participant et de la session actifs. Cette opération doit réconcilier le fichier, sa seule ligne de manifeste, le cache et les compteurs. Elle doit cibler une nouvelle prise identifiée, jamais une ancienne image d'une autre séance.

### Contrôle avant enregistrement — collect_data.py, save_capture(), ligne 384

Vérifier explicitement une matrice uint8 2D de 64×64, les valeurs 0/255 et au moins un pixel blanc avant cv2.imencode(). Revalider l'écriture avant de confirmer son succès dans le compteur et le manifeste. Le validateur PNG partagé existe déjà dans dataset_provenance.py pour les contrôles sur disque.

## Garanties présentes et limites complémentaires

- save_capture() utilise une ouverture exclusive xb. Un nom déjà pris fait avancer le compteur et ne provoque pas d'écrasement.
- L'anti-doublon compare la nouvelle silhouette aux prises valides déjà chargées du même participant et du même geste, toutes sessions confondues. Un intervalle minimal est appliqué à la session active.
- Les caches sont chargés une seule fois par participant/geste. Des ajouts ou suppressions par un autre processus pendant la collecte ne sont pas automatiquement reflétés. Une exécution unique respecte le quota, plusieurs fenêtres concurrentes peuvent le dépasser.
- Lors d'un changement de participant ou de session, la calibration est réinitialisée. Pour renforcer la séparation physique, demander confirmation du participant affiché lors d'un changement, en particulier vers P03.
- Le contrôle de quota est dans run_collection(), pas dans save_capture(). Un appel direct à cette dernière fonction n'applique pas la limite de 25.

## Configuration et prétraitement

config.py définit correctement les cinq gestes, le chemin relatif dataset, les participants d'entraînement P01/P02 et P03 pour le test, la taille 64 et le minimum global de 50 images par geste. Le seuil de collecte de 25 par session provient de MIN_PER_SESSION dans collect_data.py. Les valeurs constatées correspondent à la collecte ciblée de 24 images.

Le miroir, la ROI, la calibration et la segmentation sont réutilisés depuis preprocessing.py. Une silhouette techniquement correcte peut représenter le mauvais geste ou un contour parasite. La prévisualisation exige donc une confirmation visuelle du geste actif avant chaque prise.

## Vérifications réalisées et préservation

Lecture du code, analyse des appels de fonctions, lecture du manifeste, comptage du dataset par verify_dataset() et relecture des historiques par load_capture_history(). Les compteurs des sept classes correspondent au tableau demandé.

Aucune webcam n'a été ouverte et aucun entraînement n'a été lancé. Les empreintes des scripts et des fichiers du dataset, manifeste compris, ont été comparées avant et après la rédaction. Ce rapport est le seul fichier créé.

## Décision avant collecte

Appliquer d'abord les trois corrections de parcours identifiées (synchronisation par capture, annulation correctement ciblée et validation explicite avant écriture). Vérifier ensuite une reprise et un arrêt au quota dans un contexte de test isolé avant la collecte réelle. La décision d'appliquer les corrections appartient à l'utilisateur.
