# Resultados — montaje proposal 8 canales (Shuqfa)

Corrida FSB noviembre 2026. Mismo protocolo nested que `c7-full`, pero solo **Shuqfa** y solo los **8 electrodos de la propuesta de maestría**.

Montaje: **FC3, FC4, C3, Cz, C4, CP3, CP4, Fz** (`--channels proposal`).

---

## Resumen ejecutivo

| Bloque | Hallazgo |
|--------|----------|
| **Offline nested (8 ch)** | Mejor BA **0.679** (`car` + euclidean + CSP + rusboosted). Techo CSP ≈ **8 puntos** por debajo del c7 a 64 ch (**0.750**). |
| **Stack online-capaz** | Mejor LR/SVM: `none` + euclidean + CSP + **logistic_regression** BA **0.6685** (κ 0.34, AUC 0.75). |
| **Online LOSO S001** | Hold-out limpio: LR **13/14 = 0.929**; SVM **12/14 = 0.857**. No confundir con la media nested. |
| **Spherical spline** | **130/130** configs fallan: montaje demasiado sparse (“no interior electrodes”). |

Pipeline con más evidencia para desplegar online (8 ch): **euclidean + CSP + LR / linear SVM**, spatial `none` (o `car` casi empatado).

---

## 1. Offline nested — grid `shuqfa-proposal8`

### Protocolo

- Dataset: **Shuqfa 2024**, run `02`, 103 sujetos, L/R hand MI.
- Canales: proposal 8 (no los 64 del CSV completo).
- Nested CV cross-subject: **5 folds externos por sujeto**, **3 internos** (igual que c7; **no** `nested_loso`).
- Filtro: notch 50 Hz + banda **8–30 Hz**.
- Espacial: `none`, `car`, `hjorth`, `large_laplacian`, `spherical_spline`.
- Alineación: `none` o `euclidean`.
- Features: `ts`, `tdp`, `psd`, `csp`, `fbcsp`.
- Classifiers: 13 clásicos.
- Cuadrícula: **5 × 2 × 5 × 13 = 650** configs.
- Host: Slurm job **8321219** (`node028`), ~**17 min** wall.

### Artefactos

| Archivo | Contenido |
|---------|-----------|
| `pipeline/batch-results/shuqfa-proposal8-comparison.csv` | Ranking (650 filas) |
| `pipeline/batch-results/shuqfa-proposal8.json` | Manifiesto + `subject_scores` (~120 MB) |
| `pipeline/batch-results/slurm-8321219.out` / `.err` | Log Slurm fase 1 |
| `pipeline/scripts/slurm_shuqfa_proposal8.sbatch` | Script de lanzamiento |

### Resultados globales

| | Valor |
|--|-------|
| Filas | 650 |
| OK | **520** |
| Error | **130** (todas `spherical_spline`) |
| Mejor BA | **0.6793** |

### Top 10 nested (por balanced accuracy)

| Rank | Spatial | Alignment | Features | Classifier | BA | Acc | κ |
|------|---------|-----------|----------|------------|-----|-----|---|
| 1 | car | euclidean | csp | rusboosted_trees | **0.6793** | 0.6792 | 0.3584 |
| 2 | none | euclidean | csp | random_forest | 0.6702 | 0.6706 | 0.3410 |
| 3 | car | euclidean | csp | gaussian_nb | 0.6696 | 0.6693 | 0.3388 |
| 4 | none | euclidean | csp | **logistic_regression** | **0.6685** | 0.6686 | 0.3372 |
| 5 | none | euclidean | csp | slda | 0.6684 | 0.6686 | 0.3372 |
| 6 | none | euclidean | csp | gaussian_nb | 0.6682 | 0.6686 | 0.3376 |
| 7 | none | euclidean | csp | **linear_svm** | 0.6678 | 0.6680 | 0.3359 |
| 8 | none | euclidean | csp | lda | 0.6664 | 0.6667 | 0.3333 |
| 9 | car | euclidean | csp | linear_svm | 0.6650 | 0.6647 | 0.3292 |
| 10 | car | euclidean | csp | logistic_regression | 0.6650 | 0.6647 | 0.3292 |

### Mejor BA por familia de features

| Features | Mejor BA | Config ganadora |
|----------|----------|-----------------|
| **csp** | **0.679** | car / euclidean / rusboosted_trees |
| tdp | 0.661 | car / euclidean / slda |
| fbcsp | 0.648 | none / euclidean / svm_rbf |
| psd | 0.636 | car / euclidean / logistic_regression |
| ts | 0.574 | none / euclidean / gaussian_nb |

### Efecto Euclidean Alignment (CSP)

| Alignment | n | Mejor BA | Media BA |
|-----------|---|----------|----------|
| **euclidean** | 52 | **0.679** | **0.634** |
| none | 52 | 0.623 | 0.570 |

EA sigue siendo el ablación dominante (mismo patrón que c7, techo más bajo por densidad de canales).

### Pack online-capaz (CSP + LR/SVM)

El registry frozen online **solo** exporta `logistic_regression` y `linear_svm`.

| Rank | Spatial | Alignment | Classifier | BA | Acc | κ | AUC |
|------|---------|-----------|------------|-----|-----|---|-----|
| 1 | none | euclidean | logistic_regression | **0.6685** | 0.6686 | 0.337 | **0.749** |
| 2 | none | euclidean | linear_svm | 0.6678 | 0.6680 | 0.336 | — |
| 3 | car | euclidean | linear_svm | 0.6650 | 0.6647 | 0.329 | — |
| 4 | car | euclidean | logistic_regression | 0.6650 | 0.6647 | 0.329 | — |

### Dispersión entre sujetos (LR ganador online)

Para `none / euclidean / csp / logistic_regression`:

- Nested global: Acc **0.669**, detalle **67% ± 19%**.
- Por fold externo (media de sujetos test):

| Fold | n test | Media Acc | Rango |
|------|--------|-----------|--------|
| 1 | 21 | 0.735 | 0.27–1.00 |
| 2 | 21 | 0.658 | 0.21–1.00 |
| 3 | 21 | 0.597 | 0.27–0.87 |
| 4 | 20 | 0.664 | 0.40–0.93 |
| 5 | 20 | 0.691 | 0.33–1.00 |

- **S001** (fold 1): Acc **1.0** (14/14). Sujeto fácil; no representa la media.

---

## 2. Online LOSO — top 3 (hold-out S001)

### Protocolo

1. Elegir top CSP + LR/SVM del ranking nested.
2. `offline-export` con **hold_out_online_subject=S001** (train = 102).
3. `online-replay` sin LSL: 5 ventanas 2 s / paso 0.5 s + gate (mayoría / consecutivos) → **1 decisión por trial**.

Slurm replay: job **8321228**.  
Carpeta: `pipeline/batch-results/shuqfa-proposal8-top3-replay-20261129-230427/`.

### Resultados

| Pack | Nested BA (ref.) | Offline pack* | Online trial Acc | Ventana Acc† |
|------|------------------|---------------|------------------|--------------|
| none / euclidean / CSP / **LR** | 0.6685 | 0.673 | **0.929 (13/14)** | 0.814 (57/70) |
| none / euclidean / CSP / **SVM** | 0.6678 | 0.671 | **0.857 (12/14)** | 0.800 (56/70) |
| car / euclidean / CSP / **SVM** | 0.6650 | 0.668 | **0.857 (12/14)** | 0.814 (57/70) |

\*Accuracy al re-predecir el train de 102 (no es nested).  
†Accuracy cruda por ventana antes del gate; el trial fusiona ventanas.

### Cómo leer offline vs online

| | Nested ~67% | Online S001 ~86–93% |
|--|-------------|---------------------|
| Qué mide | Media cross-subject (103 personas) | Un hold-out (14 trials) |
| Unidad | Predicciones del CV | Decisión **por trial** tras gate |
| S001 en nested | **100%** (14/14) en su fold | **93%** (13/14) en replay |

No son el mismo experimento. El 93% **no contradice** el 67%: S001 ya era fácil en nested; la media baja por sujetos difíciles (±19%).

---

## 3. Comparación con c7 (64 canales)

| Métrica | c7 Shuqfa (64 ch) | proposal8 (8 ch) |
|---------|-------------------|------------------|
| Mejor nested BA | **0.750** (none/eucl/CSP/LR) | **0.679** (car/eucl/CSP/rusboosted) |
| Mejor CSP+LR nested | **0.750** | **0.669** |
| Online LOSO S001 (LR/SVM) | **0.786** (11/14, 64 ch pack) | **0.857–0.929** (12–13/14, 8 ch) |
| Spherical spline | Usable | **Inviable** en 8 ch |

Bajar a 8 canales **cuesta el techo nested poblacional** (~8 puntos en el mejor CSP+LR). El online en S001 puede seguir alto porque ese sujeto es outlier positivo — **N=14, un sujeto**; no generaliza solo.

---

## 4. Conclusiones

1. **EA + CSP** sigue siendo el núcleo (igual que c7); con 8 ch el techo baja pero el ranking de familias se conserva (CSP > TDP > FBCSP > PSD > TS).
2. Para **Cyton / maestría**, el pack desplegable recomendado es **none + euclidean + CSP + LR** (SVM casi idéntico; `car` es alternativa cercana).
3. **No reportar** el 93% online como “el accuracy del sistema 8 ch” sin aclarar: es LOSO en S001 con fusión por trial.
4. Para una afirmación poblacional online hace falta **varios hold-outs** (más sujetos), no solo S001.
5. Quitar `spherical_spline` del grid 8 ch en corridas futuras (130 fallos esperables).

---

## 5. Reproducir

```bash
# Fase 1 — nested 650 configs
cd pipeline
sbatch scripts/slurm_shuqfa_proposal8.sbatch

# Fase 2 — top 3 LOSO online (tras fase 1)
sbatch scripts/slurm_shuqfa_proposal8_top3_online.sbatch
```

Actualizar código en FSB solo con `git pull` en `/users/fsb22106/manuel-project`.
