# Diario de desarrollo: Práctica 3

### [Subpaso 0.1.1: ficheros de partida]
- **Fecha:** 30 dic. 2026
- **Archivos:** `app/`, `tests/`, `scripts/sprites/`, `.gitattributes`, `.editorconfig`
- **Comandos:** `cp -r` desde la carpeta de la Práctica 2
- **Justificación:** se parte de la misma aplicación. `terraform/`, el Makefile y los scripts de infraestructura no se copian: Kubernetes ocupa su lugar.
- **Pruebas:** `diff -r` entre las dos carpetas, sin diferencias.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); copia de los ficheros a petición del usuario.
- **Commit:** irá en el primero del repositorio (0.1.3)

### [Subpaso 0.1.2: qué no se publica]
- **Fecha:** 30 dic. 2026
- **Archivos:** `.gitignore`
- **Comandos:** `git check-ignore` con nombres de prueba
- **Justificación:** el `.gitignore` de la Práctica 2 nombraba cada fichero (`.env.dev`, `.env.prod`), así que `.env.pro` se habría subido. Ahora se ignora todo `.env.*` salvo las plantillas `.example`, y también los kubeconfig, que dan acceso a los clústeres.
- **Pruebas:** `.env.dev`, `.env.pro`, un kubeconfig y el material de referencia quedan ignorados; `.env.pro.example` no.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); escritura del `.gitignore` a petición del usuario.
- **Commit:** irá en el primero del repositorio (0.1.3)

### [Paso 0.1: repositorio]
- **Fecha:** 30 dic. 2026
- **Archivos:** todos los de partida
- **Comandos:** `git init`, `git branch -m main`, `git add`, `git commit`, `git remote add origin`, `git push -u origin main`
- **Justificación:** repositorio público propio para que el historial muestre solo el progreso de esta práctica. `git init` creó la rama `master` (el nombre por defecto de Git); se renombró a `main` antes del primer commit, porque el pipeline se activará con los cambios en `main`.
- **Pruebas:** el repositorio es público y su rama por defecto es `main`; no se han subido secretos ni material de referencia.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); commits y subida a petición del usuario.
- **Commit:** `docs: add Kubernetes roadmap and development diary`

### [Subpaso 0.2.2: kubectl]
- **Fecha:** 30 dic. 2026
- **Archivos:** ninguno
- **Comandos:** `kubectl version --client`, `kubectl config get-contexts`, `kubectl --context k3d-mi-cluster get nodes`
- **Justificación:** se usa el `kubectl` que aporta Docker Desktop dentro de WSL; no hace falta instalar otro.
- **Pruebas:** cliente v1.36.1 contra un clúster v1.35.5 (una versión menor de diferencia, admitida): el nodo del clúster de clase `mi-cluster` responde y está `Ready`.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); comprobación.
- **Commit:** irá en el del paso 0.2

### [Subpaso 0.2.1: Docker y memoria]
- **Fecha:** 30 dic. 2026
- **Archivos:** ninguno
- **Comandos:** `docker ps -a`, `docker stats --no-stream`, `free -h`, `docker stop` de los contenedores de las prácticas 1 y 2
- **Justificación:** los contenedores antiguos (`unless-stopped`) arrancaban con Docker y ocupaban unos 2,3 GB de los 7,6 de WSL, además del puerto 8080 previsto para dev. Se paran sin borrarlos: sus datos siguen en los volúmenes.
- **Pruebas:** solo quedan en marcha los dos contenedores de `mi-cluster`; WSL usa 1,6 GB y tiene 5,8 disponibles. No hace falta ampliar su memoria por ahora.
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); medición y explicación.
- **Commit:** irá en el del paso 0.2

### [Paso 0.2: herramientas]
- **Fecha:** 30 dic. 2026
- **Archivos:** `docs/`
- **Comandos:** script oficial `get-helm-4` con `--version v4.3.3`; `helm version`, `helm list -A`
- **Justificación:** todo se ejecuta en WSL, como en la Práctica 2. Helm 4 por ser la versión principal actual en un proyecto que empieza de cero; versión fijada para que la instalación sea reproducible.
- **Pruebas:** Docker, `kubectl` v1.36.1, k3d v5.9.0, Helm v4.3.3 y `make` responden en Ubuntu; Helm lee las dos *releases* que k3s instala de serie (`traefik` y `traefik-crd`).
- **Asistencia de IA:** Claude Code (Claude Opus 5.6); guía de instalación y comprobación.
- **Commit:** `docs: record tooling setup and first Kubernetes concepts`
