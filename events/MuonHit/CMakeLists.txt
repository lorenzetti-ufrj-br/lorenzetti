# ============================================================================
# MuonHit - CMakeLists.txt
# ============================================================================

file(GLOB_RECURSE MUONHIT_SOURCES
    "${CMAKE_CURRENT_SOURCE_DIR}/src/*.cxx"
)

file(GLOB_RECURSE MUONHIT_HEADERS
    "${CMAKE_CURRENT_SOURCE_DIR}/MuonHit/*.h"
)

# Diretórios de inclusão
set(MUONHIT_INCLUDE_DIRS
    "${CMAKE_SOURCE_DIR}"
    "${ROOT_INCLUDE_DIRS}"
    "${CMAKE_CURRENT_SOURCE_DIR}"
    "${CMAKE_CURRENT_SOURCE_DIR}/MuonHit"
    "${CMAKE_CURRENT_SOURCE_DIR}/../../core/GaugiKernel"
    "${CMAKE_CURRENT_SOURCE_DIR}/../MuonCell"
    "${CMAKE_CURRENT_SOURCE_DIR}/../MuonDefs"
)

# ============================================================================
# Geração do dicionário ROOT
# MODULE = nome da biblioteca final que realmente contém o dicionário
# (o MuonHitDict.cxx é linkado dentro da liblorenzetti.so). Sem isso, o
# .rootmap aponta para libMuonHitDict.so, que não existe.
# ============================================================================

ROOT_GENERATE_DICTIONARY(
    MuonHitDict
    ${MUONHIT_HEADERS}
    MODULE lorenzetti
    LINKDEF "${CMAKE_CURRENT_SOURCE_DIR}/src/LinkDef.h"
    OPTIONS
        -I${CMAKE_SOURCE_DIR}
        -I${CMAKE_CURRENT_SOURCE_DIR}
        -I${CMAKE_CURRENT_SOURCE_DIR}/../MuonCell
        -I${CMAKE_CURRENT_SOURCE_DIR}/../MuonDefs
        -I${CMAKE_CURRENT_SOURCE_DIR}/../../core/GaugiKernel
)

# ============================================================================
# Biblioteca de objetos
# ============================================================================

add_library(MuonHit OBJECT
    ${MUONHIT_SOURCES}
    ${CMAKE_CURRENT_BINARY_DIR}/MuonHitDict.cxx
)

target_include_directories(MuonHit PRIVATE
    ${MUONHIT_INCLUDE_DIRS}
)

# ============================================================================
# Instalação
# ============================================================================

install(
    FILES ${MUONHIT_HEADERS}
    DESTINATION MuonHit
)
