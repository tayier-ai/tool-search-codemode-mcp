# Rapport d'audit v3 — Profils IDE, tri des 43 serveurs MCP et Tool Search côté IDE

* **Date :** 2026-11-29 — **Version :** v3 (complète v1 et v2 sans les supprimer)
* **Dossier article :** `articles/22_ANATOMIE_MCP_TOOL_SEARCH/`

---

## 1. Comment les IDE gèrent Tool Search (vérifié)

| Client / IDE | Tool Search natif ? | Comportement observé / documenté | Action appliquée / recommandée |
| :--- | :--- | :--- | :--- |
| **Claude Code CLI** | **Oui** (`MCPSearch`, `ENABLE_TOOL_SEARCH`) | `true` (ou défaut) : diffère les schémas MCP ; `auto[:N]` déclenche au seuil du contexte ; `false` charge tout. | `.claude/settings.json` créé dans le projet avec `ENABLE_TOOL_SEARCH="true"`. |
| **Antigravity** | **Chargement paresseux intégré** | Affiche la liste des noms d'outils (`Lazy:`) et lit les schémas JSON à la demande avant `call_mcp_tool`. | Alléger la config globale (55 entrées dont d'anciens alias et #19 à 92 outils). |
| **Cursor** | **Non (natif absent)** | Historiquement plafonné / dégradé autour de 40–80 outils actifs ; recommande le tri manuel ou une passerelle hub. | Passer `.mcp.json` en profil **`project-core`** (~40 outils) + passerelle `#36`. |
| **Claude Desktop / VS Code** | **Non (sur serveurs `.mcp.json` / stdio)** | Charge directement les outils des serveurs déclarés. | Idem : profil **`project-core`** ou **`gateway`** + passerelle `#36`. |

---

## 2. Tri des 43 serveurs : lesquels garder dans l'IDE vs appeler via `#36` ?

### A. À retirer du chargement direct
* **Doublon exact :** `07-codefocus-precicd-auditor` exécute le **même** script que `codefocus` (`07_codefocus_precicd_auditor/canal_mcp/mcp_server.py`). En config globale Cursor (`~/.cursor/mcp.json`, 59 entrées) et Antigravity (`~/.gemini/antigravity/mcp_config.json`, 55 entrées), une quinzaine d'anciens alias (`01-web-assets-manager`, `mcp-03-media-quality-auditor`, etc.) dupliquent également les serveurs actifs.
* **Cassé dans ce dépôt :** `23-hotel-concierge-agent-mcp` échoue au démarrage (`ModuleNotFoundError: No module named 'core.contracts'`, car il pointe vers un dossier `05_AGENT_STORE/...` absent du dépôt).

### B. Gardés en accès direct dans `.mcp.json` (profil `project-core` — 7 serveurs, 40 outils Python)
* `36-tool-search-codemode-mcp` (6 outils) — **Passerelle** vers toute la flotte sur demande.
* `codefocus` (6 outils) — Audit qualité pré-commit imposé par `AGENTS.md`.
* `08-docker-deployment-launcher` (12 outils) — Déploiement production imposé par `AGENTS.md`.
* `09-dev-lifecycle-launcher` (7 outils) — Démarrage / santé FastAPI + Vite.
* `06-orchestrateur-devis-client` (6 outils) — Chiffrage NF P01-012 / PDF du projet e-commerce.
* `10-code-splitter-auditor` (3 outils) — Contrôle du budget de lignes (< 350 lignes).
* `shadcn-ui-registry` (`npx`, conservé comme clé protégée).

### C. Déplacés hors du chargement direct (toujours appelables à la demande via `#36`)
* **Usine média / contenu :** `14`, `16-2`, `18`, `19` (92 outils à lui seul ; profil `entrypoints` = 10 outils configuré dans `FLEET_REGISTRY`), `35`.
* **Autres projets indépendants :** `23` (hôtel, cassé ici), `28` (CV ATS), `29` (Bio-Atlas médical, 18 outils), `34` (mouvement humanoïde 3D, 15 outils), `m09`/`m10`/`m11` (mini-MCP destinés au runtime des copilotes, pas à l'IDE).
* **Outils ponctuels / spécialisés :** `01`..`05`, `11`, `12`, `12b`, `13`, `15`, `16`, `17`, `20`, `21`, `22`, `24`, `25`, `26`, `27`, `30`, `31` (34 outils), `32`, `33`.

---

## 3. Résultat mesuré dans ce dépôt

| État | Serveurs dans `.mcp.json` | Outils Python exposés | Estimation tokens (`chars / 4`) |
| :--- | :---: | :---: | :---: |
| Avant (`full`, avec doublon `#07` et `#19` à 92 outils) | 43 | 437 | ≈ 105 422 |
| **Après (`project-core` + `#36` + `#19` profil `entrypoints` dans le registre)** | **7** (dont `npx`) | **40** | **≈ 6 724** (**-93,6 %**) |

L'ancienne liste complète est archivée sans perte dans `.mcp.full.json`.

**Comment `#36` accède au reste sans qu'ils soient dans `.mcp.json` :**
`FleetCatalogAstScannerAdapter` lit désormais `outils_internes/mcp_shared/fleet_registry.py` en plus de `.mcp.json`, et `McpStdioProxyAdapter` transmet les variables `env` de chaque serveur. Même avec un `.mcp.json` réduit, `tool_search_discover` et `tool_search_invoke` retrouvent et exécutent `#19`, `#02`, `#31`, `m09`, etc.

---

## 4. À faire manuellement sur votre poste (configs hors dépôt)

Pour ne pas modifier vos fichiers globaux sans votre action explicite, voici les commandes pour appliquer ces profils à Cursor / Antigravity / Claude Desktop :
* `python outils_internes/install_mcp.py --all-targets --profile project-core` *(profil léger)*
* `python outils_internes/install_mcp.py --all-targets --profile gateway` *(uniquement `#36` + `codefocus` + `#08`)*
* `python outils_internes/install_mcp.py --all-targets --profile full` *(tous sauf doublon `07` et `#23` cassé, avec `#19` en mode 10 outils)*
* Nettoyer manuellement dans `~/.cursor/mcp.json` et `~/.gemini/antigravity/mcp_config.json` les anciens alias hérités (`01-web-assets-manager`, `mcp-03-*`, `07-auditeur-qualite-precicd`, etc.), car `install_mcp.py` préserve les clés existantes par défaut.
