# Proposta Arquitetural: GALTIC v3 (`GALTIC_V3.md`)

Especificação técnica detalhada para a criação do **GALTIC v3** (*General Argon Liquid and Tile Integrated Calorimeter — Version 3*) no framework **Lorenzetti**, trazendo **paridade geométrica 1:1 com o calorímetro ATLAS** (43 volumes: 35 ativos + 8 materiais mortos, cobertura completa até $|\eta| \approx 4.9$) preservando o motor paramétrico rápido e universal do GALTIC (`CaloHitTools` / `CaloGridCellTool`, 100% orientado a JSON).

---

## 1. Motivação

O **GALTIC v2** já reproduz a segmentação multi-segmento estilo ATLAS-TDR no barril e no endcap (`EMB`, `TileCal`, `EMEC`, `HEC1–3`), porém ainda diverge do **ATLAS** em quatro pontos importantes:
1. **Ausência do `HEC0`** (GALTIC v2 possui apenas `HEC1–3`, enquanto o ATLAS possui 4 camadas longitudinais `HEC0–3`).
2. **Ausência do Calorímetro Frontal (`FCAL1–3`)**, limitando a aceitação a $|\eta| < 3.2$ em vez de $|\eta| < 4.9$.
3. **Dimensões do Barril EM (`PSB`, `EMB1–3`)** ainda com `z_size = 6800 mm` e contagem de placas simplificada, em vez das dimensões nominais do ATLAS (`z_size = 6330 mm`, `PSB` em `r = 1430–1441 mm`, `EMB1/2/3` com `16/55/9` camadas e `rmax = 1980 mm`).
4. **Criostatos de material morto** modelados apenas como tubos cilíndricos simples (`G4Tubs`), sem suporte a `G4Polycone`.

O **GALTIC v3** unifica a geometria física com o ATLAS mantendo:
- **Zero dependência de GeoModel / `AtlasCaloHitTools`**;
- **Carregamento nativo em C++ (~1 ms)** via `GALTIC::DetectorConstruction::LoadGeometryFile()`;
- **100% de compatibilidade** com `simu_trf.py`, `digit_trf.py`, `reco_trf.py`, `prod_manager.py`, `geoview.py` e `physval`.

---

## 2. Comparação Detalhada: GALTIC v2 vs ATLAS vs GALTIC v3

| Característica | GALTIC v2 | ATLAS | **GALTIC v3 (Proposto)** |
| :--- | :--- | :--- | :--- |
| **Volumes totais** | 35 (27 ativos + 8 dead) | 43 (35 ativos + 8 dead) | **43 (35 ativos + 8 dead)** |
| **Barril EM (`PSB`, `EMB1–3`)** | `z = 6800 mm`, 12/50/14 placas | `z = 6330 mm`, 16/55/9 placas | **`z = 6330 mm`, 16/55/9 placas** |
| **`LAr::PSB` ($r_{\min} - r_{\max}$)** | `1460 – 1471.01 mm` | `1430 – 1441 mm` | **`1430 – 1441 mm`** |
| **`LAr::EMB1` ($r_{\min} - r_{\max}$)** | `1500 – 1572.36 mm` | `1500 – 1596 mm` | **`1500 – 1596 mm`** |
| **`LAr::EMB2` ($r_{\min} - r_{\max}$)** | `1572.36 – 1873.86 mm` | `1596 – 1926 mm` | **`1596 – 1926 mm`** |
| **`LAr::EMB3` ($r_{\min} - r_{\max}$)** | `1873.86 – 1958.28 mm` | `1926 – 1980 mm` | **`1926 – 1980 mm`** |
| **Tile Barrel (`TileCal1–3`)** | 3 camadas | 3 camadas (`Bar0–2`) | **3 camadas (dimensões ATLAS)** |
| **Tile Extended (`A` e `B`)** | 3 camadas × 2 lados | 3 camadas × 2 lados | **3 camadas × 2 lados (dimensões ATLAS)** |
| **EMEC (`PSE`, `EMEC1–3`, `A`/`B`)** | 4 camadas × 2 lados | 4 camadas × 2 lados | **4 camadas × 2 lados (TDR multi-segmento)** |
| **HEC (`A` e `B`)** | 3 camadas (`HEC1–3`) | **4 camadas (`HEC0–3`)** | **4 camadas (`HEC0–3`, 8 vols)** |
| **FCAL (`A` e `B`, $3.1 < \|\eta\| < 4.9$)** | Ausente | **3 camadas (`FCAL1–3`)** | **3 camadas (`FCAL1–3`, 6 vols)** |
| **Criostatos (Dead Material)** | `G4Tubs` | **`G4Polycone`** | **`G4Polycone`** |
| **Campo Magnético** | Solenoide 2 T (`DM::Solenoid`) | Solenoide 2 T ou Mapa ATLAS | **Solenoide 2 T (`DM::Solenoid`)** |
| **Motor de Hits** | `CaloHitTools` (universal) | `AtlasCaloHitTools` | **`CaloHitTools` (universal)** |

---

## 3. O que é um Polycone (`G4Polycone`) e qual a diferença para o Cilindro (`G4Tubs`)?

- **Cilindro (`G4Tubs`):** sólido tubular com **um único** raio interno (`rmin`) e **um único** raio externo (`rmax`) constantes ao longo de todo o comprimento `z_size`.
- **Polycone (`G4Polycone`):** sólido de revolução axial definido por uma lista de $N$ planos em $Z$ (`z_planes`), onde cada plano $i$ especifica seu próprio par `(rmin[i], rmax[i])`.

```text
Cilindro (G4Tubs):                     Polycone (G4Polycone):
  r_max ───────────────                 r_max[0] ────┐          ┌──── r_max[3]
  r_min ───────────────                              └──────────┘
        -L/2        +L/2                z[0]       z[1]       z[2]       z[3]
```

**Por que usar `G4Polycone` no GALTIC v3?**
- Os criostatos do ATLAS (`DM::Cryo::Barrel::InnerWarm`, `InnerCold`, `Outer`) possuem paredes com degraus e flanges ao longo de $Z$ para acomodar o solenoide e os cracks entre barril e endcap.
- Com `G4Polycone`, cada criostato é representado por **um único volume Geant4 sem overlaps**, com o mesmo orçamento de material ($X_0$) do ATLAS.
- **Importante:** `polycone` é utilizado **exclusivamente em volumes de material morto (`dead_material`)**, nunca em camadas sensíveis/ativas.

---

## 4. Impacto nos `CaloHitMaker` e `CaloCellMaker`

**Não é necessária nenhuma alteração na lógica C++ de `CaloHitMaker` ou `CaloCellMaker`:**

1. **Enums já existentes:** `CaloSampling::HEC0`, `CaloSampling::FCAL1`, `CaloSampling::FCAL2` e `CaloSampling::FCAL3` já estão definidos em `events/CaloCell/CaloCell/enumeration.h` e `CaloDefs.py`.
2. **Mapeamento 100% orientado a JSON:** `CaloHitMakerCfg` (GALTIC) lê dinamicamente os `readouts` (`eta_min`, `eta_max`, `delta_eta`, `delta_phi`) e os parâmetros de eletrônica (`noise`, `of_weights`, `pulse_file`) de cada volume ativo do JSON.
3. **`polycone` é passivo:** volumes `dead_material` não instanciam `CaloHitMaker` nem `CaloCellMaker`.
4. **Único ponto de verificação:** garantir nos testes unitários que `CaloHitBuilder` e `CaloCellBuilder` instanciam automaticamente os 35 makers ativos (incluindo `HEC0` e `FCAL1–3`) e que `CaloClusterBuilder` / `CaloRingsBuilder` processam eventos sem warnings.

---

## 5. Plano de Implementação (Arquivos)

1. **`geometry/GALTIC/GALTIC/DetectorConstruction.h` & `geometry/GALTIC/src/DetectorConstruction.cxx`:**
   - Adicionar parsing da chave opcional `"polycone"` (`z_planes`, `rmin`, `rmax`) em `LoadGeometryFile()` e construção de `G4Polycone` em `DefineVolumes()` (mesma lógica já validada em `geometry/ATLAS/src/DetectorConstruction.cxx`).
2. **`geometry/GALTIC/python/Layer.py`:**
   - Adicionar `FCalBuilder` (para `FCAL1–3` A/B) e método `.polycone(z_planes, rmin, rmax)` em `DeadMaterialBuilder`.
3. **`geometry/GALTIC/python/GalticCfg_v3.py`:**
   - Novo gerador declarativo (executável via `python3 GalticCfg_v3.py -o galtic_v3_geometry.json`) contendo os **35 volumes ativos** e **8 dead materials** com geometria 1:1 do ATLAS e eletrônica/OF weights explícitos.
4. **`geometry/GALTIC/data/galtic_v3_geometry.json` & `geometry/GALTIC/CMakeLists.txt`:**
   - Versionar o JSON gerado localmente em `geometry/GALTIC/data/` e copiá-lo para `build/data/GALTIC/` no `CMakeLists.txt`.
5. **`geometry/GALTIC/python/DetectorConstruction.py` & `geometry/GALTIC/python/__init__.py`:**
   - Registrar `Version=3` apontando para `galtic_v3_geometry.json`, habilitando:
     ```bash
     simu_trf.py -i Zee.EVT.root -o Zee.HIT.root --detector GALTIC --version 3
     ```
6. **Validação e Testes:**
   - Estender `geometry/GALTIC/tests/test_galtic_json.py` com testes para `GALTIC v3` (43 volumes, round-trip JSON, validação de `polycone` e `FCAL1–3`).
   - Rodar `make rtest DETECTOR=GALTIC VERSION=3 NOV=10` para validar a cadeia completa (`EVT → HIT → ESD → AOD → NTUPLE + PARQUET`) e inspecionar visualmente no `geoview.py`.
