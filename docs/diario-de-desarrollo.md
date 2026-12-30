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
