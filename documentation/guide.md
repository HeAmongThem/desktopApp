# Guide de realisation d'une desktop app Python avec pywebview et FastAPI

Ce guide decrit une approche pragmatique pour construire une application desktop en Python avec `pywebview` pour la fenetre native et `FastAPI` pour la logique HTTP interne, puis la distribuer sous forme d'un unique fichier `.exe`.

## 1. Choisir l'architecture

L'architecture la plus simple pour ce type de projet est la suivante :

- `FastAPI` fournit l'interface HTTP locale et la logique metier.
- `pywebview` ouvre une fenetre native qui affiche l'interface via `http://127.0.0.1:<port>`.
- Le serveur `uvicorn` tourne en arriere-plan dans le meme processus ou dans un thread dedie.

Flux de demarrage :

1. Lancer le serveur FastAPI localement sur `127.0.0.1`.
2. Attendre que le serveur soit pret.
3. Ouvrir la fenetre `pywebview` sur l'URL locale.
4. Fermer proprement le serveur quand la fenetre se ferme.

Cette approche est plus simple a faire fonctionner qu'un rendu HTML embarque sans serveur, et elle se prete bien au packaging Windows.

## 2. Structurer le projet

Structure recommandee :

```text
desktopApp/
├── documentation/
│   └── guide.md
├── src/
│   └── desktopapp/
│       ├── __init__.py
│       ├── api.py
│       ├── gui.py
│       ├── models.py
│       └── main.py
├── pyproject.toml
└── README.md
```

Roles des fichiers :

- `api.py` : declaration de l'application FastAPI et des routes.
- `gui.py` : creation de la fenetre `pywebview`.
- `main.py` : point d'entree, orchestration du serveur et de la fenetre.
- `models.py` : modeles Pydantic et objets metier.

## 3. Installer les dependances avec uv

Si le projet n'est pas encore initialise :

```bash
uv init
```

Installer les dependances applicatives :

```bash
uv add "fastapi[standard]" pywebview
```

Installer l'outil de packaging :

```bash
uv add --dev pyinstaller
```

Si les dependances sont deja declarees dans `pyproject.toml`, synchroniser l'environnement :

```bash
uv sync
```

## 4. Ecrire une premiere version propre

Exemple minimal de separation entre API et GUI.

### `src/desktopapp/api.py`

```python
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI()

    @app.get("/")
    def read_root() -> dict[str, str]:
        return {"message": "Hello from FastAPI"}

    @app.get("/health")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    return app
```

### `src/desktopapp/gui.py`

```python
import webview


def open_window(url: str) -> None:
    window = webview.create_window("Desktop App", url)
    webview.start()
```

### `src/desktopapp/main.py`

```python
import socket
import threading
import time

import uvicorn

from desktopapp.api import create_app
from desktopapp.gui import open_window


def find_free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def run_server(port: int) -> None:
    app = create_app()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")


def wait_until_server_ready(host: str, port: int, timeout: float = 10.0) -> None:
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("Le serveur FastAPI n'a pas demarre dans le delai imparti")


def main() -> None:
    port = find_free_port()
    server_thread = threading.Thread(target=run_server, args=(port,), daemon=True)
    server_thread.start()
    wait_until_server_ready("127.0.0.1", port)
    open_window(f"http://127.0.0.1:{port}")


if __name__ == "__main__":
    main()
```

## 5. Ajouter un point d'entree dans pyproject.toml

Ajouter un script facilite l'execution via `uv run` :

```toml
[project.scripts]
desktopapp = "desktopapp.main:main"
```

Ensuite, lancer l'application avec :

```bash
uv run desktopapp
```

Cette commande est preferable a un chemin de fichier ad hoc parce qu'elle repose sur un point d'entree stable.

## 6. Organiser l'interface utilisateur

Deux options principales existent pour le contenu affiche dans `pywebview`.

### Option A: UI servie par FastAPI

Cas simple :

- pages HTML retournees par FastAPI
- CSS et JavaScript statiques servis localement

Avantages :

- mise en place rapide
- peu d'outillage
- packaging plus simple

### Option B: frontend separe

Cas plus avance :

- frontend construit avec React, Vue ou autre
- fichiers statiques generes puis servis localement

Avantages :

- meilleure ergonomie pour une application riche
- frontend mieux structure

Inconvenient :

- packaging plus delicat
- plus de build tooling

Pour un premier projet, l'option A est la plus directe.

## 7. Tester localement pendant le developpement

Pour lancer uniquement l'API pendant le developpement :

```bash
uv run fastapi dev src/desktopapp/api.py
```

Pour lancer l'application desktop complete :

```bash
uv run desktopapp
```

Conseils pratiques :

- ne cree pas une fenetre `pywebview` au niveau global du module
- ne lance pas le serveur au niveau global du module
- garde le demarrage dans une fonction `main()`
- ajoute une route `/health` pour verifier que le serveur est pret

## 8. Preparer la livraison en `.exe` mono-fichier

L'outil le plus simple pour produire un fichier unique Windows est `PyInstaller`.

Commande type :

```bash
uv run pyinstaller --noconfirm --onefile --windowed -n desktopapp src/desktopapp/main.py
```

Explication des options :

- `--onefile` : produit un unique `.exe`
- `--windowed` : evite la console noire Windows pour une app GUI
- `-n desktopapp` : nom du binaire genere

Le binaire final sera generalement dans :

```text
dist/desktopapp.exe
```

## 9. Point important: construire le `.exe` sur Windows

Un `.exe` Windows ne se construit pas de maniere fiable depuis macOS avec le flux standard `PyInstaller`.

En pratique :

- pour produire un `.exe`, il faut faire le build sur Windows
- soit sur une machine Windows
- soit via une CI Windows, par exemple GitHub Actions

Conclusion pratique :

- developpement local possible sur macOS
- build final `.exe` a faire sur Windows

## 10. Gestions des cas frequents avec PyInstaller

Avec `FastAPI`, `uvicorn`, `pywebview` et parfois `pydantic`, certains imports peuvent devoir etre forces.

Si le build echoue ou si l'application packagee ne demarre pas correctement, tester une commande plus explicite :

```bash
uv run pyinstaller \
  --noconfirm \
  --onefile \
  --windowed \
  --name desktopapp \
  --hidden-import uvicorn \
  --hidden-import uvicorn.logging \
  --hidden-import uvicorn.loops \
  --hidden-import uvicorn.protocols \
  --hidden-import uvicorn.lifespan \
  src/desktopapp/main.py
```

Si tu ajoutes des templates HTML, CSS ou JS, il faudra aussi inclure ces ressources dans le packaging avec `--add-data`.

Exemple Windows :

```bash
uv run pyinstaller --onefile --windowed --add-data "src/desktopapp/templates;templates" src/desktopapp/main.py
```

## 11. Pipeline recommande pour aller jusqu'au produit final

Ordre de travail conseille :

1. Creer une structure de package propre dans `src/desktopapp/`.
2. Isoler `FastAPI` dans `api.py`.
3. Isoler `pywebview` dans `gui.py`.
4. Centraliser le demarrage dans `main.py`.
5. Ajouter une route `/health`.
6. Lancer localement avec `uv run desktopapp`.
7. Verifier la fermeture propre de l'application.
8. Ajouter les assets statiques si besoin.
9. Tester le packaging avec `PyInstaller` sur Windows.
10. Corriger les imports ou assets manquants.
11. Valider le `.exe` sur une machine Windows propre.

## 12. Ce qu'il faut eviter dans ce projet

Quelques erreurs frequentes :

- lancer `webview.start()` directement au chargement du module
- lancer `uvicorn.run(...)` directement au chargement du module
- utiliser un port fixe sans verification de disponibilite
- melanger logique GUI, routes API et modeles dans un seul fichier
- essayer de generer le `.exe` Windows final depuis macOS

## 13. Outils utiles pour la suite

Outils recommandes :

- `ruff` pour le linting
- `pytest` pour les tests
- `pyinstaller` pour le packaging
- `httpx` pour tester l'API locale

Installation :

```bash
uv add --dev ruff pytest httpx pyinstaller
```

## 14. Strategie de realisation conseillee pour ton projet actuel

Pour ton projet, la suite logique est :

1. Remplacer le fichier actuel par une vraie structure de package `src/desktopapp/`.
2. Mettre le serveur FastAPI dans une fonction `create_app()`.
3. Demarrer `uvicorn` dans un thread daemon.
4. Ouvrir `pywebview` seulement une fois le serveur joignable.
5. Ajouter un script `[project.scripts]` pour lancer l'application avec `uv run desktopapp`.
6. Preparer ensuite une phase de build Windows avec `PyInstaller`.

## 15. Resume

La voie la plus robuste pour atteindre ton objectif est :

- `uv` pour gerer dependances et execution
- `FastAPI` comme backend local
- `pywebview` comme conteneur desktop natif
- `PyInstaller --onefile --windowed` pour produire le `.exe`
- build final sur Windows, pas sur macOS

Si tu suis cette sequence, tu auras un projet plus simple a maintenir, plus facile a debugger, et compatible avec une distribution en fichier unique.