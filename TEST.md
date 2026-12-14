# Proposta de Arquitetura de Testes & Deck de Slides de Monitoramento (`tests/`)

> **Referências:** [`ci_tests/`](ci_tests/), [`.github/workflows/reco_sequence.yml`](.github/workflows/reco_sequence.yml), [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`Makefile`](Makefile) e [`reconstruction/monitoring/`](reconstruction/monitoring/README.md).

---

## 1. Visão Geral e Estrutura de Diretórios

A suíte de testes do Lorenzetti é reorganizada em duas camadas claras dentro de `tests/`:

- **`tests/units/`**: testes unitários rápidos e isolados (sem simulação Geant4 pesada), incluindo um runner unificado que descobre e executa todos os `tests/` distribuídos nos pacotes do repositório.
- **`tests/reco/`**: testes de integração e sequência completa (*end-to-end*) cobrindo geração, simulação, pileup, digitalização, reconstrução, exportação (`NTUPLE` + `Parquet`) e monitoramento com geração automática de **figuras em PDF** e um **deck de slides em PDF (16:9)** dos histogramas.

> **Nota de escopo:** o antigo teste de anomalias (`anomaly_sequence.yml`) foi **removido** desta proposta.

```text
tests/
├── README.md                              # Guia de execução da suíte (em inglês, padrão CONSTITUTION)
├── units/
│   ├── test_units.py                      # Runner unificado (descobre todos os pacotes + tests/units/)
│   └── test_parallel.py                   # Validação de @parallel_job e merge via hadd
└── reco/
    ├── helpers.py                         # Execução de CLI, validação de TFile/TTree/Parquet
    ├── report_deck.py                     # Gerador de figuras PDF e Deck de Slides 16:9 (Matplotlib PdfPages)
    ├── test_generators.py                 # Geradores: Zee, JF17, MinBias, SingleParticle, OverlappedZee
    ├── test_reco_sequence_galtic.py       # Cadeia EVT → HIT → ESD → AOD → NTUPLE + Parquet (GALTIC)
    ├── test_reco_sequence_atlas.py        # Cadeia com ATLAS v2 (condicional aos assets disponíveis)
    ├── test_pileup_merge_sequence.py      # Overlay de MinBias (merge_trf.py) → ESD → AOD
    └── test_monitoring_sequence.py        # monitoring_trf.py + figuras PDF + Deck de Slides PDF
```

---

## 2. Camada `tests/units/`

Atualmente, `make test-units` executa apenas `kernel/GaugiKernel/tests` e `events/*/tests`. O novo `tests/units/test_units.py` unifica a descoberta de todos os testes unitários do repositório:

| Pacote | Diretório de Testes |
| :--- | :--- |
| **Kernel** | `kernel/GaugiKernel/tests`, `kernel/GeoKernel/tests` |
| **Events (EDM)** | `events/*/tests` (`CaloCell`, `CaloCluster`, `CaloHit`, `CaloRings`, `Egamma`, `EventInfo`, `SpacePoint`, `TruthParticle`) |
| **Geometry** | `geometry/GALTIC/tests`, `geometry/ATLAS/tests` |
| **MagField** | `magfield/MagField/tests` |
| **Reconstruction** | `reconstruction/calorimeter/CaloHitBuilder/tests`, `CaloRingsBuilder/tests`, `reconstruction/monitoring/tests` |
| **Tools** | `tools/calorimeter/*/tests` (`CaloHitTools`, `AtlasCaloHitTools`, `CaloCellTools`, `CaloClusterTools`, `CaloRingsTools`) |
| **Visualizer** | `visualizer/tests` |
| **Integração Leve** | `tests/units/test_parallel.py` |

- Executa cada suíte com sumário por pacote (PASS / FAIL / tempo) e retorna código POSIX `0` ou `1`.

---

## 3. Camada `tests/reco/` (Sequência de Reconstrução)

Cada teste utiliza `tempfile.TemporaryDirectory()` (ou diretório configurável via variável de ambiente `LORENZETTI_TEST_OUTPUT_DIR` para preservar artefatos/PDFs no CI) e valida:
1. Código de saída `0` da CLI;
2. Existência e integridade do arquivo (`not f.IsZombie()`);
3. Presença da `TTree` esperada (`particles`, `CollectionTree`, `physics`) com `GetEntries() > 0`;
4. Para Parquet, leitura válida via `pyarrow.parquet` com `num_rows > 0`.

### 3.1 `test_generators.py`
Espelha os 5 jobs de geração de `reco_sequence.yml`:
- `gen_zee.py --nov 5 -o Zee.EVT.root`
- `gen_jets.py --nov 2 -o JF17.EVT.root`
- `gen_minbias.py --nov 2 --pileup-per-bunch-crossing 2 --eta-max 2.5 -o mb.EVT.root`
- `gen_single.py -p Electron --eta-min 0 --eta-max 1.8 --nov 5 -o Electron.EVT.root`
- `gen_overlapped_zee.py --nov 2 -o OverlappedZee.EVT.root`

### 3.2 `test_reco_sequence_galtic.py`
Substitui o antigo `tests/test_full_chain.py` cobrindo toda a cadeia padrão:
1. `gen_zee.py --nov 5 -o Zee.EVT.root`
2. `simu_trf.py -i Zee.EVT.root -o Zee.HIT.root --detector galtic -nt 2`
3. `digit_trf.py -i Zee.HIT.root -o Zee.ESD.root --detector galtic`
4. `reco_trf.py -i Zee.ESD.root -o Zee.AOD.root` (e variante `--filter-by-sigma --sigma-threshold 2.0`)
5. `ntuple_trf.py -i Zee.AOD.root -o Zee.NTUPLE.root`
6. `parquet_trf.py -i Zee.AOD.root -o Zee.parquet`

### 3.3 `test_reco_sequence_atlas.py`
Valida a cadeia `EVT → HIT → ESD → AOD` com `--detector atlas` (executado automaticamente quando o ambiente/assets ATLAS estão disponíveis, ou marcado como `skipped` caso contrário).

### 3.4 `test_pileup_merge_sequence.py`
Atualiza o antigo job `merge` de `reco_sequence.yml` para a CLI atual do `merge_trf.py`:
1. `gen_minbias.py` → `simu_trf.py` (`mb.HIT.root`)
2. `merge_trf.py -i Zee.HIT.root --pileup-files mb.HIT.root --pileup-avg 2.0 -o Zee.merged.HIT.root`
3. `digit_trf.py` → `reco_trf.py` sobre `Zee.merged.HIT.root`.

### 3.5 `test_monitoring_sequence.py`
Executa o monitoramento sobre o `Zee.AOD.root` gerado e produz os artefatos visuais de validação:
1. `monitoring_trf.py -i Zee.AOD.root -o expert_monitoring.root`
2. Gera **figuras individuais em PDF** para os histogramas monitorados (em `monitoring_pdfs/`).
3. Gera um **Deck de Slides em PDF (16:9)** (`monitoring_deck.pdf`) consolidando todos os histogramas agrupados por tema, pronto para revisão visual ou comparação com um arquivo de referência (`expert_monitoring_ref.root`).

---

## 4. Figuras em PDF e Deck de Slides de Histogramas (`report_deck.py`)

**Sim, é totalmente possível gerar um deck de slides vetorial em PDF diretamente em Python**, sem dependência de LaTeX/Beamer, usando `matplotlib.backends.backend_pdf.PdfPages` (já disponível no ambiente) com páginas em proporção **16:9 widescreen (`13.33 × 7.5 in`)**.

### 4.1 Estrutura do Deck (`monitoring_deck.pdf`)

| Slide | Conteúdo |
| :---: | :--- |
| **Slide 1 — Capa** | Título (*Lorenzetti Monitoring Report*), detector (`GALTIC` / `ATLAS`), data/hora, commit Git, número de eventos e indicação se há referência comparada. |
| **Slide 2 — Sumário Executivo** | Tabela compacta com status dos grupos monitorados (contagem de histogramas, entradas totais e, quando houver referência, p-value de Kolmogorov-Smirnov / $\chi^2$ com badges `PASS` / `WARN` / `FAIL`). |
| **Slide 3 — EventInfo & Pileup** | Grade 2×2: `avgmu`, `totmu`, multiplicidade de clusters e multiplicidade de elétrons. |
| **Slide 4 — Cinemática (Clusters & Elétrons)** | Grade 2×2: $E_T$, $E$, $\eta$, $\phi$ com média/RMS no quadro de estatísticas. |
| **Slide 5 — Shower Shapes** | Grade 2×3: $R_\eta$, $R_\phi$, $w_{\eta 2}$, $f_1$, $f_3$, $E_{\text{ratio}}$, $R_{\text{had}}$. |
| **Slide 6 — Momentos de Cluster** | Grade 2×3: $\lambda_{\text{center}}$, `secondLambda`, `secondR`, `fracMax`, momentos lateral e longitudinal. |
| **Slide 7 — Identificação (PID)** | Eficiência / contagem por Working Point (`VeryLoose`, `Loose`, `Medium`, `Tight`). |
| **Slide 8 — Perfis Ringer (6 Topologias)** | Grade 2×3: perfis médios de energia (`Standard`, `Asym`, `Cross`, `Corner`, `Strips`, `Custom`). |
| **Slide 9 — Correlações 2D** | Mapas 2D (`TH2`): $R_\eta$ vs $\eta$, $w_{\eta 2}$ vs $E_T$, $R_{\text{had}}$ vs $\eta$. |

### 4.2 Modo Comparação (Teste vs Referência)
Quando um arquivo de referência (`--reference expert_monitoring_ref.root`) é fornecido:
- Cada histograma 1D plota **Teste (marcadores)** sobreposto à **Referência (histograma preenchido)**;
- Inclui **pad inferior de razão (`Test / Ref`)** com linha de referência em `1.0`;
- Exibe `KS p-value` e variação relativa de média/RMS diretamente no gráfico.

### 4.3 Exportação Dupla
O módulo `report_deck.py` (também invocável via CLI ou integrado ao `reco_monitoring_diff.py`) suporta:
- `--deck monitoring_deck.pdf`: gera o deck completo 16:9 em PDF vetorial;
- `--figures-dir monitoring_pdfs/`: salva cada histograma individualmente como `<nome_histograma>.pdf` para inclusão direta em artigos ou comparação lado a lado.

---

## 5. Integração com `Makefile` e `.github/workflows/`

### `Makefile`
```makefile
test-units:
	source build/lzt_setup.sh && python3 tests/units/test_units.py

test-reco:
	source build/lzt_setup.sh && python3 -m unittest discover -s tests/reco -p "test_*.py" -v

test: test-units test-reco
```

### `.github/workflows/ci.yml`
- Executa `make test-units` e `make test-reco`;
- Faz upload de `monitoring_deck.pdf` e `monitoring_pdfs/` como **artifact** do workflow para inspeção visual direta no GitHub Actions.

---

## 6. Plano de Implementação Incremental

1. **Fase 1:** Criar `tests/units/test_units.py` e mover `test_parallel.py` para `tests/units/`.
2. **Fase 2:** Criar `tests/reco/helpers.py`, `test_generators.py`, `test_reco_sequence_galtic.py`, `test_reco_sequence_atlas.py` e `test_pileup_merge_sequence.py`.
3. **Fase 3:** Implementar `tests/reco/report_deck.py` (figuras PDF individuais + deck de slides 16:9 com suporte a comparação) e `test_monitoring_sequence.py`.
4. **Fase 4:** Atualizar `Makefile`, `.github/workflows/ci.yml`, `tests/README.md` e validar executando a suíte completa.
