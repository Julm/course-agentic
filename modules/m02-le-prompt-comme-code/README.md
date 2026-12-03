# M02 · Instruire un modèle : le prompt comme code

Partie A (Fondations) · 4 h · livre Relais v0

**Objectif : écrire des instructions fiables, versionnées et mesurées.** À la fin du module, Relais v0 trie les 100 e-mails de la boîte partagée de Brenor et en extrait les informations utiles : client, références, quantités, numéros de commande et de facture, montants. Ses performances sont chiffrées sur un jeu de test qu'il n'a jamais vu.

Ce module pose la méthode qui sert jusqu'à la fin du cours : **on ne juge pas un prompt en le lisant, on le juge en le mesurant.**

## 1. Un prompt est du code

Un prompt détermine le comportement du système autant que le code qui l'entoure. Il se traite donc comme du code :

- **un fichier par version** (`prompts/tri_v1.md`, `tri_v2.md`…), jamais une chaîne enfouie dans le code ;
- **versionné dans git**, relu en revue, avec un message de commit qui dit ce qui change et pourquoi ;
- **identifié dans chaque mesure** : l'évaluateur enregistre l'empreinte du prompt avec ses résultats ;
- **un changement à la fois** entre deux mesures, sinon on ne sait pas ce qui a joué.

## 2. Briefer un expert qui ne connaît pas ton entreprise

Le modèle est un collègue brillant arrivé ce matin. Il sait ce qu'est une facture ; il ne sait pas ce qui distingue chez Brenor une demande de devis d'une commande, ni pourquoi c'est important. Un bon prompt lui donne :

- **le contexte** : qui est Brenor, à quoi sert le tri, ce que coûte une erreur (une commande classée en devis, c'est un client qui attend sa livraison pour rien) ;
- **des définitions opérationnelles**, surtout aux frontières : « commande » dès qu'il y a un engagement ferme, même si le client demande aussi un délai ; « réclamation » dès qu'un problème touche la marchandise reçue, « suivi » sinon ;
- **les raisons des règles** plutôt que des majuscules : un modèle qui comprend pourquoi une référence ne doit jamais être inventée généralise mieux qu'un modèle à qui l'on crie « NE PAS INVENTER ».

Le test du collègue : si un nouvel employé de l'ADV ne pourrait pas faire la tâche avec ce texte seul, le modèle non plus.

## 3. Structurer : consignes, données, exemples

Des balises séparent les parties du prompt et évitent les confusions :

```text
<categories> … définitions … </categories>
<regles_extraction> … </regles_extraction>
<exemples> … </exemples>
<email>
<expediteur>…</expediteur> <objet>…</objet>
<corps> … </corps>
<piece_jointe nom="BC-4471.pdf"> … </piece_jointe>
</email>
```

Deux règles d'ordre :

- **Ce qui est stable en tête, ce qui varie à la fin.** Les consignes sont identiques pour les 400 e-mails du jour : en tête, elles restent en cache (module 01). L'e-mail change à chaque appel : il va à la fin.
- **Les données externes sont délimitées et neutralisées.** Le contenu d'un e-mail est écrit par un inconnu. Il est placé entre balises, et toute balise qu'il contiendrait est neutralisée : un expéditeur malveillant ne doit pas pouvoir fermer `</email>` et écrire ses propres consignes. Le prompt dit aussi explicitement que ce contenu est une donnée, jamais une instruction. C'est une première ligne de défense, pas une protection suffisante : le module 17 traite la sécurité par l'architecture.

## 4. Exemples : puissants, et piégeux

Quelques exemples (few-shot) valent souvent une page de règles. Ils ont aussi des effets de bord :

- le modèle **copie** leurs valeurs (une référence d'exemple réapparaît dans des réponses) ;
- il **surreprésente** leurs classes (trois exemples de devis, et les cas douteux deviennent des devis) ;
- des exemples trop semblables enseignent un seul cas.

Choisis peu d'exemples, variés, pris **sur les frontières** (un e-mail qui mélange références et désignations, un suivi urgent), et vérifie par la mesure qu'ils aident.

## 5. La bonne altitude

Deux échecs symétriques :

- **trop bas** : une cascade de « si… alors… » qui tente de prévoir chaque cas. Fragile : le premier cas imprévu passe entre les mailles ;
- **trop haut** : « classe au mieux ». Le modèle comble les trous avec ses propres conventions, qui ne sont pas celles de Brenor.

La bonne altitude donne des critères et des heuristiques (« dans le doute entre référence et désignation, choisis désignation ») et laisse le modèle juger.

## 6. Le contrat de sortie

La sortie est un objet `Tri` (voir `lab/schema.py`), obtenu avec `structurer` du module 01. Trois remarques :

- **les descriptions des champs font partie du prompt** : elles sont envoyées au modèle avec le schéma ;
- **`null` plutôt qu'une invention** : un champ inconnu reste vide, et le code en aval sait le traiter ;
- **une ligne va dans une seule liste** : `references` si une référence Brenor est écrite, `designations` sinon. Inventer une référence, c'est préparer une commande fausse.

## 7. Mesurer : la boucle pilotée par les évals

### Deux jeux, jamais mélangés

Les 100 e-mails sont découpés de façon **stratifiée** (un tiers de chaque catégorie en test) :

- **dev** (69 e-mails) : pour itérer. Tu lis ses erreurs, tu corriges, tu remesures, autant que tu veux ;
- **test** (31 e-mails) : pour la mesure finale, une seule fois, à la fin. Si tu itères sur le test, tu l'apprends par cœur et ta mesure ne vaut plus rien.

### Les métriques

| Métrique | Question | Pourquoi |
| --- | --- | --- |
| Exactitude de catégorie | Bon service ? | Une erreur envoie l'e-mail au mauvais endroit |
| Matrice de confusion | Quelles catégories se confondent ? | Une exactitude de 92 % ne dit pas où sont les 8 % |
| Précision des références | Parmi les références extraites, combien sont justes ? | Une référence inventée fausse une commande |
| Rappel des références | Parmi les références attendues, combien sont trouvées ? | Une référence oubliée manque à la livraison |
| F1 | Synthèse des deux | Une seule valeur pour un seuil |
| Exactitude des champs | Numéros et montants exacts ? | Un montant faux, c'est un paiement faux |
| pass^k | Juste sur les k essais ? | La fiabilité, pas la chance |

```latex
\text{précision} = \frac{VP}{VP + FP} \qquad \text{rappel} = \frac{VP}{VP + FN} \qquad F_1 = \frac{2 \cdot \text{précision} \cdot \text{rappel}}{\text{précision} + \text{rappel}}
```

Précision et rappel ne pèsent pas pareil selon le métier. Pour une commande, une référence inventée (faux positif) est pire qu'une référence oubliée (faux négatif) : l'oubli se voit, l'invention part en livraison.

### L'analyse d'erreurs

La métrique dit combien ; seules les erreurs disent pourquoi. À chaque itération :

1. lis toutes les erreurs du jeu dev, une par une, e-mail ouvert ;
2. regroupe-les par cause (frontière devis/commande floue, référence lue dans le PDF mais pas dans le corps, quantité prise dans la désignation…) ;
3. corrige la cause la plus fréquente, et elle seule ;
4. remesure. Si une autre catégorie se dégrade, ta correction était trop large.

Quand le modèle et l'annotation divergent, vérifie d'abord la définition, avant d'accuser le modèle. Lors de la mise au point du cours, un modèle jugeait urgents « Toujours rien reçu » et « un remplacement rapide », l'annotation non. Aucun des deux n'avait tort : la règle n'était écrite nulle part. Elle l'est maintenant dans [la présentation de Brenor](../../brenor/docs/presentation.md), et ton prompt doit s'y conformer. Dans une vraie entreprise, c'est souvent la première découverte d'un projet d'agent : les règles métier sont implicites, et il faut les écrire.

## Lab

Prérequis : ton `llm.py` du module 01 est complet ; Relais l'utilise pour appeler le modèle et valider sa sortie.

1. **TODO 1, `relais_v0.preparer_entree`** : mettre l'e-mail en forme, pièces jointes PDF comprises, avec neutralisation des balises.
2. **TODO 2 et 3, `metriques.py`** : précision, rappel, F1 ; matrice de confusion et scores par classe.
3. Vérifie : `uv run pytest modules/m02-le-prompt-comme-code` (sans réseau). Bloqué ? `uv run python -m evals.indice m02 <numéro>`.
4. **Mesure la ligne de base** : le prompt naïf `tri_v1` sur le jeu dev.

   ```bash
   uv run python modules/m02-le-prompt-comme-code/lab/evaluer.py tri_v1 --fournisseur anthropic
   ```

5. **Écris `prompts/tri_v2.md`** en appliquant les sections 2 à 6, puis itère (`tri_v3`, `tri_v4`…) par analyse d'erreurs sur le jeu dev. Chaque version est un fichier et un commit.
6. **Compare deux fournisseurs** sur ta meilleure version, dont un modèle rapide ou open-weights : qualité, coût, latence.
7. **Mesure finale**, une fois, sur le jeu test, avec trois essais pour la variance :

   ```bash
   uv run python modules/m02-le-prompt-comme-code/lab/evaluer.py tri_v4 --jeu test --essais 3
   uv run python -m evals m02
   ```

Les réponses sont mises en cache dans `runs/m02/` : relancer un prompt inchangé ne coûte rien.

## Livrable

Relais v0 :

- `lab/relais_v0.py`, `lab/metriques.py` et tes prompts versionnés ;
- `runs/m02/rapport-test.json`, la mesure finale ;
- `notes/m02.md` : un tableau des versions (changement, métriques dev, coût), trois erreurs analysées en détail, et le choix du modèle pour Relais, justifié par les chiffres.

## Critères de validation

- [ ] `uv run pytest modules/m02-le-prompt-comme-code` passe
- [ ] `uv run python -m evals m02` atteint les seuils sur le jeu test : catégorie ≥ 0,96, F1 des références ≥ 0,93, champs ≥ 0,95, urgence ≥ 0,85. Un prompt bien construit les atteint même avec un modèle open-weights de 8 milliards de paramètres en local.
- [ ] Quiz réussi : `uv run python -m evals.quiz m02`

## Lectures de référence

- Documentation d'Anthropic sur le prompt engineering
- Guides de prompting d'OpenAI
- Hamel Husain, *Your AI Product Needs Evals* (2024)
