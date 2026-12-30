file(GLOB SOURCES src/*.cxx)
file(GLOB_RECURSE HEADERS GALTIC/*.h)
set(DICT_HEADERS GALTIC/DetectorConstruction.h)

include_directories(${CMAKE_SOURCE_DIR} ${ROOT_INCLUDE_DIRS} ${CMAKE_CURRENT_SOURCE_DIR})
include_directories(${CMAKE_SOURCE_DIR}/kernel/GaugiKernel)
include_directories(${CMAKE_SOURCE_DIR}/kernel/G4Kernel)
include_directories(${CMAKE_SOURCE_DIR}/magfield/MagField)

ROOT_GENERATE_DICTIONARY(GeoV1Dict ${DICT_HEADERS} LINKDEF ${CMAKE_CURRENT_SOURCE_DIR}/src/LinkDef.h MODULE GeoV1)
add_library(GeoV1 OBJECT ${SOURCES} GeoV1Dict.cxx)
install(FILES ${HEADERS} DESTINATION geometry/GALTIC)

gaugi_install_python_modules( ${CMAKE_CURRENT_SOURCE_DIR}/python GALTIC)

# Copy local lightweight geometry & pulse assets into build/data/GALTIC (gaugi_download reserved for heavy binaries)
file(COPY
  ${CMAKE_CURRENT_SOURCE_DIR}/data/galtic_v1_geometry.json
  ${CMAKE_CURRENT_SOURCE_DIR}/data/galtic_v2_geometry.json
  ${CMAKE_CURRENT_SOURCE_DIR}/data/galtic_v3_geometry.json
  ${CMAKE_CURRENT_SOURCE_DIR}/data/pulse_lar.dat
  ${CMAKE_CURRENT_SOURCE_DIR}/data/pulse_tile.dat
  DESTINATION ${CMAKE_BINARY_DIR}/data/GALTIC
)
