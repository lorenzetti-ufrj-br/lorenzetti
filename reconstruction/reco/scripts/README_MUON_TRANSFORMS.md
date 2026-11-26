# Como rodar com `--systems muon` ou `--systems atlas`

Todos os scripts de transformação (`simu`, `digit`, `merge`, `reco`, `ntuple`)
aceitam o argumento:

```bash
--systems {calorimeter,muon,atlas}    # default: calorimeter
```

| `--systems`             | Calorímetro | Câmara de múons |
|-------------------------|-------------|-----------------|
| `calorimeter` (default) | sim         | não             |
| `muon`                  | não         | sim             |
| `atlas`                 | sim         | sim             |

A flag não filtra partículas: o que é simulado depende do arquivo de entrada.
Ela só define quais detectores produzem hits, células, clusters e múons.

## Pré-requisitos

Os módulos de múons precisam estar no `PYTHONPATH` (normalmente via
`source build/lzt_setup.sh`):

| Etapa   | Módulo             | Caminho                                                |
|---------|--------------------|--------------------------------------------------------|
| `simu`  | `MuonHitBuilder`   | `reconstruction/MuonChamber/MuonCellBuilder/python`    |
| `digit` | `MuonCellBuilder`  | `reconstruction/MuonChamber/MuonCellBuilder/python`    |
| `reco`  | `MuonClusterMaker` | `reconstruction/MuonChamber/MuonClusterBuilder/python` |
| `reco`  | `MuonBuilder`      | `reconstruction/physics/MuonBuilder/python`            |


## Cadeia completa

Cada etapa pode ser chamada direto (`simu_trf.py ...`) ou pelo
`lzt.py trf <etapa> ...` (exige `LORENZETTI_SCRIPTS_DIR`).

### Calorímetro e múons (`atlas`)

```bash
simu_trf.py   -i input.EVT.root  -o output.HIT.root  -nt 8 \
              --detector v2  --systems atlas

# opcional: overlay de pileup
merge_trf.py  -i output.HIT.root -o output.merged.HIT.root \
              --low-pileup-files  low/  \
              --high-pileup-files high/ \
              --pileup-avg 40 --pileup-sigma 10 \
              --systems atlas

digit_trf.py  -i output.HIT.root  -o output.ESD.root  \
              --detector v2  --systems atlas

reco_trf.py   -i output.ESD.root  -o output.AOD.root  --systems atlas

ntuple_trf.py -i output.AOD.root  -o output.NTUPLE.root --systems atlas
```

### Só múons (`muon`)

```bash
simu_trf.py   -i input.EVT.root  -o output.HIT.root  -nt 8 \
              --detector v1  --systems muon

digit_trf.py  -i output.HIT.root  -o output.ESD.root  \
              --detector v1  --systems muon

reco_trf.py   -i output.ESD.root  -o output.AOD.root  --systems muon

ntuple_trf.py -i output.AOD.root  -o output.NTUPLE.root --systems muon
```

## Regras importantes

1. **Use o mesmo `--systems` em todas as etapas.** Se simular com `atlas` e
   digitalizar com `calorimeter`, os hits de múons são ignorados.

2. **Use a mesma geometria na simulação e na digitalização.** `--detector` e as
   opções da geometria ATLAS devem coincidir entre `simu_trf.py` e
   `digit_trf.py`.

3. **`--systems` é independente de `--detector v1/v2`.** A geometria é escolhida
   por `--detector`; os detectores que produzem hits, por `--systems`.

4. **`merge_trf.py` não aplica pileup em múons.** No modo `atlas`, só `Hits`
   passa pelo `PileupMerge`; `MuonHits` segue sem alteração. No modo `muon` o
   `PileupMerge` é ignorado, mas os argumentos de pileup continuam obrigatórios.

5. **Não suportado no modo `muon`:**
   - `simu_trf.py --free-running-hits` e `--free-running-keep-hits`
   - `digit_trf.py --save-all-cells`

6. **RoI.** Por padrão, `simu_trf.py` e `digit_trf.py` gravam só o que está na
   região de interesse em torno das partículas verdadeiras. `--save-all-hits`
   (simu) grava tudo, inclusive os hits de múons.

7. **Saída do ntuple.** No modo `muon`, uma entrada por evento. No modo
   `atlas`, uma entrada por elétron, com os branches `mu_*` preenchidos.

