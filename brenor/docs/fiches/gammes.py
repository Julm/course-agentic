"""Contenu des fiches techniques de Brenor, gamme par gamme (module 07).

Les fiches sont fictives (marques et caractéristiques de produits inventées), mais les règles de
choix et de pose qu'elles rappellent suivent les usages courants en France (NF C 15-100, normes
EN citées). Elles ne remplacent ni une norme ni un bureau d'études.

Chaque gamme : un identifiant de fiche, un titre, les préfixes de désignation des articles de
l'ERP qu'elle couvre (pour la liste des références), et ses sections.
"""

GAMMES = [
    {
        "id": "cables-energie",
        "titre": "Câbles R2V, U1000 R2V et fils H07V-U",
        "articles": ["Câble R2V 3G", "Câble R2V 5G", "Câble U1000 R2V", "Fil H07V-U"],
        "sections": {
            "Description": "Le câble U1000 R2V est un câble rigide d'énergie : âmes en cuivre, isolant en polyéthylène réticulé, gaine extérieure en PVC noir, tension assignée 1 000 V. « 3G » désigne trois conducteurs dont un vert-jaune pour la terre (circuits monophasés), « 5G » cinq conducteurs (circuits triphasés). Le fil H07V-U est un conducteur unique, rigide, isolé PVC, tension 450/750 V.",
            "Choisir la section": "En logement, pour du cuivre et des longueurs courantes, la NF C 15-100 associe section et protection : 1,5 mm² pour les circuits d'éclairage, protégés par un disjoncteur de 16 A ; 2,5 mm² pour les circuits de prises de courant (20 A), le lave-linge, le lave-vaisselle, le four et le chauffe-eau (20 A) ; 6 mm² pour la plaque de cuisson en monophasé, protégée par un disjoncteur de 32 A. Au-delà, ou pour de grandes longueurs, la section se calcule selon le courant, la longueur et le mode de pose : demander au service technique de l'agence.",
            "Pose": "Le R2V se pose en apparent sur chemin de câbles, encastré sous conduit, ou enterré sous fourreau avec un grillage avertisseur rouge à 20 cm au-dessus. Le fil H07V-U se pose uniquement sous conduit (gaine ICTA ou tube IRL) ou en goulotte, jamais directement encastré dans le plâtre ou le béton. Couleurs des fils : bleu pour le neutre, vert-jaune pour la terre, une autre couleur (rouge, noir, marron) pour la phase.",
            "Conditionnement et retours": "Les câbles en couronne de 100 m et les fils en bobine de 100 m se reprennent dans les conditions des CGV. Le câble U1000 R2V vendu au mètre est coupé à la demande : il n'est ni repris ni échangé.",
        },
    },
    {
        "id": "disjoncteurs",
        "titre": "Disjoncteurs modulaires courbes C et D",
        "articles": ["Disjoncteur modulaire"],
        "sections": {
            "Description": "Disjoncteurs modulaires phase et neutre, un module de 18 mm, pour rail DIN. Ils protègent un circuit contre les surcharges et les courts-circuits. Pouvoir de coupure 4 500 A, conformes à la norme NF EN 60898-1. Calibres de 2 à 40 A en courbe C, de 6 à 63 A en courbe D.",
            "Courbe C ou courbe D": "La courbe C convient à l'usage général en logement et en tertiaire : éclairage, prises, chauffage, appareils électroménagers. La courbe D supporte de forts courants d'appel au démarrage sans déclencher : moteurs, pompes, transformateurs, compresseurs. Un disjoncteur courbe D sur un circuit de prises protège mal les personnes et les câbles : ne pas l'utiliser hors des usages prévus.",
            "Choisir le calibre": "Le calibre dépend de la section du câble du circuit : 16 A pour 1,5 mm², 20 A pour 2,5 mm², 32 A pour 6 mm² (plaque de cuisson). Jamais un calibre supérieur à ce que la section autorise.",
            "Installation": "À poser dans un tableau sous un interrupteur différentiel 30 mA. Serrage des bornes : 2 N·m. Repérer chaque circuit sur l'étiquette du tableau.",
        },
    },
    {
        "id": "differentiels",
        "titre": "Interrupteurs différentiels 30 mA types AC et A",
        "articles": ["Interrupteur différentiel 30 mA"],
        "sections": {
            "Description": "Interrupteurs différentiels bipolaires 30 mA, deux modules, pour rail DIN. Ils protègent les personnes contre les contacts indirects en coupant le courant dès qu'une fuite à la terre dépasse 30 mA. Ils ne protègent pas les câbles contre les surcharges : chaque circuit garde son disjoncteur.",
            "Type AC ou type A": "Le type AC détecte les courants de fuite alternatifs : usage général. Le type A détecte aussi les courants de fuite à composante continue produits par l'électronique des appareils récents. La NF C 15-100 impose un interrupteur différentiel de type A pour le circuit de la plaque de cuisson et celui du lave-linge.",
            "Choisir le calibre": "Le calibre (25, 40 ou 63 A) doit être au moins égal au courant total des circuits placés en aval. Le 40 A est le plus courant en logement ; le 63 A s'emploie en tête de tableau pour les fortes puissances.",
            "Entretien": "Appuyer sur le bouton test une fois par mois : l'appareil doit déclencher. S'il ne déclenche pas, le remplacer.",
        },
    },
    {
        "id": "conduits",
        "titre": "Gaines ICTA et tubes IRL",
        "articles": ["Gaine ICTA", "Tube IRL"],
        "sections": {
            "Description": "La gaine ICTA (isolant cintrable transversalement élastique annelé) est un conduit souple, orange ou gris, qui se pose encastré dans les murs, les cloisons, les plafonds et le béton. Le tube IRL (isolant rigide lisse) se pose en apparent, fixé par des colliers.",
            "Choisir le diamètre": "Un conduit ne doit pas être rempli à plus d'un tiers de sa section. À titre indicatif : Ø16 mm pour un circuit d'éclairage en 1,5 mm², Ø20 mm pour un circuit de prises en 2,5 mm², Ø25 mm pour le circuit de la plaque de cuisson en 6 mm². En cas de doute, prendre le diamètre supérieur : le tirage des fils en sera facilité.",
            "Pose": "Gaine ICTA : pas plus de deux coudes à 90° entre deux boîtes, sinon prévoir une boîte de tirage. Tube IRL : un collier tous les 60 cm environ, et des manchons pour les raccords.",
        },
    },
    {
        "id": "boites",
        "titre": "Boîtes d'encastrement et boîtes de dérivation étanches",
        "articles": ["Boîte d'encastrement", "Boîte de dérivation étanche"],
        "sections": {
            "Boîtes d'encastrement": "Boîtes Ø67 mm, le standard pour les prises et interrupteurs. Profondeur 40 mm pour un appareillage simple, 50 mm en standard, 60 mm quand plusieurs câbles arrivent dans la boîte ou pour loger des connexions. Elles se fixent par griffes dans les cloisons sèches, au plâtre dans la maçonnerie.",
            "Boîtes de dérivation étanches": "Boîtes en saillie IP55, pour les connexions en extérieur, en sous-sol ou en locaux humides. L'indice IP comporte deux chiffres : le premier indique la protection contre les poussières (5 : protégé contre les poussières, 6 : étanche aux poussières), le second contre l'eau (4 : projections, 5 : jets d'eau, 7 : immersion temporaire). Les entrées de câbles se font par les embouts défonçables, à percer au diamètre du câble pour garder l'étanchéité.",
        },
    },
    {
        "id": "tableaux",
        "titre": "Tableaux électriques et coffrets industriels",
        "articles": ["Tableau électrique", "Coffret industriel IP65"],
        "sections": {
            "Tableaux électriques": "Tableaux de 1 à 4 rangées de 13 modules, avec porte, peignes d'alimentation et borniers de terre et de neutre. La NF C 15-100 impose une réserve d'au moins 20 % de places libres dans le tableau pour les extensions futures : un tableau de 2 rangées (26 modules) ne doit pas en recevoir plus de 21.",
            "Coffrets industriels": "Coffrets en polyester IP65, avec plaque de montage, pour les installations en atelier, en extérieur ou sur chantier. IP65 : étanches aux poussières et protégés contre les jets d'eau. Entrées de câbles par presse-étoupes, à commander séparément.",
        },
    },
    {
        "id": "contacteurs",
        "titre": "Contacteurs modulaires",
        "articles": ["Contacteur modulaire"],
        "sections": {
            "Usage": "Contacteurs modulaires à deux contacts ouverts au repos (2NO), bobine 230 V. Usage typique : commander le chauffe-eau en heures creuses, sur ordre du compteur. Ils commutent aussi l'éclairage de grands locaux, le chauffage ou une pompe.",
            "Choisir": "Le calibre du contacteur doit être au moins égal à celui du disjoncteur du circuit commandé : 20 A pour un chauffe-eau protégé en 20 A. Les modèles à commande manuelle (position marche forcée) se commandent sur demande.",
        },
    },
    {
        "id": "bornes",
        "titre": "Bornes de connexion automatiques",
        "articles": ["Borne de connexion automatique"],
        "sections": {
            "Usage": "Bornes à enfichage direct, de 2, 3 ou 5 entrées, pour connecter des fils rigides de 1 à 2,5 mm² dans les boîtes de dérivation et d'encastrement. Dénuder sur 11 mm, enfoncer le fil jusqu'en butée, vérifier en tirant légèrement. Pour les fils souples, utiliser des bornes à levier (non référencées).",
        },
    },
    {
        "id": "tubes-plomberie",
        "titre": "Tubes cuivre, multicouche et PER",
        "articles": ["Tube cuivre écroui", "Tube multicouche", "Tube PER nu"],
        "sections": {
            "Cuivre écroui": "Barres de 4 m, du Ø10 au Ø32 mm, pour l'eau sanitaire et le chauffage. Assemblage par brasure, ou par raccords à sertir cuivre. Le cuivre écroui (rigide) ne se cintre pas sans recuit.",
            "Multicouche": "Tube PE-RT, aluminium, PE-RT en couronnes de 100 m, du Ø16 au Ø32 mm. Il se cintre à la main ou au ressort et garde sa forme. Assemblage uniquement par raccords à sertir multicouche, avec une pince dont le profil de mâchoire correspond à celui des raccords (voir la fiche des raccords à sertir).",
            "PER nu": "Polyéthylène réticulé en couronnes de 100 m. Le PER nu se pose en apparent ou sous fourreau rapporté ; pour un encastrement dans le béton, utiliser du PER gainé (en commande spéciale). Il ne résiste pas aux UV : ne pas l'exposer à la lumière du jour.",
        },
    },
    {
        "id": "raccords-sertir",
        "titre": "Raccords à sertir multicouche et pinces à sertir",
        "articles": ["Raccord à sertir multicouche", "Pince à sertir multicouche"],
        "sections": {
            "Profils de sertissage": "Il existe plusieurs profils de sertissage, incompatibles entre eux : TH, U et H. Un raccord au profil TH se sertit avec des mâchoires TH, et ainsi de suite ; un sertissage avec un profil différent n'est pas étanche, même s'il en a l'air. Les raccords Brenor de la gamme courante sont au profil TH.",
            "Pinces": "Les pinces Brenor sont livrées avec trois mâchoires 16, 20 et 26 mm, dans un profil donné (TH, U ou H). Les raccords Ø32 mm demandent une mâchoire 32 mm, à commander séparément.",
            "Mise en œuvre": "Couper le tube d'équerre au coupe-tube, ébavurer et calibrer l'intérieur, enfoncer le raccord jusqu'à voir le tube dans la fenêtre de contrôle, puis sertir. Ne jamais sertir deux fois le même raccord.",
        },
    },
    {
        "id": "vannes",
        "titre": "Vannes à sphère et raccords laiton",
        "articles": ["Vanne à sphère laiton", "Raccord laiton à visser"],
        "sections": {
            "Désignation des filetages": "Les filetages se désignent par leurs dimensions en millimètres ou en pouces : 12x17 correspond à 3/8 de pouce, 15x21 à 1/2 pouce, 20x27 à 3/4 de pouce, 26x34 à 1 pouce, 33x42 à 1 pouce 1/4 et 40x49 à 1 pouce 1/2.",
            "Vannes à sphère": "Vannes femelle-femelle (FF) à passage intégral, corps laiton, poignée papillon ou levier selon le diamètre. Pression nominale PN 25 en eau froide. Une vanne à sphère s'utilise ouverte ou fermée, jamais à demi ouverte pour régler un débit.",
            "Étanchéité": "Étanchéité des filetages au ruban PTFE ou à la filasse avec pâte, jamais les deux à la fois.",
        },
    },
    {
        "id": "evacuation-pvc",
        "titre": "Évacuation PVC : tubes, coudes et colle",
        "articles": ["Tube PVC évacuation", "Coude PVC", "Colle PVC"],
        "sections": {
            "Choisir le diamètre": "Diamètres usuels : Ø32 mm pour un lavabo, Ø40 mm pour une douche, une baignoire ou un évier, Ø100 mm pour un WC et les chutes, Ø125 mm pour les collecteurs. Le Ø50 mm reçoit plusieurs appareils.",
            "Pente": "Pente de 1 à 3 cm par mètre pour les évacuations horizontales. Au-delà, le tube se vide trop vite et les matières restent au fond.",
            "Collage": "Dépolir les surfaces, appliquer la colle PVC sur le tube et dans l'emboîture, assembler sans tourner. Attendre 24 heures avant la mise en eau. Les pots de colle entamés se conservent fermés, à l'abri du gel.",
        },
    },
    {
        "id": "reducteur-groupe-securite",
        "titre": "Réducteurs de pression et groupes de sécurité",
        "articles": ["Réducteur de pression", "Groupe de sécurité chauffe-eau"],
        "sections": {
            "Réducteur de pression": "À poser après le compteur quand la pression du réseau dépasse 3 bar. Réglage conseillé : 3 bar. Pression d'entrée maximale 16 bar. Un manomètre se visse sur le corps pour contrôler le réglage.",
            "Groupe de sécurité": "Obligatoire sur l'arrivée d'eau froide de tout chauffe-eau à accumulation. Il est taré à 7 bar : au-delà, il évacue l'eau de dilatation vers un siphon, qu'il faut raccorder à l'évacuation. Manœuvrer la soupape une fois par mois pour éviter l'entartrage. Si la pression du réseau dépasse 5 bar, poser un réducteur de pression en amont.",
        },
    },
    {
        "id": "radiateurs",
        "titre": "Radiateurs acier à panneaux type 21",
        "articles": ["Radiateur acier panneau type 21"],
        "sections": {
            "Description": "Radiateurs à eau chaude en acier, type 21 : deux panneaux et une rangée d'ailettes. Hauteur 600 mm, puissances de 500 à 2 000 W. Les puissances sont données selon la norme EN 442, pour un écart de 50 °C entre l'eau et la pièce (régime 75/65/20 °C).",
            "Dimensionner": "Ordre de grandeur pour une pièce de 2,50 m sous plafond, moyennement isolée : 100 W par m². Avec une chaudière à condensation ou une pompe à chaleur, l'eau est moins chaude : prévoir une puissance plus élevée, jusqu'au double à basse température.",
            "Pose": "Sous la fenêtre de préférence, à 10 cm du sol et 5 cm du mur. Un robinet thermostatique sur l'aller, un té de réglage sur le retour.",
        },
    },
    {
        "id": "robinets-thermostatiques",
        "titre": "Robinets thermostatiques",
        "articles": ["Robinet thermostatique"],
        "sections": {
            "Usage": "Le robinet thermostatique règle le débit d'eau du radiateur selon la température de la pièce. Plage de réglage de 7 à 28 °C, position hors gel. Corps droit ou équerre, en 3/8 ou 1/2 pouce, à choisir selon l'arrivée du radiateur.",
            "Où ne pas en poser": "Ne pas poser de tête thermostatique dans la pièce où se trouve le thermostat d'ambiance : les deux régulations se contrarieraient. Laisser au moins un radiateur sans tête thermostatique dans l'installation, ou prévoir une soupape différentielle.",
        },
    },
    {
        "id": "circulateurs",
        "titre": "Circulateurs électroniques",
        "articles": ["Circulateur électronique"],
        "sections": {
            "Lire la désignation": "Dans « 25-60 », 25 est le diamètre nominal des raccords (DN25) et 60 la hauteur manométrique maximale en décimètres, soit 6 m. Entraxe 180 mm. Les modèles 32-60 et 32-80 conviennent aux installations plus importantes.",
            "Réglage": "Les circulateurs électroniques ajustent leur vitesse à la demande : mode pression proportionnelle pour les installations à radiateurs, pression constante pour les planchers chauffants. Ils remplacent les anciens circulateurs à trois vitesses, désormais interdits à la vente.",
        },
    },
    {
        "id": "ventilation",
        "titre": "VMC simple flux, bouches et gaines",
        "articles": ["Caisson VMC simple flux", "Bouche d'extraction autoréglable", "Gaine souple aluminium"],
        "sections": {
            "Autoréglable ou hygroréglable": "En VMC autoréglable, chaque bouche extrait un débit constant. En hygroréglable, le débit varie avec l'humidité de la pièce. Hygro A : bouches d'extraction hygroréglables, entrées d'air fixes. Hygro B : bouches et entrées d'air toutes deux hygroréglables ; c'est la plus économe en chauffage.",
            "Débits des bouches": "Débits usuels en logement, pour une VMC autoréglable : 15 m³/h pour un WC, 30 m³/h pour une salle de bains, 45 m³/h pour une cuisine, avec un grand débit de 90 m³/h ou plus pendant la cuisson.",
            "Gaines": "Gaines souples aluminium de 10 m, du Ø80 au Ø200 mm. Les tirer bien droites, sans écrasement ni coude serré ; en combles non chauffés, utiliser des gaines isolées pour éviter la condensation.",
        },
    },
    {
        "id": "vases-expansion",
        "titre": "Vases d'expansion chauffage",
        "articles": ["Vase d'expansion chauffage"],
        "sections": {
            "Dimensionner": "Le vase absorbe la dilatation de l'eau du chauffage. Ordre de grandeur : un volume de vase égal à 10 % du volume d'eau de l'installation. Capacités de 8 à 50 litres.",
            "Prégonflage": "Livrés prégonflés à 1,5 bar. Ajuster la pression de gonflage, installation vide, à la hauteur d'eau statique plus 0,3 bar. Un vase dont la membrane est percée fait monter la pression jusqu'au déclenchement de la soupape de sécurité.",
        },
    },
    {
        "id": "thermostats",
        "titre": "Thermostats d'ambiance",
        "articles": ["Thermostat d'ambiance"],
        "sections": {
            "Gamme": "Thermostats filaires (raccordés par câble à la chaudière), radio (émetteur à piles et récepteur près de la chaudière), programmables (horaires par jour), et connectés (pilotage par application, wifi). Sortie par contact sec, compatible avec la plupart des chaudières.",
            "Pose": "Sur un mur intérieur de la pièce principale, à 1,50 m du sol, loin des sources de chaleur, des courants d'air et du soleil direct.",
        },
    },
    {
        "id": "chevilles",
        "titre": "Chevilles, goujons et scellements chimiques",
        "articles": ["Cheville nylon", "Cheville métallique à expansion", "Cheville chimique résine", "Goujon d'ancrage zingué"],
        "sections": {
            "Choisir selon le support": "Cheville nylon : matériaux pleins (béton, brique pleine, pierre). Cheville métallique à expansion : matériaux creux, plaques de plâtre, carreaux de plâtre ; elle s'ouvre derrière la paroi et convient aux charges moyennes, meubles et étagères compris. Scellement chimique : charges lourdes, et matériaux creux avec un tamis. Goujon d'ancrage : béton plein uniquement, pour les charges lourdes (consoles, rails, machines).",
            "Scellement chimique": "Résine polyester pour l'usage courant, vinylester pour les supports humides et l'extérieur, époxy pour les charges très lourdes et les scellements de fers à béton. Nettoyer le trou (soufflage, brossage, soufflage) avant d'injecter ; respecter le temps de durcissement indiqué sur la cartouche avant de charger.",
            "Perçage": "Percer au diamètre de la cheville, en mode percussion dans le béton, sans percussion dans les matériaux creux.",
        },
    },
    {
        "id": "gants",
        "titre": "Gants de protection",
        "articles": ["Gants de manutention", "Gants anticoupure"],
        "sections": {
            "Normes": "La norme EN 388 évalue les gants contre les risques mécaniques : abrasion, coupure, déchirure, perforation. La résistance à la coupure se note de A (faible) à F (élevée) selon la méthode EN ISO 13997.",
            "Choisir": "Gants enduits nitrile pour la manutention générale et une bonne préhension, y compris sur pièces grasses. Gants anticoupure niveau C pour la manipulation de tôles, de verre ou de pièces coupantes. Tailles de 7 à 11.",
        },
    },
    {
        "id": "chaussures",
        "titre": "Chaussures de sécurité S3",
        "articles": ["Chaussures de sécurité S3"],
        "sections": {
            "Le marquage S3": "Selon la norme EN ISO 20345 : embout de protection résistant à un choc de 200 joules, semelle antiperforation, talon absorbant les chocs, propriétés antistatiques, tige résistant à la pénétration de l'eau et semelle à crampons. C'est le niveau requis sur la plupart des chantiers.",
            "Tailles et choix": "Pointures de 38 à 46. Modèles bas pour la mobilité, montants pour le maintien de la cheville sur terrain irrégulier.",
        },
    },
    {
        "id": "masques",
        "titre": "Masques filtrants FFP1, FFP2 et FFP3",
        "articles": ["Masque FFP"],
        "sections": {
            "Classes de protection": "Selon la norme EN 149, l'efficacité de filtration minimale est de 80 % pour un FFP1, 94 % pour un FFP2 et 99 % pour un FFP3.",
            "Choisir": "FFP1 : poussières non toxiques. FFP2 : poussières de bois, de plâtre, de ciment. FFP3 : poussières très fines ou toxiques, comme la silice cristalline lors du ponçage ou de la découpe de béton. Le masque doit être bien ajusté : il ne protège pas sur une barbe.",
        },
    },
    {
        "id": "harnais",
        "titre": "Harnais antichute",
        "articles": ["Harnais antichute"],
        "sections": {
            "Modèles": "Harnais conformes à la norme EN 361. Un point d'accrochage dorsal ; deux points, dorsal et sternal, pour plus de choix d'ancrage ; deux points avec ceinture de maintien au travail (EN 358) pour travailler en appui, sur poteau ou en façade.",
            "Contrôle": "Un harnais doit être vérifié avant chaque utilisation par l'utilisateur, et au moins une fois par an par une personne compétente. Après une chute, il doit être retiré du service.",
        },
    },
    {
        "id": "eclairage-securite",
        "titre": "Blocs autonomes d'éclairage de sécurité",
        "articles": ["Bloc autonome d'éclairage de sécurité"],
        "sections": {
            "Évacuation ou ambiance": "Les blocs d'évacuation (45 ou 60 lumens) balisent les cheminements et les sorties ; les blocs d'ambiance (400 lumens) évitent la panique dans les grands locaux. Conformes à la norme NF C 71-800, autonomie d'une heure.",
            "SATI": "Les blocs SATI (système automatique de test intégré) testent eux-mêmes leurs lampes et leur batterie et signalent un défaut par un voyant. Ils réduisent la maintenance, qui reste obligatoire.",
        },
    },
    {
        "id": "eclairage-led",
        "titre": "Réglettes, dalles, projecteurs et ampoules LED",
        "articles": ["Réglette LED étanche", "Dalle LED", "Projecteur LED", "Hublot LED", "Spot LED encastrable", "Ampoule LED"],
        "sections": {
            "Températures de couleur": "Blanc chaud (2 700 à 3 000 K) pour le logement, blanc neutre (4 000 K) pour les bureaux et les ateliers, blanc froid (6 500 K) pour les locaux techniques.",
            "Usages": "Réglettes étanches IP65 pour les garages, caves et locaux humides. Dalles 600x600 pour les faux plafonds de bureaux. Projecteurs extérieurs IP65. Spots encastrables pour faux plafonds en plaques de plâtre ; prévoir un capot de protection si de l'isolant recouvre le spot.",
        },
    },
    {
        "id": "mousses-mastics",
        "titre": "Mousses polyuréthane et mastics",
        "articles": ["Mousse polyuréthane", "Mastic silicone sanitaire", "Mastic acrylique"],
        "sections": {
            "Mousses": "Mousse expansive manuelle ou pistolable pour le calfeutrement et l'isolation des passages. La mousse coupe-feu se réserve aux traversées de parois soumises à une exigence de résistance au feu : elle doit être posée selon son procès-verbal. Durcissement complet en 24 heures ; recouper l'excédent au cutter.",
            "Mastics": "Silicone sanitaire fongicide pour les joints de baignoires, douches et éviers, qui ne se peint pas. Mastic acrylique pour les joints intérieurs à peindre (plinthes, cadres de portes). Lisser dans les dix minutes ; mise en eau après 24 heures pour le silicone.",
        },
    },
]
