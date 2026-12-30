# Conceptos para estudiar: Práctica 3

## Índice

- **Arquitectura de Kubernetes**
  - [Las herramientas: Docker, k3d, kubectl y Helm](#las-herramientas-docker-k3d-kubectl-y-helm)
  - [Kubeconfig y contextos](#kubeconfig-y-contextos)
  - [Diferencia de versiones entre kubectl y el clúster](#diferencia-de-versiones-entre-kubectl-y-el-clúster)

---

## Arquitectura de Kubernetes

### Las herramientas: Docker, k3d, kubectl y Helm
- **Qué es:** cuatro programas con trabajos distintos.
  - **Docker** ejecuta contenedores en una máquina. Aquí, cada *nodo* del clúster es un contenedor.
  - **k3d** crea y borra clústeres: arranca contenedores de Docker con **k3s** dentro. k3s es una distribución ligera de Kubernetes.
  - **kubectl** es el cliente: envía peticiones a la API del clúster («quiero 4 réplicas», «enséñame los pods»).
  - **Helm** genera manifiestos a partir de plantillas y valores, los envía a la misma API y guarda el historial de cada instalación (*release*).
- **Para qué se usa:** tener Kubernetes de verdad en un portátil y manejarlo igual que uno en la nube.
- **Qué no hace / con qué se confunde:**
  - `kubectl` no ejecuta nada: si se desinstala, los pods siguen funcionando. Quien los mantiene es el clúster.
  - k3d no es Kubernetes: es la herramienta que levanta los nodos. En la nube, su lugar lo ocupa EKS, GKE o AKS, y `kubectl` y Helm se usan igual.
  - Los pods **no** aparecen en `docker ps`. Ahí solo se ven los nodos; los pods los ejecuta *containerd* dentro de cada nodo. Por eso una imagen construida con Docker no está en el clúster hasta que se importa (`k3d image import`) o se descarga de un registro.
- **Dónde y cómo se usa en mi proyecto:** en WSL (Ubuntu). Docker y `kubectl` los aporta Docker Desktop, y solo están disponibles mientras está abierto.
- **Por qué así:** el enunciado pide k3d. WSL porque el Makefile y los scripts son de Bash. Descartados minikube y kind, que también crean clústeres locales.
- **Pregunta de defensa:** si se borra el ejecutable de `kubectl` del portátil, ¿qué les pasa a los pods?
- **Dudas resueltas:**
  - *¿Trabajo en PowerShell o entro en WSL?* En WSL: con `wsl` desde la carpeta del proyecto se abre Ubuntu en esa misma carpeta (`/mnt/c/...`). `wsl -d Ubuntu <comando>` hace lo mismo para una sola orden, pero PowerShell interpreta antes las comillas y los `$`, y eso rompe comandos largos. Además, Helm, k3d y `make` solo están instalados en Ubuntu, y el README y el Makefile usan Bash.

### Kubeconfig y contextos
- **Qué es:** el fichero `~/.kube/config`, donde `kubectl` y Helm leen a qué clúster conectarse y con qué credenciales. Un **contexto** es una combinación de clúster + usuario (y, opcionalmente, namespace). k3d añade uno por clúster, llamado `k3d-<nombre>`.
- **Para qué se usa:** manejar varios clústeres con el mismo programa.
- **Qué no hace / con qué se confunde:** cambiar de contexto no cambia nada en los clústeres, solo a cuál se dirige la siguiente orden. Un contexto no es un namespace.
- **Dónde y cómo se usa en mi proyecto:** habrá un contexto para dev y otro para pro. Los comandos llevarán `--context` para no aplicar en pro algo pensado para dev.
- **Por qué así:** depender del contexto activo es una fuente típica de errores. El fichero contiene credenciales de administrador, así que nunca va a Git (`kubeconfig*` está en `.gitignore`).
- **Pregunta de defensa:** ejecutas `kubectl apply` y el recurso no aparece en dev. ¿Qué compruebas primero?

### Diferencia de versiones entre kubectl y el clúster
- **Qué es:** `kubectl` y el API server son programas distintos, cada uno con su versión. Kubernetes admite que `kubectl` sea **una versión menor** más nueva o más antigua que el API server.
- **Para qué se usa:** poder actualizar el cliente y el clúster por separado.
- **Qué no hace / con qué se confunde:** no es la versión de k3d (v5.9.0), que solo decide qué imagen de k3s arranca por defecto.
- **Dónde y cómo se usa en mi proyecto:** `kubectl` v1.36 contra k3s v1.35: una de diferencia, dentro de lo admitido.
- **Por qué así:** se usa el que trae Docker Desktop. Si se actualizara dos versiones por delante, habría que instalar otro `kubectl` o subir la versión de k3s.
- **Pregunta de defensa:** ¿funcionaría `kubectl` v1.36 con un clúster v1.33? ¿Está soportado?
