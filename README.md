# PdfCraft Flatpak — dépôt personnel, mis à jour depuis les releases officielles

Ce dépôt empaquette l'application Linux officielle **PdfCraft**
(`storytold/pdfcraft`, licence MIT OR Apache-2.0) en Flatpak et la publie
comme dépôt Flatpak personnel sur GitHub Pages.

## Pourquoi ce dépôt existe

PdfCraft est un atelier PDF open source écrit en Rust (lecture, organisation,
fusion, découpage, OCR, édition, caviardage, signature, formulaires), avec un
CLI et un serveur MCP officiels. C'est aujourd'hui l'un des projets PDF les
plus actifs de GitHub, et le plus proche d'un « Acrobat open source » complet.

- PdfCraft n'est **pas sur Flathub** ; son bundle Flatpak officiel n'est
  distribué que via un dépôt tiers (Flatpark) et les mises à jour de
  l'application sont manuelles (téléchargement d'une nouvelle release).
- Ce dépôt fournit un **remote Flatpak personnel signé**, avec un workflow
  GitHub Actions qui détecte les nouvelles releases stables, construit le
  paquet, signe le dépôt, le déploie sur GitHub Pages et met à jour le
  manifeste.
- Les mises à jour sont ensuite assurées par `uupd` sur Bluefin
  (`flatpak update --user`), comme les autres Flatpaks utilisateur.
- Le **CLI officiel `pdfcraft-cli` et le serveur MCP officiel** sont embarqués
  dans le même Flatpak, avec les modèles OCR officiels.

Ce dépôt n'est **pas affilié à ArtCraft / Learning Machines**, n'est pas
officiel et n'est pas publié sur Flathub. Il utilise l'identifiant Flatpak
officiel `ai.storyteller.pdfcraft` (le même que le bundle amont).

## Chaîne de confiance

| Élément | Qui le contrôle / ce qui est vérifié |
|---|---|
| Code de l'application | Tarball `pdfcraft-<version>-linux-x86_64.tar.gz` téléchargé **uniquement** depuis `github.com/storytold/pdfcraft/releases/...` (URL, SHA-256 et taille épinglés dans le manifeste, digest fourni par l'API GitHub). |
| Version amont | Dernière release stable (`releases/latest`) ; les builds nocturnes sont marqués pré-release et ignorés. |
| Empaquetage Flatpak | Fichiers de ce dépôt (`apply_extra.sh`, wrappers, métadonnées, module `cups-client` repris du manifeste d'empaquetage amont), construits par GitHub Actions. |
| Mise à jour du manifeste | `scripts/resolve-release.py`, exécuté par le workflow planifié. |
| Signature du dépôt Flatpak | Clé GPG dédiée, **clé privée stockée uniquement dans les secrets GitHub Actions** ; clé publique dans `pdfcraft.flatpakrepo`. |
| Hébergement | GitHub Pages pour ce dépôt. |

Ce que cela ne garantit pas :

- même si les releases amont fournissent des signatures `.asc`, ce dépôt
  vérifie le SHA-256 fourni par l'API GitHub et fait confiance au compte
  `storytold/pdfcraft` et à HTTPS ;
- le compte GitHub propriétaire de ce dépôt (et ses secrets Actions) contrôle
  les mises à jour publiées ici ;
- PdfCraft est un projet **très jeune** (créé fin septembre 2026, en alpha
  assumée) : gardez des copies de vos PDF importants avant de les modifier.

## Permissions du Flatpak

Reprises du manifeste Flatpak amont :

- **affichage** : Wayland d'abord, X11 en secours, IPC, GPU (`--device=dri`,
  rendu wgpu/Vulkan) ;
- **fichiers** : `Documents` et `Téléchargements` (les autres emplacements
  passent par le portail de choix de fichiers), `~/.cups` en lecture seule ;
- **impression** : socket CUPS, Avahi, et outils `lp`/`lpstat`/`lpoptions`
  fournis par le module `cups-client` ;
- **accessibilité** : bus AT-SPI (`org.a11y.Bus`) ;
- **polices partagées** : `xdg-data/craft-fonts` en lecture seule ;
- **réseau** : vérification des mises à jour et canaux locaux optionnels ;
- **pas d'accès** au reste du home, ni `flatpak-spawn`, ni le lanceur ArtCraft.

Vérifier après installation :

```bash
flatpak info --user --show-permissions ai.storyteller.pdfcraft
```

## Comment ça marche

- Le Flatpak utilise **extra-data** : le manifeste et les petits fichiers de
  métadonnées sont hébergés ici, et le tarball officiel (≈ 162 Mo, GUI +
  `pdfcraft-cli` + modèles OCR + licences) est téléchargé par Flatpak depuis
  GitHub à l'installation/mise à jour (SHA-256 épinglé).
- `apply_extra` décompresse le tarball dans `/app/extra/pdfcraft` ; les
  wrappers `/app/bin/pdfcraft` (GUI) et `/app/bin/pdfcraft-cli` (CLI + MCP)
  pointent vers `/app/extra/pdfcraft/bin/`, où les binaires retrouvent leurs
  modèles OCR dans `../share/pdfcraft/models`.

## Installer

```bash
flatpak remote-add --user --if-not-exists pdfcraft \
  https://y-solo.github.io/pdfcraft-flatpak/pdfcraft.flatpakrepo
flatpak install --user pdfcraft ai.storyteller.pdfcraft
```

Les mises à jour sont ensuite assurées par `uupd` sur Bluefin
(`flatpak update --user`). Mise à jour manuelle :

```bash
flatpak update --user ai.storyteller.pdfcraft
```

Lancer l'application : `flatpak run --user ai.storyteller.pdfcraft` (ou
l'entrée « PdfCraft » du menu). Le paquet `ai.storyteller.pdfcraft` de Flatpark
utilise le même identifiant : ne gardez qu'un seul remote pour cette app.

## CLI et MCP officiels (embarqués)

Le Flatpak expose aussi le **CLI officiel** et son **serveur MCP stdio
officiel** (opt-in, 217 outils) :

```bash
# CLI : fusion, découpe, extraction, édition, OCR, audit...
flatpak run --user --command=pdfcraft-cli ai.storyteller.pdfcraft --help
flatpak run --user --command=pdfcraft-cli ai.storyteller.pdfcraft combine a.pdf b.pdf --out ab.pdf
flatpak run --user --command=pdfcraft-cli ai.storyteller.pdfcraft split doc.pdf --every 10 --out-dir parts/

# MCP : sans fenêtre, limité à des dossiers existants (lecture / écriture)
flatpak run --user --command=pdfcraft-cli ai.storyteller.pdfcraft mcp \
  --root "$HOME/Documents" \
  --automation-read-root "$HOME/Documents" \
  --automation-write-root "$HOME/Documents"
```

- Le serveur MCP est **lancé par le client MCP** et s'arrête avec lui ; il ne
  démarre jamais tout seul et n'ouvre aucun port réseau.
- `--root`, `--automation-read-root` et `--automation-write-root` limitent les
  fichiers que l'agent peut lire/écrire aux dossiers indiqués (dans le sandbox,
  `Documents` et `Téléchargements` sont accessibles).
- `--compact` réduit le catalogue à un jeu de base + `tool_search`/`tool_call`
  si les 217 outils sont trop volumineux pour le contexte de l'agent.
- Depuis **OpenCode Flatpak** (V2 : `mcp.servers`), en remplaçant
  `VOTRE_UTILISATEUR` par votre nom d'utilisateur :

  ```json
  {
    "$schema": "https://opencode.ai/config.json",
    "mcp": {
      "servers": {
        "pdfcraft": {
          "type": "local",
          "command": [
            "/usr/bin/flatpak-spawn",
            "--host",
            "/usr/bin/flatpak",
            "run",
            "--user",
            "--command=pdfcraft-cli",
            "ai.storyteller.pdfcraft",
            "mcp",
            "--root",
            "/home/VOTRE_UTILISATEUR/Documents",
            "--automation-read-root",
            "/home/VOTRE_UTILISATEUR/Documents",
            "--automation-write-root",
            "/home/VOTRE_UTILISATEUR/Documents"
          ]
        }
      }
    }
  }
  ```

  Ou en ligne de commande dans OpenCode :

  ```bash
  /app/bin/opencode-cli mcp add --global pdfcraft -- \
    /usr/bin/flatpak-spawn --host /usr/bin/flatpak run --user \
    --command=pdfcraft-cli ai.storyteller.pdfcraft mcp \
    --root "$HOME/Documents" \
    --automation-read-root "$HOME/Documents" \
    --automation-write-root "$HOME/Documents"
  ```

## Vérifier ce qui est installé

1. Lire le manifeste : `ai.storyteller.pdfcraft.yml` (URL, SHA-256, taille dans
   le bloc `BEGIN MANAGED EXTRA-DATA`).
2. Lire le workflow : `.github/workflows/publish.yml`.
3. Après installation :
   `flatpak info --user --show-permissions ai.storyteller.pdfcraft`.
