# Architecture : Quote Assistant (#2)

- **Rôle BMAD :** Architect (HLD + décisions clés)
- **Projet :** #2 (Niveau 0 Fondations) · mono-agent · consomme #1
- **Date :** 2026-12-10 · **Statut :** brouillon
- **Entrées :** [prd.fr.md](prd.fr.md) · [project-brief.md](project-brief.md) · **Version anglaise :** [architecture.md](architecture.md)

## 1. Contexte (qui parle à quoi)

L'agent se place entre un humain (une UI Streamlit locale minimale) et trois services shared-infra :
le **serveur MCP #1** (outils), la gateway **LiteLLM** (modèles) et **Langfuse** (traces). Il appelle
des outils et un modèle ; il n'écrit rien.

```mermaid
flowchart LR
  U["Souscripteur<br/>UI Streamlit locale"] -->|demande de devis| A(("Quote Assistant<br/>agent LangGraph"))
  A -->|"MCP stdio: list/call outils"| M["#1 underwriting-data-tools<br/>serveur MCP, 8 outils"]
  A -->|"chat + schéma d'action"| L["gateway LiteLLM<br/>tiers Claude, UE"]
  A -->|spans, tokens| T["Langfuse"]
  A -->|"QuoteContext groundé et cité"| U
  M -->|lecture seule| X[("Upstreams publics<br/>BAN, INSEE, GLEIF, yente, GDELT")]
```

## 2. Drivers d'architecture (issus du PRD)

| Driver | Source | Conséquence sur la conception |
|--------|--------|---------------------------|
| Zéro donnée hallucinée (grounding) | FR4, §12 | La logique d'assemblage est déterministe ; un champ n'existe que depuis un résultat d'outil |
| Coût borné | NFR1, FinOps | Un nœud **budget-guard** ; routing modèle bon marché d'abord |
| Sûr face à l'injection | FR11, NFR5 | La sortie d'outil entre dans un canal **observations** séparé, jamais dans les instructions |
| Supervision humaine (AI Act) | §8 | Alerte-pas-décision ; acquittement explicite ; étiquetage advisory |
| Observable | FR10, NFR6 | Une trace Langfuse par requête, un span par nœud/appel d'outil |
| Testable + éval déterministe | NFR7-8 | LLM et MCP derrière des **ports** ; éval offline sur résultats d'outils enregistrés |

## 3. Style : hexagonal (ports et adaptateurs)

Le **cœur** (domaine + application) ne connaît ni LangGraph, ni LiteLLM, ni MCP, ni Streamlit. Ce
sont des **adaptateurs** derrière des ports. Cela garde la logique de grounding/assemblage pure et
testable unitairement, sans modèle live ni réseau.

```mermaid
flowchart TB
  subgraph Adapters ["Infrastructure / adaptateurs"]
    UI["UI Streamlit"]
    GRAPH["Orchestrateur LangGraph"]
    MCP["Client MCP stdio vers #1"]
    LLM["Adaptateur chat LiteLLM"]
    TRACE["Tracer Langfuse"]
    CLK["Horloge système"]
  end
  subgraph App ["Application"]
    UC["Use-case AssembleQuoteContext"]
    P1{{LlmPort}}
    P2{{ToolPort}}
    P3{{TracePort}}
    P4{{ClockPort}}
  end
  subgraph Domain ["Domaine (pur)"]
    D1["QuoteRequest / QuoteContext"]
    D2["Citation / Alert"]
    D3["Règles de grounding"]
  end
  UI --> GRAPH
  GRAPH --> UC
  UC --> P1
  UC --> P2
  UC --> P3
  UC --> P4
  UC --> D1
  UC --> D2
  UC --> D3
  P1 -. impl .- LLM
  P2 -. impl .- MCP
  P3 -. impl .- TRACE
  P4 -. impl .- CLK
```

**Responsabilités par couche**

- **domain/** objets de valeur et règles purs : `QuoteRequest`, `QuoteContext`, `Citation`, `Alert`,
  et la **règle de grounding** (un champ n'est valide qu'avec une citation ; sinon `unresolved[]`).
  Aucune I/O, aucun LLM, aucun framework.
- **application/** le use-case `AssembleQuoteContext` et les **ports** : `LlmPort` (proposer la
  prochaine action : outil + args), `ToolPort` (lister/appeler les outils de #1), `TracePort`,
  `ClockPort` (`fetched_at` déterministe en test).
- **infrastructure/** adaptateurs : le graphe **LangGraph** qui pilote la boucle, le **client MCP
  stdio** vers #1, l'adaptateur chat **LiteLLM**, le tracer **Langfuse**, l'UI **Streamlit**.

Pourquoi LangGraph est un adaptateur, pas le cœur : l'*orchestration* de la boucle est un choix de
framework ; la *décision de ce qui est groundé* est de la logique domaine. Les séparer est ce qui
permet à l'éval offline de rejouer des résultats d'outils enregistrés à travers la même logique
d'assemblage, sans LLM.

## 4. La boucle de l'agent (graphe LangGraph)

Une requête = un run tracé de ce graphe. Les sorties d'outils sont des **observations** ; elles ne
sont jamais concaténées dans le system prompt ni traitées comme instructions (la frontière
d'injection).

```mermaid
stateDiagram-v2
  [*] --> Plan
  Plan --> CallTool: le modèle choisit un outil + args
  Plan --> Finalize: le modèle dit "terminé" / plus rien à grounder
  CallTool --> Observe: résultat d'outil (observation non fiable)
  Observe --> BudgetGuard
  BudgetGuard --> Plan: budget OK
  BudgetGuard --> Finalize: budget dépassé (renvoyer partiel)
  Finalize --> [*]: QuoteContext validé + résumé
```

| Nœud | Responsabilité | Port utilisé |
|------|----------------|-----------|
| **Plan** | Demander au modèle (borné) le prochain outil + args structurés, ou "terminé". Seuls la requête et le contexte structuré déjà construit sont en scope, pas le texte brut d'outil comme instruction. | `LlmPort` |
| **CallTool** | Invoquer l'outil #1 choisi avec des args validés. | `ToolPort` |
| **Observe** | Mapper le résultat d'outil vers un champ du QuoteContext **avec citation**, ou vers `unresolved[]`. Domaine pur. | - |
| **BudgetGuard** | Sommer l'usage tokens ; si au-dessus du plafond, router vers Finalize avec un résultat partiel cité. | usage tokens du `LlmPort` |
| **Finalize** | Valider le QuoteContext contre le schéma ; rendre le court résumé advisory via un **template déterministe** (sans LLM) ; marquer les hits de screening comme alertes à acquitter. | aucun (domaine pur) |

**Terminaison de la boucle :** le modèle signale la fin, ou aucun outil ne peut grounder un champ
restant, ou le budget tokens est atteint. Il y a toujours une sortie bornée.

**Note déterminisme :** seul **Plan** (sélection d'outil) est piloté par le modèle, donc non
déterministe ; le grounding, l'assemblage et le résumé sont déterministes. Ce découpage est ce qui
permet à l'éval offline de rejouer des résultats d'outils enregistrés à travers le même code avec un
`LlmPort` factice scripté. Les outils indépendants (géocodage, entreprise, FX) sont appelés
**séquentiellement** dans #2 pour la clarté ; le fan-out parallèle des outils indépendants est noté
comme optimisation future de latence.

## 5. Contrats de données

- **QuoteRequest** (entrée) : `address?`, `company_or_siren?`, `sum_insured`, `currency`.
- **QuoteContext** (sortie) : les champs du §5 du PRD, chaque valeur renseignée enveloppée d'une
  **Citation** (`tool`, `source`, `fetched_at`), plus `alerts[]` (screening, sous responsabilité
  humaine) et `unresolved[]`.
- Le **QuoteContext final est assemblé par du code domaine déterministe** à partir des observations
  d'outils (chaque champ copié depuis un résultat d'outil avec sa citation), **non émis par le
  modèle**, donc le modèle ne peut pas introduire un champ non groundé. La sortie structurée du
  modèle (function/tool calling avec un modèle Pydantic) sert **uniquement à ses décisions d'action**
  (le prochain outil et ses arguments). Le résumé lisible est rendu depuis le QuoteContext par un
  **template déterministe** (sans LLM).

## 6. Wiring du client MCP vers #1

Le `ToolPort` est implémenté par un **client MCP stdio** (la classe `Client` du SDK officiel `mcp`)
qui lance #1 en sous-processus (`uv run underwriting-tools`), découvre ses 8 outils une fois, et les
expose au graphe comme outils appelables. On parle à #1 **via le protocole**, pas en important son
code : la frontière protocolaire donne réutilisation, isolation, et la même posture de sécurité que
n'importe quel autre client (deny-by-default, screening off sauf activation).

## 7. Routing modèle (LiteLLM)

Le `LlmPort` est implémenté par un adaptateur chat **LiteLLM** : `tier-standard` (bon marché) par
défaut, escalade vers `tier-premium` seulement sur besoin mesuré. Le budget est imposé de deux
façons : un **plafond tokens par requête** dans le graphe (BudgetGuard) et le **budget par clé** sur
la gateway partagée. Le modèle est joint **dans l'UE** ; aucune clé provider ne vit dans ce dépôt.

## 8. Sécurité et threat model (centré injection, STRIDE-lite)

| Menace | Vecteur | Mitigation |
|--------|--------|------------|
| **Injection de prompt** | Titres adverse-media / texte libre entreprise dans un résultat d'outil | La sortie d'outil est une **observation**, isolée des instructions ; le modèle ne l'exécute jamais (FR11). |
| **Falsification de décision** | Modèle qui "décide" un résultat de sanctions | Screening **alerte-pas-décision** ; le code déterministe remonte les hits ; un humain acquitte (FR7). |
| **Divulgation d'information** | Données personnelles envoyées au modèle | **Minimisation des données** (FR9) : seulement les champs nécessaires ; noms de personnes traités avec soin ; modèle UE. |
| **Déni de portefeuille** | Boucle outil/modèle incontrôlée | **Budget guard** + boucle bornée + cap par clé (FR8, NFR1). |
| **Élévation via #1** | Agent invoquant des outils interdits | Hériter du deny-by-default + allowed-tools de #1 ; screening off sauf activation explicite. |

Un threat model complet (diagramme de flux + frontières de confiance) est un doc de suite ; ce
tableau est l'ensemble de travail que la conception traite déjà.

## 9. Classification AI Act et preuves de supervision

**Classification :** évalué **haut risque par le domaine** (évaluation de risque en assurance,
Annexe III de l'AI Act). On applique les obligations haut risque de façon proactive. Mapping
obligation vers preuve de conception :

| Obligation | Comment c'est satisfait | Artefact |
|------------|---------------|----------|
| Transparence | Sortie étiquetée générée par IA / advisory | FR12 / UI Streamlit |
| Supervision humaine | Assistance seule ; pas de tarif/décision ; acquittement explicite des alertes | FR7, §4 Finalize |
| Traçabilité | Une trace Langfuse par requête (outils, tokens, modèle) | FR10, §10 |
| Robustesse | Isolation du contenu non fiable ; test d'injection | FR11, §8 |
| Gouvernance des données | Minimisation ; modèle UE ; pas de nouveau stockage PII | FR9, §8 |
| Tenue des registres | Résultats d'éval + notes tokens/coût versionnés | §11, `bench/` |

La note de conformité formelle (et un diagramme de flux de données) sont finalisées avant la
clôture de l'implémentation.

## 10. Observabilité

Une **trace Langfuse par requête** ; un **span par nœud du graphe et par appel d'outil**, portant
le nombre de tokens, la latence, le tier modèle, et le `source` de l'outil. C'est à la fois la preuve
de traçabilité AI Act et l'alimentation de la mesure FinOps.

## 11. Testabilité et évaluation

- **Unitaire :** les règles de grounding domaine et le mapping Observe sont purs, testés sans modèle.
- **Offline (barrière déterministe) :** le use-case tourne contre des **résultats d'outils
  enregistrés** et un **LlmPort factice** (choix d'outils scriptés), scorant les métriques du §9 du
  PRD. Aucun réseau live, aucun coût modèle, donc CI déterministe.
- **Online (opt-in, plus tard) :** le vrai graphe contre le serveur #1 live + upstreams live ;
  jamais dans la barrière déterministe (cohérent avec #1).

## 12. Décisions d'architecture (résumé ADR)

| # | Décision | Choisi | Alternative principale | Pourquoi |
|---|----------|--------|------------------|-----|
| AD1 | Orchestration | **LangGraph** | boucle maison ; LangChain AgentExecutor | Nœuds/arêtes explicites = traçable, testable, frontière d'injection claire |
| AD2 | Où vit le grounding | **Domaine, LLM à la périphérie** | grounding dans le prompt | Permet l'éval offline déterministe et les tests unitaires sans modèle |
| AD3 | Consommation de #1 | **Client MCP via stdio** | importer #1 comme librairie | Frontière protocolaire = réutilisation, isolation, même posture de sécurité que tout client |
| AD4 | Sortie + assemblage | **QuoteContext assemblé par le code ; schéma forcé seulement pour les décisions d'appel d'outil ; résumé par template** | le modèle émet tout le QuoteContext | Garantit le grounding : le modèle ne peut pas introduire un champ non groundé |
| AD5 | Contenu non fiable | **Canal observations séparé** | texte d'outil dans le system prompt | Mitigation d'injection cœur |
| AD6 | Accès modèle | **Gateway LiteLLM (UE)** | SDK provider direct | Routing, budget par clé, multi-modèle, UE, aucune clé dans le dépôt |
| AD7 | Contrôle du coût | **Nœud budget-guard + boucle bornée** | faire confiance au modèle pour s'arrêter | Cap FinOps dur, protection déni de portefeuille |
| AD8 | Éval | **Offline déterministe (résultats enregistrés)** | éval live uniquement | Barrière stable ; éval online opt-in |

Chacune devient un court fichier ADR dans le dépôt d'implémentation (comme le `docs/adr/` de #1).

## 13. Suite (BMAD)

**Stories shardées** (Scrum Master) groupées par épique : (E1) client MCP + découverte d'outils ·
(E2) la boucle LangGraph + grounding · (E3) sortie structurée + citations · (E4) budget guard +
routing LiteLLM · (E5) alertes screening + acquittement humain · (E6) tracing Langfuse · (E7)
harnais d'éval offline · (E8) démo Streamlit. Puis l'implémentation dans un dépôt dédié
`quote-assistant`.
