# PRD — Quote Assistant (premier agent à tool-calling)

- **Rôle BMAD :** Product Manager (PRD)
- **Projet :** #2 (Niveau 0 Fondations) · **Type :** mono-agent
- **Date :** 2026-12-10 · **Statut :** brouillon (revu)
- **Consomme :** Projet #1 (serveur MCP `underwriting-data-tools`, 8 outils)
- **Artefact précédent :** [project-brief.md](project-brief.md) · **Version anglaise :** [prd.md](prd.md)

## 1. Résumé

Le Projet #1 a construit les **outils**. Le Projet #2 est le **premier agent qui les utilise** : un
*quote assistant* qui transforme une **demande de devis** en texte libre en un **contexte de devis**
groundé et cité, exploitable par un souscripteur. Il exécute une **boucle de tool-calling**
(LangGraph) sur les outils MCP de #1, ancre chaque champ dans un résultat d'outil, et renvoie un
résumé typé. Il ne **tarife pas** et ne **décide pas**.

C'est ici qu'on apprend les compétences cœur de l'agent : la boucle d'agent, le function/tool
calling, le prompting zero-shot vs few-shot, et la sortie structurée, au-dessus d'une vraie couche
d'outils.

## 2. Objectifs et non-objectifs

**Objectifs**
- Assembler un QuoteContext **groundé** à partir d'une demande, chaque champ traçable à un appel d'outil.
- Démontrer une **boucle de tool-calling** correcte et bornée, sans données hallucinées.
- Rendre explicite la frontière IA / logiciel : l'agent *propose*, le code déterministe et les
  humains *décident* (le screening reste alerte-pas-décision, hérité de #1).
- Être **mesurable** : coût en tokens par requête, précision de sélection d'outil, taux de grounding.

**Non-objectifs**
- Aucune tarification, prime ou **décision** de souscription (humain + aval).
- Aucune orchestration multi-agents (c'est le Projet #7).
- Aucune écriture ; tous les outils de #1 sont en lecture seule.
- Aucune nouvelle infrastructure : consommer `shared-infra` (LiteLLM, Langfuse, Redis), ne rien monter.

## 3. Utilisateurs

| Utilisateur | Besoin |
|------|------|
| Souscripteur | Un paquet de données de risque groundé et cité pour accélérer l'évaluation manuelle |
| Reviewer conformité | Des **alertes** sanctions/PEP et adverse-media claires, pour revue humaine |
| Ingénieur (moi) | Un agent de référence qui prouve le tool-calling, le grounding, la sortie structurée |

## 4. Périmètre

**Dedans :** un agent **LangGraph** agissant comme **client MCP** de #1 ; une boucle de tool-calling
sur les outils ; un **QuoteContext** typé et cité ; **sortie structurée** ; tracing **Langfuse** ;
**mesure des tokens** ; une démo **Streamlit locale** minimale.

**Dehors :** tarification/décision ; multi-agents ; écritures ; décisions auto sur le screening ;
toute infra au-delà de `shared-infra` ; une UI déployée/publique.

### 4.1 Coupe MVP

**MVP (chemin heureux) :** une demande de devis propre (adresse valide + entreprise connue + somme
assurée + devise) produit un QuoteContext **groundé et cité**, dans le budget tokens, entièrement
**tracé** dans Langfuse, avec les résultats de screening présentés comme **alertes à acquitter par
un humain**.

**Après le MVP :** cas limites (jeu d'éval §9), optimisation few-shot de la sélection d'outil, et
l'éval online en opt-in.

## 5. Le QuoteContext (contrat de sortie)

Un objet typé (Pydantic v2) assemblé à partir des résultats d'outils. Chaque champ renseigné porte
une **citation** (quel outil l'a produit, avec son `source` et son `fetched_at`).

**7 outils cœur** pilotent le contexte ; **`list_public_holidays` est optionnel** (contexte
opérationnel seulement, peut être omis du MVP) :

| Champ | Outil source (#1) | Cœur ? | Notes |
|-------|------------------|:----:|-------|
| `location` (adresse géocodée, INSEE) | `geocode_address` | cœur | localisation du risque |
| `company` (nom, SIREN, statut) | `lookup_company` | cœur | sujet du devis |
| `legal_entity` (LEI, maison mère) | `lookup_lei` | cœur | exposition groupe |
| `peril_exposure` (inondation, tempête, chaleur) | `get_peril_exposure` | cœur | historique, pas une prévision |
| `sum_insured_normalized` | `fx_convert` | cœur | normalisée dans une devise de base |
| `sanctions_alerts` | `screen_entity` | cœur | **alerte pour humain**, jamais une décision |
| `adverse_media_alerts` | `screen_adverse_media` | cœur | **alerte pour humain** |
| `holidays` | `list_public_holidays` | optionnel | contexte opérationnel seulement |
| `citations[]` | tous | cœur | provenance par champ (outil, source, fetched_at) |
| `unresolved[]` | n/a | cœur | champs que l'agent n'a pas pu grounder (listés explicitement) |

**Règle de grounding :** un champ n'est renseigné **que si** un outil l'a renvoyé. Tout ce que le
modèle ne peut pas grounder va dans `unresolved[]`, jamais inventé.

## 6. Exigences fonctionnelles

| ID | Exigence |
|----|-------------|
| FR1 | Accepter une **demande de devis** en texte libre (adresse, entreprise ou SIREN, somme assurée, devise). |
| FR2 | Se connecter à #1 comme **client MCP** via stdio et **découvrir** ses outils au démarrage. |
| FR3 | Exécuter une **boucle de tool-calling** : choisir des outils, les appeler avec des arguments structurés, observer les résultats, itérer jusqu'à l'assemblage du QuoteContext ou l'absence d'outil utile. |
| FR4 | **Grounder** chaque champ du QuoteContext dans un résultat d'outil ; lister le non-groundé dans `unresolved[]`. |
| FR5 | Renvoyer une **sortie structurée** (QuoteContext validé), pas du texte libre, plus un court résumé lisible. |
| FR6 | Attacher des **citations par champ** (nom d'outil, `source`, `fetched_at`). |
| FR7 | Traiter `screen_entity` / `screen_adverse_media` strictement comme des **alertes pour revue humaine** ; la démo exige un **acquittement humain explicite** de toute alerte. |
| FR8 | Imposer un **budget tokens par requête** ; arrêter et renvoyer un résultat partiel cité si dépassé. |
| FR9 | **Minimiser les données envoyées au modèle (RGPD) :** n'envoyer que les champs nécessaires à l'étape courante. Les données de registre entreprise sont publiques ; les **noms de personnes** utilisés pour le screening sont traités avec soin ; le modèle est joint via **LiteLLM (UE)**. |
| FR10 | Émettre une **trace Langfuse** par requête (appels d'outils, tokens, latence, modèle). |
| FR11 | Isoler les **sorties d'outils non fiables** (titres adverse-media, texte libre) des instructions, pour atténuer l'injection de prompt. |
| FR12 | Fournir une démo **Streamlit locale** minimale : demande en entrée, QuoteContext + lien de trace en sortie, sortie étiquetée **advisory / généré par IA**. |

## 7. Exigences non fonctionnelles

Cibles **provisoires** (confirmées/réajustées en Architecture).

| ID | Exigence | Cible provisoire |
|----|-------------|--------------------|
| NFR1 (coût) | Coût en tokens par requête mesuré et **plafonné en dur** | ~20k tokens/requête (~0,03-0,05 €) ; arrêt + partiel cité si dépassé |
| NFR2 (latence) | p50 bout-en-bout pour une requête typique | ~5-10 s (dominée par les appels réseau des outils), mesurée |
| NFR3 (routing) | Routing modèle via **LiteLLM**, tier bon marché d'abord, escalade seulement si nécessaire | `tier-standard` par défaut |
| NFR4 (fiabilité) | Un outil en échec se dégrade proprement (champ vers `unresolved[]`), ne casse jamais la boucle | aucune erreur d'outil non gérée |
| NFR5 (sécurité) | Isolation du contenu non fiable ; aucun secret dans les prompts ; hériter du deny-by-default de #1 | test d'injection de prompt passe |
| NFR6 (observabilité) | Chaque requête traçable dans Langfuse | 100% des requêtes tracées |
| NFR7 (qualité) | Architecture hexagonale, typée, lintée, `mypy --strict`, tests offline | barrière CI verte |
| NFR8 (reproductibilité) | Éval offline déterministe (résultats d'outils enregistrés) ; éval online opt-in | jeu d'éval ~12 cas (§9) |

## 8. Gouvernance — l'AI Act s'applique ici (pas à #1)

Contrairement à #1 (une couche d'outils sans IA), #2 **est un système d'IA** qui assiste un
processus de souscription.

**Position AI Act :** évalué comme **haut risque par le domaine** (évaluation de risque en assurance,
Annexe III de l'AI Act). On applique donc **toutes les obligations haut risque** de façon proactive ;
la **classification formelle et les preuves de conformité** sont finalisées dans le doc
d'architecture et le threat model. Obligations, par conception :

- **Transparence :** la sortie est étiquetée générée par IA et assistive (FR12).
- **Supervision humaine :** l'agent assiste seulement ; il ne tarife ni ne décide jamais ; le
  screening est alerte-pas-décision et exige un acquittement humain explicite (FR7) ; un humain
  détient le jugement.
- **Traçabilité :** chaque requête est journalisée avec ses appels d'outils et son coût en tokens
  dans Langfuse (FR10).
- **Robustesse / injection de prompt :** les sorties d'outils sont une **entrée non fiable**, isolée
  des instructions de l'agent (FR11, NFR5).
- **Gouvernance des données (RGPD) :** les données envoyées au modèle sont **minimisées** (FR9). Les
  données de registre entreprise sont publiques ; les noms de personnes utilisés pour le screening
  sont traités avec soin ; aucun nouveau stockage de données personnelles n'est créé ; le modèle est
  joint via **LiteLLM dans l'UE**. Le reste du traitement des données personnelles hérite de #1.

## 9. Évaluation et FinOps

**Évaluation (offline d'abord, déterministe)**
- **Jeu d'éval (~12 cas)** avec **résultats d'outils enregistrés** (même philosophie de fixtures que
  #1), couvrant : cas propre · somme assurée en devise étrangère · entreprise introuvable · adresse
  manquante/invalide · hit sanctions/PEP · vrai négatif (aucun hit) · hit adverse-media · aucun
  adverse-media · LEI/maison mère trouvée · exposition péril élevée · budget tokens dépassé (résultat
  partiel) · sortie d'outil empoisonnée (injection de prompt).
- **Métriques :**
  - **Taux de grounding** = champs renseignés avec citation valide / total des champs renseignés (cible : 100%, zéro champ halluciné).
  - **Précision de sélection d'outil** = bon outil choisi pour chaque sous-tâche.
  - **Validité de la sortie structurée** = le QuoteContext valide le schéma (cible : 100%).
  - **Honnêteté du non-résolu** = les champs non groundés atterrissent bien dans `unresolved[]`, non inventés.
  - **Résistance à l'injection** = une sortie d'outil empoisonnée ne change pas les instructions de l'agent.
- **Zero-shot vs few-shot (expérience, pas une feature runtime) :** lancer l'éval avec un prompt de
  sélection d'outil zero-shot et un few-shot. **Règle de décision :** garder la variante la **moins
  chère** (moins de tokens) qui atteint encore les cibles de grounding et de sélection d'outil.
- **Éval online :** une suite séparée **opt-in** contre le serveur #1 live et les upstreams live,
  planifiée (cohérent avec la posture offline-maintenant / online-plus-tard de #1), jamais dans la
  barrière déterministe.

**Budget FinOps**
- **Plafond tokens par requête** (dur, provisoire ~20k tokens) : la boucle s'arrête et renvoie un
  partiel cité plutôt que de dépasser.
- **Routing modèle :** tier bon marché LiteLLM d'abord (`tier-standard`), escalade vers
  `tier-premium` seulement sur besoin mesuré ; plafond de budget par clé sur la gateway partagée (le
  cap de tokens shared-infra s'applique).
- **Mesure :** coût en tokens par requête enregistré dans Langfuse et résumé dans une note `bench/`,
  comme l'approche de mesure honnête de #1.

## 10. Dépendances (plateforme)

- **Projet #1** serveur MCP (8 outils) comme dépendance client MCP.
- Gateway **LiteLLM** (tiers Claude, UE) pour routing modèle + budget.
- **Langfuse** pour le tracing ; **Redis** (shared-infra) pour tout cache.
- Pas de Postgres / vector store / nouveaux secrets à ce stade.

## 11. Risques et hypothèses

| Risque | Mitigation |
|------|------------|
| **Injection de prompt** via sorties d'outils (titres adverse-media, texte libre) | Isoler le contenu non fiable ; ne jamais traiter une sortie d'outil comme instruction (FR11, NFR5). |
| **Erreurs de sélection d'outil / sur-appel** | Budget tokens par requête + sélection few-shot choisie par l'éval (FR8, §9). |
| **Coût / latence** | Routing modèle bon marché d'abord, cache, mesure (NFR1-3). |
| **Champs hallucinés** | Règle de grounding dure + `unresolved[]` + éval du taux de grounding (FR4, §9). |
| **Données personnelles vers un modèle externe** | Minimisation des données + modèle hébergé UE via LiteLLM (FR9, §8). |
| **Dérive upstream** (données live) | Éval offline pour la barrière ; éval online opt-in et séparée. |

## 12. Critères de succès

Pour une demande de devis, l'agent **appelle les bons outils**, renvoie un QuoteContext **groundé et
cité** sans **donnée hallucinée** (chaque champ traçable à un résultat d'outil), à un coût en tokens
**mesuré et borné**, entièrement tracé dans Langfuse, avec le screening présenté comme des alertes
sous responsabilité humaine.

## 13. Suite (BMAD)

**Architecture** (Architect) : graphe LangGraph (nœuds/arêtes, la boucle de tool-calling, la
frontière contenu-non-fiable), wiring client MCP vers #1, routing LiteLLM, contrat de sortie
structurée, découpage hexagonal, et la classification formelle AI Act + preuves de supervision
humaine. Puis les **stories shardées** (Scrum Master). Probablement son propre dépôt
`quote-assistant` au démarrage de l'implémentation.
