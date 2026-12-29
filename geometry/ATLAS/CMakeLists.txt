file(GLOB SOURCES src/*.cxx)

# The ported ATLAS charge collection of the EM end-cap (F41 conserto 29): compiled as in the Athena release 23.0.14 (-O2 -DNDEBUG)
file(GLOB EMEC_PORT_SOURCES src/GeoSpecialShapes_*.cxx src/LArG4EC_*.cxx)
set_source_files_properties( ${EMEC_PORT_SOURCES} PROPERTIES COMPILE_OPTIONS "-O2;-DNDEBUG" )

file(GLOB_RECURSE HEADERS ATLAS/*.h)
set(DICT_HEADERS ATLAS/DetectorConstruction.h)

include_directories(${CMAKE_SOURCE_DIR} ${ROOT_INCLUDE_DIRS} ${CMAKE_CURRENT_SOURCE_DIR})
include_directories(${CMAKE_SOURCE_DIR}/kernel/GaugiKernel)
include_directories(${CMAKE_SOURCE_DIR}/kernel/G4Kernel)
include_directories(${CMAKE_SOURCE_DIR}/magfield/MagField)
include_directories(${CMAKE_SOURCE_DIR}/magfield/MagFieldElements)

ROOT_GENERATE_DICTIONARY(GeoV2Dict ${DICT_HEADERS} LINKDEF ${CMAKE_CURRENT_SOURCE_DIR}/src/LinkDef.h MODULE GeoV2)
add_library(GeoV2 OBJECT ${SOURCES} GeoV2Dict.cxx)
install(DIRECTORY ATLAS/ DESTINATION geometry/ATLAS)

gaugi_install_python_modules( ${CMAKE_CURRENT_SOURCE_DIR}/python ATLAS)
gaugi_install_scripts_modules( ${CMAKE_CURRENT_SOURCE_DIR}/scripts ATLAS)

# Copy local lightweight geometry, tables & pulse assets into build/data/ATLAS (gaugi_download reserved for heavy binaries)
file(COPY
  ${CMAKE_CURRENT_SOURCE_DIR}/data/atlas_geometry.json
  ${CMAKE_CURRENT_SOURCE_DIR}/data/emec_tables_atlas_p2_run4_01_01_00.csv
  ${CMAKE_CURRENT_SOURCE_DIR}/data/hv_emec_map_v02.dat
  ${CMAKE_CURRENT_SOURCE_DIR}/data/lar_fcal_electrodes_06.csv
  ${CMAKE_CURRENT_SOURCE_DIR}/data/pulse_lar.dat
  ${CMAKE_CURRENT_SOURCE_DIR}/data/pulse_tile.dat
  DESTINATION ${CMAKE_BINARY_DIR}/data/ATLAS
)
