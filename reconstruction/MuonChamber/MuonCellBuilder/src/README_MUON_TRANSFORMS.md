# Câmara de múons: guia de uso

O Lorenzetti suporta uma câmara de múons em paralelo ao calorímetro. Todos os
scripts de transformação (`simu`, `digit`, `merge`, `reco`, `ntuple`) aceitam o
mesmo argumento:

```bash
--systems {calorimeter,muon,atlas}    # default: calorimeter
```

| `--systems`             | Calorímetro | Câmara de múons |
|-------------------------|-------------|-----------------|
| `calorimeter` (default) | sim         | não             |
| `muon`                  | não         | sim             |
| `atlas`                 | sim         | sim             |

Sem a flag, o comportamento é idêntico ao oficial (só calorímetro). A flag
**não filtra partículas**: elétrons, múons etc. continuam sendo simulados
conforme o arquivo de entrada. Ela só define quais detectores produzem
hits, células, clusters e múons.

## Pré-requisitos

Os modos `muon` e `atlas` precisam que os módulos de múons estejam no
`PYTHONPATH` (normalmente via `source build/lzt_setup.sh`):

| Etapa      | Módulo               | Caminho                                              |
|------------|----------------------|------------------------------------------------------|
| `simu`     | `MuonHitBuilder`     | `reconstruction/MuonChamber/MuonCellBuilder/python`  |
| `digit`    | `MuonCellBuilder`    | `reconstruction/MuonChamber/MuonCellBuilder/python`  |
| `reco`     | `MuonClusterMaker`   | `reconstruction/MuonChamber/MuonClusterBuilder/python` |
| `reco`     | `MuonBuilder`        | `reconstruction/physics/MuonBuilder/python`          |

Para conferir:

```bash
python -c 'from MuonBuilder import MuonBuilderCfg'
```

Com `--detector v2`, os scripts também precisam das variáveis
`LORENZETTI_ATLAS_RUN4_GEOMETRY` e `LORENZETTI_FIELD_MAP` (ou das opções
`--atlas-run4-geometry` e `--atlas-field-map`), pois `--atlas-run4` vem ligado
por padrão. Detalhes em `simu_trf.py --help`.

## Como usar

Cada etapa pode ser chamada direto (`simu_trf.py ...`) ou pelo `lzt.py`:

```bash
lzt.py trf simu   -i input.EVT.root -o output.HIT.root --systems atlas ...
lzt.py trf digit  ...
lzt.py trf merge  ...
lzt.py trf reco   ...
lzt.py trf ntuple ...
```

O `lzt.py` exige a variável `LORENZETTI_SCRIPTS_DIR`. Os exemplos abaixo usam
os scripts diretamente.

### 1. Cadeia completa (calorímetro + múons)

```bash
# Simulação
simu_trf.py   -i input.EVT.root  -o output.HIT.root  -nt 8 \
              --detector v2  --systems atlas

# (opcional) Overlay de pileup
merge_trf.py  -i output.HIT.root -o output.merged.HIT.root \
              --low-pileup-files  low/  \
              --high-pileup-files high/ \
              --pileup-avg 40 --pileup-sigma 10 \
              --systems atlas

# Digitalização
digit_trf.py  -i output.HIT.root  -o output.ESD.root  \
              --detector v2  --systems atlas

# Reconstrução
reco_trf.py   -i output.ESD.root  -o output.AOD.root  --systems atlas

# Ntuple plano
ntuple_trf.py -i output.AOD.root  -o output.NTUPLE.root --systems atlas
```

### 2. Apenas calorímetro (comportamento oficial)

```bash
simu_trf.py   -i input.EVT.root  -o output.HIT.root  -nt 8 --detector v2
digit_trf.py  -i output.HIT.root  -o output.ESD.root  --detector v2
reco_trf.py   -i output.ESD.root  -o output.AOD.root
ntuple_trf.py -i output.AOD.root  -o output.NTUPLE.root
```

### 3. Apenas câmara de múons

```bash
simu_trf.py   -i input.EVT.root  -o output.HIT.root  -nt 8 \
              --detector v1  --systems muon

digit_trf.py  -i output.HIT.root  -o output.ESD.root  \
              --detector v1  --systems muon

reco_trf.py   -i output.ESD.root  -o output.AOD.root  --systems muon

ntuple_trf.py -i output.AOD.root  -o output.NTUPLE.root --systems muon
```

No modo `muon`, o ntuple tem uma entrada por evento. No modo `atlas`, uma
entrada por elétron, com os branches `mu_*` preenchidos.

## Regras importantes

1. **Use o mesmo `--systems` em todas as etapas.** Se simular com `atlas` e
   digitalizar com `calorimeter`, os hits de múons são ignorados.

2. **Use a mesma geometria na simulação e na digitalização.** `--detector` e as
   opções da geometria ATLAS (`--atlas-emb`, `--tile-atlas-cells` etc.) devem
   coincidir entre `simu_trf.py` e `digit_trf.py`.

3. **`--systems` é ortogonal a `--detector v1/v2`.** A geometria é escolhida por
   `--detector`; os detectores que produzem hits, por `--systems`.

4. **`merge_trf.py` não aplica pileup em múons.** No modo `atlas`, `Hits` passa
   pelo `PileupMerge` e `MuonHits` segue direto do evento principal. No modo
   `muon` o `PileupMerge` é ignorado, mas os argumentos de pileup
   (`--low-pileup-files`, `--high-pileup-files`, `--pileup-avg`,
   `--pileup-sigma`) continuam obrigatórios.

5. **Combinações não suportadas no modo `muon`:**
   - `simu_trf.py --free-running-hits` e `--free-running-keep-hits`
   - `digit_trf.py --save-all-cells`

6. **Região de interesse (RoI).** Por padrão, `simu_trf.py` e `digit_trf.py`
   gravam só os hits e células dentro da RoI em torno das partículas
   verdadeiras. Use `--save-all-hits` (simu) e `--save-all-cells` (digit, só
   com calorímetro) para gravar tudo; `--save-all-hits` inclui os hits de múons.

## Chaves de recordables por etapa

| Etapa           | Entrada                                                         | Saída                                                                                                  |
|-----------------|-----------------------------------------------------------------|--------------------------------------------------------------------------------------------------------|
| `simu_trf.py`   | `Events`, `Particles`, `Seeds` (arquivo EVT)                    | `Events`, `Particles`, `Seeds`, `Hits`, `MuonHits`                                                     |
| `merge_trf.py`  | `Hits`, `MuonHits`, `Events`, `Particles`, `Seeds` + pileup     | `Hits` (mesclado), `MuonHits` (sem alteração), `Events`, `Particles`, `Seeds`                          |
| `digit_trf.py`  | `Hits`, `MuonHits`, `Events`, `Particles`, `Seeds`              | `Cells`, `TruthCells`, `MuonCells`, `TruthMuonCells`, `EventInfo`, `Particles`, `Seeds`                |
| `reco_trf.py`   | `Cells`, `TruthCells`, `MuonCells`, `Events`, `Particles`, `Seeds` | `Clusters`, `TruthClusters`, `Rings*`, `TruthRings*`, `Electrons`, `TruthElectrons`, `MuonCells`, `MuonClusters`, `Muons` |
| `ntuple_trf.py` | AOD completo                                                    | `physics` (TTree plano)                                                                                |

No ESD, as células de múons ficam no branch `MuonChamberCellContainer_MuonCells`;
o `reco_trf.py` já usa esse nome para ler a coleção.

## Reconstrução de múons

A reconstrução tem duas etapas, ambas em `reco_trf.py --systems muon|atlas`:

1. `MuonClusterMaker` agrupa as células de múons em clusters
   (`MuonClusters`), em janelas de η/φ de 0,3 e de 1500 mm em x, y e z.
2. `MuonBuilder` (classe `MuonMaker`) transforma cada cluster em um múon
   MS-only (`Muons`), aplicando cortes de qualidade inspirados no ATLAS 2016
   (arXiv:1603.05598).

Os cortes usam três variáveis do cluster: `nCells` (número de células),
`chi2` (qualidade do fit) e `fracMax` (`emaxs2 / totalEnergy`, concentração de
energia). Todo cluster também precisa de energia total acima de 10 keV.

| Categoria  | `quality` | `min_cells` | `max_chi2` | `min_fracMax` |
|------------|-----------|-------------|------------|---------------|
| Very Loose | 1         | 1           | 999        | 0.5           |
| Loose      | 2         | 2           | 30         | 0.6           |
| Medium     | 3         | 2           | 15         | 0.7           |
| Tight-like | 4         | 3           | 8          | 0.8           |

O `quality` do múon é o da categoria mais restritiva que o cluster satisfaz.
As flags `isVeryLoose`, `isLoose`, `isMedium` e `isTight` são gravadas
separadamente, então um múon Tight-like também tem as outras três verdadeiras.
Clusters que não passam nem no Very Loose são descartados.

Os cortes podem ser sobrescritos pelas propriedades `VLooseCuts`, `LooseCuts`,
`MediumCuts` e `TightCuts`, no formato `[chi2_cut, min_cells, min_fracMax]`.

> **Atenção:** o "Tight-like" é uma aproximação MS-only. O Tight oficial do
> ATLAS exige a combinação ID+MS, que não é reproduzida só com cortes do
> espectrômetro de múons.

Os histogramas de validação (qualidade, pT, η, φ, energia, `nCells`, `chi2`,
`fracMax` e correlações 2D) ficam em `Expert/MuonMaker`.

## Ntuple: branches de múons

Com `--systems atlas`, o `ntuple_trf.py` adiciona ao TTree `physics`:

- `mu_n`: número de múons no evento
- `mu_pt`: pT (GeV)
- `mu_eta`: η
- `mu_phi`: φ
- `mu_e`: energia (GeV)
- `mu_charge`: carga
- `mu_author`: tipo de múon (`author`)

Os branches de calorímetro e elétron permanecem inalterados.

O script detecta sozinho o que existe no AOD (`MuonContainer_*`,
`MuonClusterContainer_*`, `MuonChamberCellContainer_*`) e só despeja clusters e
células de múons se esses branches estiverem presentes. Se nenhum branch de
múon for encontrado com `--systems muon` ou `atlas`, ele avisa e os branches
`mu_*` saem vazios.

## Problemas comuns

| Sintoma                                                      | Causa provável                                                                                       |
|--------------------------------------------------------------|------------------------------------------------------------------------------------------------------|
| `ImportError: ... MuonHitBuilder/MuonCellBuilder ... could not be imported` | Módulo de múons fora do `PYTHONPATH`. Rode `source build/lzt_setup.sh`.                  |
| `reco_trf.py` lista `MuonClusterMaker`/`MuonBuilder` no erro | Mesma causa; a mensagem mostra a exceção original e o caminho esperado.                              |
| Zero células de múons na reconstrução                        | ESD gerado sem `--systems muon` ou `atlas` na digitalização.                                         |
| Ntuple sem múons                                             | AOD gerado sem `--systems muon` ou `atlas` no `reco_trf.py`.                                         |
| `--atlas-run4 ... needs LORENZETTI_ATLAS_RUN4_GEOMETRY`      | `--detector v2` sem as variáveis de ambiente; defina-as ou use `--no-atlas-run4` e os `--no-*` relacionados. |
