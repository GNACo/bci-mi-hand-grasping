# Guía de Slurm en ARCHIE-WeSt

Documento para explicar, desde cero, qué es Slurm y cómo se usa en el clúster ARCHIE-WeSt de la Universidad de Strathclyde.

Los ejemplos usan la cuenta real de este proyecto:

| Dato | Valor |
|---|---|
| Usuario | `fsb22106` |
| Máquina de entrada | `login.hpc.strath.ac.uk` |
| Carpeta personal | `/users/fsb22106` (también `~` una vez dentro) |
| Cuenta de proyecto para los trabajos | `parrarodriguez-eegpd` |
| Documentación del centro | [docs.hpc.strath.ac.uk](https://docs.hpc.strath.ac.uk/user-guide/) |

Sustituye el usuario, la ruta y la cuenta si explicas el mismo mecanismo en otro proyecto del mismo clúster. El mecanismo es el mismo.

---

## 1. El clúster, en una frase

ARCHIE-WeSt es un grupo de ordenadores conectados a la misma red y al mismo disco. Cada uno de esos ordenadores se llama **nodo**: tiene su propio procesador y su propia memoria RAM, y un nombre (`archie-w`, `node012`, `gpu03`).

El disco sí es común. Un archivo guardado en `/users/fsb22106` se ve desde cualquier nodo. La RAM no es común: lo que un nodo tiene en memoria no lo ve el de al lado.

Hay dos papeles:

- **Nodo de login.** El ordenador al que te conectas con SSH. Sirve para ver archivos, preparar el script y entregar el trabajo. En ARCHIE hay cuatro: `archie-w`, `archie-e`, `archie-s` y `archie-t`. El nombre `login.hpc.strath.ac.uk` te manda a uno de ellos. Ahí hay más gente a la vez. Un cálculo de horas en el login se lo quita a esas sesiones, y los administradores pueden cortarlo.
- **Nodo de cálculo.** El ordenador que ejecuta el programa. Tú no eliges el nombre. Lo elige el planificador cuando hay hueco.

```mermaid
flowchart LR
  Mac["Tu ordenador"] -->|"SSH"| Login["Nodo de login<br/>archie-w, e, s o t"]
  Login --> Disco["Disco compartido<br/>/users/fsb22106"]
  Login --> Slurm["Slurm<br/>la cola"]
  Slurm --> Std["Nodo standard<br/>40 núcleos, 192 GB"]
  Slurm --> Big["Nodo bigmem<br/>80 núcleos, 3 TB"]
  Slurm --> Gpu["Nodo gpu<br/>A100"]
  Std --> Disco
  Big --> Disco
  Gpu --> Disco
```

Slurm es el programa que lleva esa cola. Vive en el clúster. Tú le hablas desde el login con comandos (`sbatch`, `squeue`, `scancel`). Él decide en qué nodo corre tu programa, cuánta RAM te reserva y cuándo se acaba el tiempo.

---

## 2. Qué problema resuelve Slurm

Sin cola, cada persona entraría a un nodo y lanzaría su programa. Dos personas en el mismo nodo se pisarían la RAM y los núcleos, y nadie sabría de quién es el fallo.

Slurm convierte el clúster en una ventanilla:

1. Escribes cuánto pides: núcleos, RAM, tiempo, y a veces una GPU.
2. Entregas el pedido (`sbatch`).
3. Slurm anota el pedido y te devuelve un número de trabajo, el **job id**.
4. Tu programa espera. Eso es la cola.
5. Cuando hay un nodo con ese hueco libre, Slurm arranca tu programa ahí y te reserva esos recursos hasta que el programa termina o hasta que se cumple el tiempo pedido.
6. Al acabar, los núcleos y la RAM vuelven a estar libres para otra persona.

El login queda libre en el paso 3. Puedes cerrar el portátil. El programa sigue en el nodo de cálculo.

```mermaid
sequenceDiagram
  participant Tu as Tu ordenador
  participant Login as Nodo de login
  participant Slurm as Slurm
  participant Nodo as Nodo de cálculo
  Tu->>Login: ssh
  Tu->>Login: sbatch trabajo.sh
  Login->>Slurm: aquí hay un pedido
  Slurm-->>Login: Submitted batch job 8321219
  Note over Slurm: estado PD, en cola
  Slurm->>Nodo: hay hueco, arranca el script
  Note over Nodo: estado R, corriendo
  Nodo->>Nodo: escribe el log y el resultado en el disco compartido
  Slurm-->>Login: estado CD, terminó
  Tu->>Login: lees el log
```

---

## 3. Las palabras que vas a usar

| Palabra | Significado |
|---|---|
| Nodo | Un ordenador del clúster. |
| Login | El nodo donde abres la sesión. |
| Partición | Un grupo de nodos del mismo tipo. En otros sitios se llama cola. `standard`, `bigmem` y `gpu` son particiones. |
| Job | Un trabajo: un pedido de recursos más el script que se va a ejecutar. |
| Job id | El número que te da Slurm, por ejemplo `8321219`. Con ese número miras el log, el estado y cancelas. |
| Asignación | Los núcleos, la RAM y el tiempo que Slurm te ha reservado para ese job. |
| Batch | El modo normal: entregas el script y te vas. El script corre solo. |
| Interactivo | Pides recursos y Slurm te deja una terminal dentro del nodo, para probar. |
| `sbatch` | Entrega un script a la cola. |
| `squeue` | Muestra lo que está en cola o corriendo. |
| `sacct` | Muestra también lo que ya terminó: tiempo real, memoria, código de salida. |
| `scancel` | Corta un job. |
| `srun` | Pide recursos y, con `--pty bash`, te abre la terminal en el nodo. |

---

## 4. Qué hay en cada partición

Cifras publicadas por el centro en la [guía de trabajos](https://docs.hpc.strath.ac.uk/user-guide/jobs/) y en la [guía de GPU](https://docs.hpc.strath.ac.uk/user-guide/gpus/).

| Partición | Máquina | Cuándo usarla |
|---|---|---|
| `standard` | 40 núcleos y 192 GB de RAM por nodo | El caso general: Python, MATLAB, preprocesado, un entrenamiento en CPU. |
| `bigmem` | 80 núcleos y 3 TB de RAM | Solo si el trabajo necesita más de 192 GB. Por debajo de eso se queda en `standard`. |
| `gpu` | NVIDIA A100 de 40 GB, o A100 de 80 GB | Deep learning. El acceso hay que pedirlo a `support@archie-west.ac.uk`. Sin ese permiso el job no entra. |

En `standard`, núcleos y RAM van ligados: unos 4,5 GB por núcleo. Pedir 8 núcleos da unos 36 GB. Pedir 45 GB cuenta como unos 10 núcleos.

Un job, por defecto, cabe en un solo nodo. Pasar de 40 núcleos significa más de un nodo, y el centro pide antes una prueba de escalado. Para deep learning y para fMRI sujeto a sujeto, un nodo alcanza.

El tiempo hay que pedirlo siempre con `--time`. El tope publicado al inicio de la guía de trabajos, y en la página de límites, es de 7 días (`168:00:00`). Si el programa sigue cuando ese reloj llega a cero, Slurm lo mata. Un tiempo holgado de más hace que el job espere más, porque Slurm solo lo encaja en un hueco que cubra todo ese tiempo.

La cuota de disco de una persona es 350 GB de uso cómodo y 1 TB como techo temporal. El disco del clúster no es el archivo definitivo: al terminar, los resultados se copian a otro sitio.

---

## 5. Los estados de un job

```mermaid
stateDiagram-v2
  [*] --> PD: sbatch
  PD --> R: hay un nodo libre con lo pedido
  R --> CD: el script terminó bien
  R --> F: el script falló
  R --> TIMEOUT: se acabó --time
  PD --> CANCELLED: scancel
  R --> CANCELLED: scancel
  CD --> [*]
  F --> [*]
  TIMEOUT --> [*]
  CANCELLED --> [*]
```

| Estado | Qué está pasando |
|---|---|
| `PD` | Pending. El pedido está anotado. Aún no hay nodo libre con esos núcleos, esa RAM y ese tiempo. |
| `R` | Running. El script ya corre en un nodo de cálculo. |
| `CD` | Completed. Terminó. El código de salida `0:0` significa que el script acabó bien. |
| `F` | Failed. El programa salió con error. El motivo está en el archivo `.err`. |
| `TIMEOUT` | Slurm cortó el proceso porque llegó al `--time`. |
| `CANCELLED` | Alguien ejecutó `scancel` sobre ese número. |

`PD` durante un rato es normal. Significa que la cola está ocupada, o que pediste mucho tiempo y Slurm espera un hueco largo.

---

## 6. Entrar al login

Desde un terminal de tu ordenador:

```bash
ssh fsb22106@login.hpc.strath.ac.uk
```

| Trozo | Qué es |
|---|---|
| `ssh` | Abre una sesión cifrada. Lo que escribas a partir de ahí se ejecuta en el login. |
| `fsb22106` | Tu usuario en el clúster. |
| `@` | Separa el usuario del nombre de la máquina. |
| `login.hpc.strath.ac.uk` | La puerta. Te reparte en `archie-w`, `archie-e`, `archie-s` o `archie-t`. |

Te pide la contraseña de Strathclyde. Cuando ves el prompt, ya estás en el nodo de login. Compruébalo:

```bash
hostname
whoami
pwd
```

`hostname` imprime el nodo. `whoami` imprime `fsb22106`. `pwd` imprime la carpeta actual. `cd ~` te deja en `/users/fsb22106`.

Para gráficos (una ventana de MATLAB, por ejemplo) se añade `-X`:

```bash
ssh -X fsb22106@login.hpc.strath.ac.uk
```

`-X` reenvía las ventanas a tu ordenador. Hace falta un servidor de ventanas en tu lado. Para un script de Python no hace falta.

### Dejar el canal abierto

Si vas a entrar muchas veces, abres un canal una sola vez y el resto de comandos lo reutilizan. La contraseña se escribe una vez. El canal es un archivo en tu ordenador, en `~/.ssh/cm/fsb22106`. No es una clave y no se copia al clúster.

```bash
mkdir -p ~/.ssh/cm
ssh -fN \
  -o ControlMaster=yes \
  -o ControlPersist=8h \
  -o ControlPath="$HOME/.ssh/cm/fsb22106" \
  fsb22106@login.hpc.strath.ac.uk
```

| Trozo | Qué hace |
|---|---|
| `mkdir -p ~/.ssh/cm` | Crea la carpeta del canal en tu ordenador. `-p` no se queja si ya existe. |
| `-f` | Tras la contraseña, el `ssh` se va a segundo plano y recuperas el prompt. |
| `-N` | No ejecuta ningún comando en el login. Solo mantiene el canal. |
| `ControlMaster=yes` | Esta es la sesión principal. Las demás se cuelgan de ella. |
| `ControlPersist=8h` | El canal sigue vivo ocho horas. |
| `ControlPath=...` | Ruta del archivo local que identifica el canal. |

Entrar después, sin contraseña:

```bash
ssh -o ControlPath="$HOME/.ssh/cm/fsb22106" fsb22106@login.hpc.strath.ac.uk
```

Ejecutar una sola orden y volver:

```bash
ssh -o ControlPath="$HOME/.ssh/cm/fsb22106" \
  fsb22106@login.hpc.strath.ac.uk 'hostname; squeue -u fsb22106'
```

Las comillas simples encierran el comando que corre en el login. Tu ordenador espera a que termine y muestra el texto.

Comprobar el canal y cerrarlo:

```bash
ssh -O check -o ControlPath="$HOME/.ssh/cm/fsb22106" fsb22106@login.hpc.strath.ac.uk
ssh -O exit  -o ControlPath="$HOME/.ssh/cm/fsb22106" fsb22106@login.hpc.strath.ac.uk
```

`-O check` pregunta si sigue vivo. `-O exit` lo cierra.

---

## 7. El script, línea por línea

Un job es un archivo de texto. Las líneas que empiezan por `#SBATCH` son instrucciones para Slurm. Bash las ve como comentarios y no las ejecuta. Slurm las lee antes de arrancar el script. Todo lo demás sí lo ejecuta bash, y lo ejecuta en el nodo de cálculo.

Crea el archivo en el login, dentro de la carpeta del proyecto. Este ejemplo pide 8 núcleos, unos 36 GB y 4 horas en CPU:

```bash
#!/bin/bash
#SBATCH --job-name=mi-job
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=36G
#SBATCH --time=04:00:00
#SBATCH --output=resultados/slurm-%j.out
#SBATCH --error=resultados/slurm-%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
mkdir -p resultados

export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK}"

module purge
module load miniforge/python-3.12.10/25.3.0

python entrenar.py
```

| Línea | Para quién | Qué significa |
|---|---|---|
| `#!/bin/bash` | El sistema | El archivo lo interpreta bash. |
| `--job-name=mi-job` | Slurm | Nombre corto en la cola. Conviene menos de 8 caracteres. |
| `--account=parrarodriguez-eegpd` | Slurm | Proyecto al que se carga el tiempo. Sin la cuenta del proyecto, el job no entra. |
| `--partition=standard` | Slurm | Qué grupo de nodos puede usarse. |
| `--nodes=1` | Slurm | Un solo ordenador. |
| `--ntasks=1` | Slurm | Un proceso principal. |
| `--cpus-per-task=8` | Slurm | Núcleos reservados para ese proceso. Sirven para sus hilos. |
| `--mem=36G` | Slurm | Techo de RAM. Si el programa lo pasa, Slurm lo mata. |
| `--time=04:00:00` | Slurm | Techo de reloj, en horas:minutos:segundos. |
| `--output=resultados/slurm-%j.out` | Slurm | Dónde va el texto normal del programa. `%j` se sustituye por el job id. |
| `--error=resultados/slurm-%j.err` | Slurm | Dónde van los errores. |
| `set -euo pipefail` | bash | El script se detiene si un comando falla, si usas una variable vacía, o si falla un comando dentro de una tubería. |
| `cd "${SLURM_SUBMIT_DIR}"` | bash | Vuelve a la carpeta desde la que lanzaste `sbatch`. Slurm rellena `SLURM_SUBMIT_DIR`. |
| `mkdir -p resultados` | bash | Crea la carpeta de logs si no existe. |
| `export OMP_NUM_THREADS=...` | el programa | Tope de hilos de OpenMP. El mismo tope se pone para OpenBLAS y MKL, que son librerías de álgebra. `${SLURM_CPUS_PER_TASK}` vale 8, el número que pediste. |
| `module purge` | el entorno | Quita módulos que vinieran arrastrados, para que el job sea reproducible. |
| `module load miniforge/...` | el entorno | Activa el Python del centro: Python 3.12, PyTorch 2.6 y TensorFlow 2.18. |
| `python entrenar.py` | el programa | Tu comando. Aquí va FSL, MATLAB, R o lo que sea el proyecto. |

La carpeta `resultados/` tiene que existir antes de que Slurm abra el log, o el `--output` debe apuntar a un sitio que ya exista. Por eso, en la práctica, se crea desde el login antes del primer `sbatch`:

```bash
mkdir -p resultados
```

---

## 8. Núcleos, procesos e hilos

Slurm reserva **núcleos**. Un núcleo ejecuta una secuencia de instrucciones. El programa decide si usa esos núcleos como procesos separados o como hilos de un solo proceso.

```mermaid
flowchart TB
  subgraph reserva ["Reserva de Slurm: 8 núcleos, 36 GB"]
    P1["Un proceso<br/>--ntasks=1"]
    P1 --> H1["hilo 1"]
    P1 --> H2["hilo 2"]
    P1 --> H8["hilo 8"]
  end
```

| Forma de paralelismo | Cómo se pide | Ejemplo |
|---|---|---|
| Un proceso y varios hilos, compartiendo la misma RAM | `--ntasks=1 --cpus-per-task=8` y `OMP_NUM_THREADS=8` | NumPy, MATLAB, un solo entrenamiento en CPU, FSL con OpenMP. |
| Varios procesos, cada uno con su RAM | `--ntasks=8` | MPI. También sirve lanzar varios sujetos si el programa está escrito así. |
| Una GPU, y unos núcleos CPU que le pasan datos | `--partition=gpu --gpus=1` | PyTorch o TensorFlow. El cálculo pesado ocurre en la A100. |

Si pides 8 núcleos y el programa abre 32 hilos, esos 32 hilos se pelean por los 8 núcleos y el job va más lento. `OMP_NUM_THREADS` igual al número pedido evita eso. En PyTorch, `num_workers` del cargador de datos se queda también dentro de los núcleos de la reserva.

---

## 9. Paso a paso: el primer job

Estos comandos se escriben en el login, dentro de la carpeta del proyecto.

**1. Preparar la carpeta.**

```bash
cd ~
mkdir -p mi-proyecto/resultados
cd mi-proyecto
```

**2. Escribir el script.** Con el editor que tengas en el login (`nano trabajo.sh`) o copiándolo desde tu ordenador. El contenido es el del apartado 7, con tu programa en la última línea.

**3. Entregarlo.**

```bash
sbatch trabajo.sh
```

La respuesta es una sola línea:

```text
Submitted batch job 8321219
```

`8321219` es el job id. Anótalo. A partir de aquí el login ya no está ocupado con tu cálculo.

**4. Mirar la cola.**

```bash
squeue -u fsb22106
```

`-u fsb22106` filtra por tu usuario. Verás el nombre, el estado (`PD` o `R`), el tiempo que lleva y el nodo cuando ya está en `R`.

**5. Leer el log mientras corre.**

```bash
tail -f resultados/slurm-8321219.out
```

`tail` muestra el final del archivo. `-f` se queda esperando líneas nuevas. Ctrl-C cierra `tail`. El job sigue.

Los errores van aparte:

```bash
tail -f resultados/slurm-8321219.err
```

**6. Cuando ya no está en `squeue`, mirar la contabilidad.**

```bash
sacct -j 8321219 --format=JobID,State,ExitCode,Elapsed,MaxRSS,Start,End
```

| Columna | Qué dice |
|---|---|
| `State` | `CD`, `F`, `TIMEOUT` o `CANCELLED`. |
| `ExitCode` | `0:0` es éxito del script. |
| `Elapsed` | Tiempo real de reloj. |
| `MaxRSS` | La RAM que llegó a usar. Sirve para pedir mejor la próxima vez. |
| `Start`, `End` | Cuándo entró al nodo y cuándo salió. |

**7. Cortarlo si hace falta.**

```bash
scancel 8321219
```

**8. Traer el resultado a tu ordenador.** Desde un terminal de tu ordenador, con el canal abierto:

```bash
rsync -e 'ssh -o ControlPath='"$HOME"'/.ssh/cm/fsb22106' \
  -av fsb22106@login.hpc.strath.ac.uk:~/mi-proyecto/resultados/ ./resultados/
```

| Trozo | Qué hace |
|---|---|
| `rsync` | Copia solo lo que cambió. |
| `-a` | Conserva fechas y permisos. |
| `-v` | Lista cada archivo. |
| `-e 'ssh ...'` | Usa el canal SSH que ya tienes abierto. |
| `fsb22106@login:...` | Origen: carpeta en el clúster. |
| `./resultados/` | Destino: carpeta en tu ordenador. La barra final importa: copia el contenido dentro de esa carpeta. |

---

## 10. Probar en el nodo antes de dejar un batch

Para ver un error al momento, pide una terminal dentro de un nodo de cálculo:

```bash
srun --account=parrarodriguez-eegpd --partition=standard \
  --cpus-per-task=4 --mem=16G --time=00:30:00 --pty bash
```

| Trozo | Qué hace |
|---|---|
| `srun` | Pide la reserva y arranca un comando ahí. |
| `--account` | El mismo proyecto que en el script. |
| `--partition=standard` | Un nodo CPU. |
| `--cpus-per-task=4` | Cuatro núcleos. |
| `--mem=16G` | 16 GB de RAM. |
| `--time=00:30:00` | Media hora. Al llegar a cero se cierra la terminal. |
| `--pty` | Te da un terminal de verdad, con prompt. |
| `bash` | El comando que se abre es un shell. |

El prompt cambia de nodo. `hostname` ya muestra algo como `node024`. Ahí cargas el módulo y corres el programa a mano:

```bash
module load miniforge/python-3.12.10/25.3.0
python entrenar.py
```

`exit` devuelve la reserva. Cuando el comando ya funciona, lo pasas al script y lo lanzas con `sbatch`, que es el modo para horas de cálculo.

---

## 11. Software del centro y software tuyo

ARCHIE instala compiladores y programas como **módulos**. Cargar un módulo ajusta el `PATH` a una versión concreta.

```bash
module avail
module load miniforge/python-3.12.10/25.3.0
module list
module purge
```

| Comando | Qué hace |
|---|---|
| `module avail` | Lista lo instalado. |
| `module load ...` | Activa esa versión. |
| `module list` | Lo que está activo en esta sesión. |
| `module purge` | Lo quita todo. |

El `module load` va dentro del script. Así, junto al log, queda escrito con qué versión se obtuvo el resultado.

Los paquetes que el centro no trae se instalan en tu cuota, en un entorno de Miniforge:

```bash
module load miniforge/python-3.12.10/25.3.0
mamba create --name fmri
mamba activate fmri
mamba install --channel conda-forge nilearn nibabel
```

| Comando | Qué hace |
|---|---|
| `mamba create --name fmri` | Crea un entorno aislado llamado `fmri`. |
| `mamba activate fmri` | Entras en él. `python` pasa a ser el de ese entorno. |
| `mamba install ...` | Instala paquetes ahí. `--channel conda-forge` indica el repositorio de paquetes. |
| `mamba deactivate` | Sales del entorno. |

En el script, después del `module load`, va `mamba activate fmri`.

---

## 12. Deep learning

La cola `gpu` usa las A100. Hay que pedir acceso a soporte antes del primer job. Con el permiso, una prueba corta:

```bash
srun --account=parrarodriguez-eegpd --partition=gpu --gpus=1 \
  --time=00:15:00 --pty bash
```

Dentro:

```bash
module load miniforge/python-3.12.10/25.3.0
nvidia-smi
python -c "import torch; print(torch.cuda.is_available())"
```

`nvidia-smi` lista la tarjeta y la memoria de la GPU. `torch.cuda.is_available()` imprime `True` cuando PyTorch ve esa tarjeta.

El entrenamiento largo:

```bash
#!/bin/bash
#SBATCH --job-name=train
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=gpu
#SBATCH --gpus=1
#SBATCH --time=06:00:00
#SBATCH --output=resultados/slurm-%j.out
#SBATCH --error=resultados/slurm-%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"

module purge
module load miniforge/python-3.12.10/25.3.0

export OMP_NUM_THREADS=4
python entrenar.py
```

`--gpus=1` reserva una A100. Con ella vienen, por defecto, unos 10 núcleos CPU y unos 80 GB de RAM de sistema. Esos núcleos alimentan a la GPU. El modelo y los lotes viven en la memoria de la tarjeta (40 GB en la A100, 80 GB en la A100SXM).

Para fijar el tipo de tarjeta:

```bash
#SBATCH --partition=gpu
#SBATCH --gres=gpu:A100
```

```bash
#SBATCH --partition=gpu
#SBATCH --gres=gpu:A100SXM
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
```

`--gres` es un recurso genérico. `gpu:A100` es la de 40 GB. `gpu:A100SXM` es la de 80 GB, y en ese servidor hay 16 núcleos CPU por GPU. Más de una GPU en el mismo job requiere un permiso aparte.

El dataset se copia una vez al disco del clúster. El script guarda un checkpoint cada cierto número de épocas. Si el `--time` se acaba, el siguiente job retoma ese archivo.

---

## 13. Muchos sujetos, como en fMRI

Cien sujetos independientes son cien pedidos pequeños, no un proceso con cien hilos. Slurm lo expresa con un array:

```bash
#!/bin/bash
#SBATCH --job-name=fmri
#SBATCH --account=parrarodriguez-eegpd
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=18G
#SBATCH --time=08:00:00
#SBATCH --array=1-20
#SBATCH --output=resultados/slurm-%A_%a.out
#SBATCH --error=resultados/slurm-%A_%a.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"

module purge
module load miniforge/python-3.12.10/25.3.0
mamba activate fmri

python preprocesar.py --subject "${SLURM_ARRAY_TASK_ID}"
```

| Trozo | Qué significa |
|---|---|
| `--array=1-20` | Slurm crea 20 jobs, con índices del 1 al 20. Cada uno tiene sus 4 núcleos y sus 18 GB. |
| `%A` | El número del grupo, común a los 20. |
| `%a` | El índice de ese sujeto. El log queda `slurm-8321219_7.out` para el sujeto 7. |
| `SLURM_ARRAY_TASK_ID` | Ese mismo índice, dentro del script. El programa elige la carpeta del sujeto 7. |

Cuatro núcleos y 18 GB son un punto de partida para un sujeto. `sacct` y la columna `MaxRSS` dicen si hay que subir `--mem`. Un volumen que no cabe en 192 GB pasa a `--partition=bigmem`. FSL o AFNI, si soporte los instala, se cargan con `module load` y el binario (`feat`, `bet`) ocupa el lugar de la línea de `python`.

---

## 14. Cómo llega el código al clúster

El canal SSH demuestra que eres `fsb22106`. GitHub es otro servicio.

Tres formas de tener el proyecto en `/users/fsb22106` sin dejar una clave privada en el disco del clúster:

1. Repositorio público. Desde el login: `git pull https://github.com/organizacion/repositorio.git main`. HTTPS público no pide clave.
2. Repositorio privado. Entras con `ssh -A`. `-A` presta el llavero de tu ordenador durante esa sesión. El clúster pide una firma, tu ordenador firma, y la clave privada no se escribe en el servidor.
3. Una carpeta suelta, datos de fMRI o checkpoints. `rsync` o `scp` por el mismo SSH.

En este repositorio concreto, el clon del clúster se actualiza con `git pull` dentro de `/users/fsb22106/manuel-project`. El árbol del código no se copia con `scp` ni `rsync`. Los logs y los resultados sí se traen así.

---

## 15. Orden para explicarlo en voz alta

1. Un nodo es un ordenador. El login es el ordenador de la puerta. El cálculo corre en otro.
2. Slurm es la cola. Tú pides núcleos, RAM y tiempo. Él arranca el script cuando hay hueco y lo mata si se pasa.
3. El archivo con líneas `#SBATCH` es el pedido. `sbatch` lo entrega y te da un número.
4. `squeue` mira la cola, `tail` mira el log, `sacct` mira cómo acabó, `scancel` lo corta.
5. Ocho núcleos pueden ser ocho hilos de un solo proceso o ocho procesos. La GPU es otra cola, y hay que pedir acceso.
6. Cien sujetos son un `--array`, un job por sujeto.

---

## 16. Dónde está cada cosa en la documentación del centro

| Tema | Página |
|---|---|
| Entrar por SSH | [Accessing ARCHIE-WeSt](https://docs.hpc.strath.ac.uk/user-guide/access/) |
| `sbatch`, tiempo, memoria, `bigmem` | [Submitting Batch Jobs](https://docs.hpc.strath.ac.uk/user-guide/jobs/) |
| GPU A100 | [GPU Nodes](https://docs.hpc.strath.ac.uk/user-guide/gpus/) |
| Python, PyTorch, TensorFlow | [Using Python software on ARCHIE](https://docs.hpc.strath.ac.uk/howto/miniforge/) |
| `module load` | [Environment Modules](https://docs.hpc.strath.ac.uk/user-guide/modules/) |
| Cuota de disco | [Storage & Data Transfer](https://docs.hpc.strath.ac.uk/user-guide/storage/) |
| Topes de tiempo y de núcleos | [Practical Hints & Limitations](https://docs.hpc.strath.ac.uk/user-guide/hints_limits/) |
| Scripts de ejemplo ya instalados | En el propio clúster, `/opt/software/job-scripts` |
