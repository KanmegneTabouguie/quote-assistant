# Stories — Quote Assistant (#2)

- **Rôle BMAD :** Scrum Master (backlog shardé)
- **Projet :** #2 · mono-agent · consomme #1
- **Date :** 2026-12-10 · **Statut :** brouillon
- **Entrées :** [prd.fr.md](prd.fr.md) · [architecture.fr.md](architecture.fr.md) · **Version anglaise :** [stories.md](stories.md)

Les stories sont groupées par épique (E0-E8 de l'architecture). Chacune a des critères d'acceptation
(CA) et un lien **Trace** vers l'exigence PRD ou la décision d'architecture qu'elle satisfait. `★`
marque le sous-ensemble **MVP** (le chemin heureux du §4.1 du PRD). Dans le dépôt d'implémentation,
chaque story devient son propre fichier (comme le `docs/stories/` de #1).

## Vue d'ensemble des épiques

| Épique | Thème | Stories |
|------|-------|---------|
| E0 | Fondations et CI | S0.1-S0.3 |
| E1 | Client MCP et découverte d'outils | S1.1-S1.3 |
| E2 | Boucle LangGraph et grounding | S2.1-S2.4 |
| E3 | Sortie structurée et citations | S3.1-S3.3 |
| E4 | Budget guard et routing LiteLLM | S4.1-S4.3 |
| E5 | Alertes screening et acquittement humain | S5.1-S5.3 |
| E6 | Tracing Langfuse | S6.1-S6.2 |
| E7 | Harnais d'éval offline | S7.1-S7.4 |
| E8 | Démo Streamlit | S8.1-S8.2 |

**Coupe MVP (chemin heureux) :** S0.1, S0.2, S1.1, S1.2, S2.1, S2.2, S2.3, S2.4, S3.1, S3.2, S3.3,
S4.1, S4.2, S6.1, S8.1. Les cas limites, l'UX d'acquittement, le harnais d'éval complet et
l'expérience zero/few-shot suivent.

---

## E0 — Fondations et CI

### ★ S0.1 — Scaffold du projet (hexagonal)
*En tant qu'ingénieur, je veux un projet uv en découpage hexagonal pour que le cœur reste sans framework et testable.*
- **CA :** `uv sync` fonctionne ; les packages `domain/`, `application/`, `infrastructure/` existent ; `uv run ruff check .` et `uv run mypy src` passent sur le squelette.
- **Trace :** NFR7 · architecture §3.

### ★ S0.2 — Barrière CI
*En tant qu'ingénieur, je veux une CI qui lance lint, type-check et tests à chaque push pour imposer la qualité.*
- **CA :** GitHub Actions lance ruff + mypy --strict + pytest ; la barrière est rouge au moindre échec ; miroir des workflows de #1 (plus sécurité/supply-chain).
- **Trace :** NFR7.

### S0.3 — Configuration pilotée par l'environnement
*En tant qu'opérateur, je veux tous les réglages depuis l'environnement pour qu'aucun secret ne vive dans le dépôt.*
- **CA :** les réglages chargent l'endpoint LiteLLM, les tiers modèle, le plafond tokens, les clés Langfuse optionnelles et la commande de lancement de #1 depuis l'env ; `.env.example` présent ; LLM/trace en no-op clair ou erreur explicite si absent.
- **Trace :** NFR5 · §7, §10.

## E1 — Client MCP et découverte d'outils

### ★ S1.1 — Adaptateur client MCP stdio (ToolPort)
*En tant qu'agent, je veux me connecter à #1 via stdio et découvrir ses outils pour pouvoir les appeler.*
- **CA :** l'adaptateur lance `uv run underwriting-tools`, initialise et liste les 8 outils ; testé unitairement contre un serveur stub ; implémente `ToolPort`.
- **Trace :** FR2 · AD3.

### ★ S1.2 — Invocation d'outil avec échec gracieux
*En tant qu'agent, je veux appeler un outil avec des args structurés et gérer les échecs pour qu'un outil fautif ne casse jamais la boucle.*
- **CA :** un appel valide renvoie un résultat typé ; un outil en échec/absent produit une erreur gérée routée vers `unresolved[]` ; aucune exception non gérée.
- **Trace :** FR3, NFR4.

### S1.3 — Catalogue d'outils exposé au graphe
*En tant que planificateur, je veux les outils découverts et leurs schémas d'args disponibles pour que le modèle choisisse parmi eux.*
- **CA :** le graphe peut énumérer les actions appelables avec leurs schémas d'args JSON.
- **Trace :** FR3.

## E2 — Boucle LangGraph et grounding

### ★ S2.1 — Contrats domaine et règle de grounding
*En tant qu'ingénieur, je veux QuoteRequest/QuoteContext/Citation/Alert typés et une règle de grounding pour qu'aucun champ n'existe sans résultat d'outil.*
- **CA :** modèles domaine purs (Pydantic v2) ; la règle rejette un champ sans citation ; les champs non groundés vont dans `unresolved[]` ; testé sans modèle.
- **Trace :** FR4, §5 · AD2.

### ★ S2.2 — Assemblage déterministe (Observe)
*En tant qu'agent, je veux que le code mappe les résultats d'outils vers des champs QuoteContext avec citations pour un assemblage déterministe.*
- **CA :** avec des résultats d'outils enregistrés, l'assemblage produit les champs cités attendus sans LLM ; même entrée → même sortie.
- **Trace :** FR4, FR6 · AD2, AD4.

### ★ S2.3 — Squelette du graphe LangGraph
*En tant qu'agent, je veux le graphe Plan→CallTool→Observe→BudgetGuard→Finalize avec terminaison bornée.*
- **CA :** un run scripté (LlmPort factice) se termine par chaque voie de sortie (terminé / plus rien à grounder / budget) et renvoie un QuoteContext validé.
- **Trace :** FR3, §4 · AD1.

### ★ S2.4 — Nœud Plan avec frontière contenu-non-fiable
*En tant qu'agent, je veux que le modèle propose le prochain outil+args sans traiter le texte d'outil comme instruction.*
- **CA :** Plan renvoie une action valide ou la complétion ; une sortie d'outil empoisonnée (injection) ne modifie pas les instructions de l'agent (testé).
- **Trace :** FR3, FR11, NFR5 · AD5.

## E3 — Sortie structurée et citations

### ★ S3.1 — Schéma d'action (function calling forcé)
*En tant qu'agent, je veux que le modèle émette un schéma d'action validé pour éviter tout parsing de texte libre.*
- **CA :** une sortie modèle malformée est rejetée et réessayée ; une action valide (outil + args) valide le schéma Pydantic.
- **Trace :** FR5 · AD4.

### ★ S3.2 — Citations par champ
*En tant que reviewer, je veux que chaque champ renseigné cite son outil, sa source et son fetched_at.*
- **CA :** aucun champ renseigné sans citation ; le taux de grounding est calculable depuis la sortie.
- **Trace :** FR6, §12.

### ★ S3.3 — Résumé advisory déterministe
*En tant que souscripteur, je veux un résumé lisible rendu depuis le QuoteContext, sans LLM.*
- **CA :** résumé rendu par template ; ne contient rien d'absent du QuoteContext ; étiqueté généré par IA / advisory.
- **Trace :** FR5, FR12 · AD4.

## E4 — Budget guard et routing LiteLLM

### ★ S4.1 — Adaptateur chat LiteLLM (LlmPort)
*En tant qu'agent, je veux l'accès modèle via LiteLLM (UE), tier bon marché par défaut, renvoyant l'usage tokens.*
- **CA :** l'adaptateur renvoie le contenu + l'usage tokens ; `tier-standard` par défaut ; aucune clé provider dans le dépôt.
- **Trace :** NFR3, FR9 · AD6.

### ★ S4.2 — Nœud BudgetGuard
*En tant qu'opérateur, je veux un plafond tokens par requête dur pour qu'une boucle emballée ne draine pas le budget.*
- **CA :** avec un plafond bas, la boucle s'arrête et renvoie un résultat partiel cité, marqué budget-capped.
- **Trace :** FR8, NFR1 · AD7.

### S4.3 — Politique d'escalade modèle
*En tant qu'opérateur, je veux l'escalade vers tier-premium seulement sur besoin mesuré.*
- **CA :** l'escalade se déclenche selon une règle configurable ; par défaut on reste sur le tier bon marché.
- **Trace :** NFR3.

## E5 — Alertes screening et acquittement humain

### S5.1 — Résultats de screening en alertes
*En tant que reviewer conformité, je veux les hits sanctions/PEP et adverse-media en alertes, jamais une décision.*
- **CA :** les hits mappent vers des objets `Alert` ; aucun champ de décision auto ; les alertes portent leur citation.
- **Trace :** FR7, §8.

### S5.2 — Acquittement humain dans la démo
*En tant que reviewer conformité, je veux acquitter les alertes avant que le contexte soit marqué complet.*
- **CA :** une alerte non acquittée bloque l'état « complet » dans l'UI.
- **Trace :** FR7 · §9 gouvernance.

### S5.3 — Opt-in screening respecté
*En tant qu'opérateur, je veux le screening OFF par défaut (hérité de #1) et le skip rendu explicite.*
- **CA :** screening désactivé → le QuoteContext note le screening non effectué (dans `unresolved[]`) ; pas de crash.
- **Trace :** FR7 · AD3.

## E6 — Tracing Langfuse

### ★ S6.1 — TracePort + adaptateur Langfuse
*En tant qu'opérateur, je veux une trace Langfuse par requête pour la traçabilité AI Act.*
- **CA :** chaque requête produit exactement une trace ; no-op si Langfuse non configuré.
- **Trace :** FR10, NFR6 · §8, §10.

### S6.2 — Spans par nœud et appel d'outil
*En tant qu'opérateur, je veux des spans par nœud et par outil avec tokens, latence, tier modèle et source d'outil.*
- **CA :** spans présents avec les attributs attendus ; alimentent la mesure FinOps.
- **Trace :** FR10, NFR6 · §10.

## E7 — Harnais d'éval offline

### S7.1 — Fixtures de résultats d'outils enregistrés (~12 cas)
*En tant qu'ingénieur, je veux des résultats d'outils enregistrés couvrant les cas du PRD pour une éval déterministe.*
- **CA :** les fixtures couvrent les cas du §9 (propre, devise étrangère, introuvable, adresse manquante, hit sanctions, vrai négatif, adverse-media hit/aucun, LEI/maison mère, péril élevé, budget dépassé, injection).
- **Trace :** §9, NFR8.

### S7.2 — LlmPort factice scripté
*En tant qu'ingénieur, je veux des choix d'outils scriptés déterministes pour que l'éval ne nécessite aucun modèle live.*
- **CA :** l'éval tourne sans modèle ni réseau live.
- **Trace :** NFR8 · AD2.

### S7.3 — Calcul des métriques et barrière
*En tant qu'ingénieur, je veux les métriques d'éval assertées en CI.*
- **CA :** taux de grounding, précision de sélection d'outil, validité de sortie structurée, honnêteté du non-résolu, résistance à l'injection sont calculés et assertés contre les cibles.
- **Trace :** §9, §12.

### S7.4 — Expérience zero-shot vs few-shot
*En tant qu'ingénieur, je veux comparer la sélection d'outil zero-shot et few-shot et garder la variante la moins chère qui passe.*
- **CA :** un rapport de comparaison (tokens + métriques) est produit ; la règle de décision sélectionne la variante la moins chère atteignant les cibles.
- **Trace :** §9 (expérience).

## E8 — Démo Streamlit

### ★ S8.1 — UI locale minimale
*En tant que souscripteur, je veux soumettre une demande et voir un QuoteContext cité avec un lien de trace.*
- **CA :** une demande rend le QuoteContext avec citations par champ, un lien de trace Langfuse et l'étiquetage advisory ; local seulement.
- **Trace :** FR12, §4.

### S8.2 — UX d'acquittement des alertes
*En tant que reviewer conformité, je veux que l'UI présente les alertes de screening à acquitter.*
- **CA :** l'UI impose l'acquittement (lié à S5.2) avant de marquer complet.
- **Trace :** FR7, FR12.

---

## Séquence suggérée

1. **Fondations :** S0.1 → S0.2 → S0.3.
2. **Atteindre le modèle + les outils :** S1.1 → S1.2 → S4.1.
3. **Boucle cœur (MVP) :** S2.1 → S2.2 → S2.3 → S2.4 → S3.1 → S3.2 → S3.3 → S4.2 → S6.1 → S8.1. **MVP fait.**
4. **Conformité + ops :** S5.1 → S5.2 → S5.3 → S6.2 → S1.3 → S4.3.
5. **Éval :** S7.1 → S7.2 → S7.3 → S7.4.
6. **Finition :** S8.2.

## Suite (BMAD)

Dev + QA par story, dans un dépôt dédié `quote-assistant`, chaque story livrée derrière la barrière
CI (S0.2) avec ses critères d'acceptation comme tests. Les ADR (AD1-AD8) écrits en fichiers
`docs/adr/` au fil de l'implémentation, selon la convention de #1.
