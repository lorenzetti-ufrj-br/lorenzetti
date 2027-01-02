cmake_minimum_required(VERSION 3.0)
project(lorenzetti)


set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fPIC -DDROP_CGAL -Wno-cpp")
set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -fPIC")
set(CMAKE_POSITION_INDEPENDENT_CODE ON)


# Set by hand pythia and fastjet
set( FASTJET_INCLUDE_DIRS $ENV{FASTJET_INCLUDE})
set( PYTHIA8_INCLUDE_DIRS $ENV{PYTHIA8_INCLUDE})
set( HEPMC_INCLUDE_DIRS $ENV{HEPMC_INCLUDE})
file(GLOB FASTJET_LIBRARIES $ENV{FASTJET_LIBRARIES}/*.dylib $ENV{FASTJET_LIBRARIES}/*.so)
file(GLOB PYTHIA8_LIBRARIES $ENV{PYTHIA8_LIBRARIES}/*.a $ENV{PYTHIA8_LIBRARIES}/*.so)


find_package(OpenMP)
if(OpenMP_FOUND)
  set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} ${OpenMP_C_FLAGS}")
  set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} ${OpenMP_CXX_FLAGS}")
endif()



#----------------------------------------------------------------------------
# Find Geant4 package, activating all available UI and Vis drivers by default
# You can set WITH_GEANT4_UIVIS to OFF via the command line or ccmake/cmake-gui
# to build a batch mode only executable
option(WITH_GEANT4_UIVIS "Build example with Geant4 UI and Vis drivers" ON)
if(WITH_GEANT4_UIVIS)
  find_package(Geant4 REQUIRED ui_all vis_all)
else()
  find_package(Geant4 REQUIRED)
endif()

#----------------------------------------------------------------------------
# Setup Geant4 include directories and compile definitions
include(${Geant4_USE_FILE})

# Optional: the GeoModel libraries (GeoModelCore, GeoModelIO, GeoModelG4 of the GeoModel project, release 6.29.0) for --atlas-run4, which
# imports volumes of the ATLAS geometry of the simulation from its GeoModel SQLite dump (geometry/src/AtlasGeoModelImport.h; F41 conserto
# 27). GEOMODEL_DIR (CMake variable or environment) is their install prefix; without it Lorenzetti is built as before.
set( GEOMODEL_DIR $ENV{GEOMODEL_DIR} CACHE PATH "Install prefix of the GeoModel libraries (optional)" )
set( GEOMODEL_LIBRARIES "" )
if( GEOMODEL_DIR AND EXISTS ${GEOMODEL_DIR}/lib/libGeoModel2G4.so )
  message( STATUS "GeoModel found in ${GEOMODEL_DIR}: --atlas-run4 enabled" )
  add_definitions( -DLORENZETTI_WITH_GEOMODEL )
  foreach( lib GeoModelRead GeoModelDBManager GeoModelKernel GeoModel2G4 GeoMaterial2G4 GeoModelHelpers GeoGenericFunctions
           GeoModelIOHelpers TFPersistification )
    list( APPEND GEOMODEL_LIBRARIES ${GEOMODEL_DIR}/lib/lib${lib}.so )
  endforeach()
  find_library( SQLITE3_LIBRARY NAMES sqlite3 libsqlite3.so.0 )
  list( APPEND GEOMODEL_LIBRARIES ${SQLITE3_LIBRARY} )
else()
  message( STATUS "GeoModel not found (GEOMODEL_DIR): --atlas-run4 disabled" )
endif()
include_directories(${CMAKE_SOURCE_DIR} ${Geant4_INCLUDE_DIRS} ${CMAKE_CURRENT_SOURCE_DIR})
include_directories(${CMAKE_SOURCE_DIR}/kernel/GaugiKernel)
include_directories(${CMAKE_SOURCE_DIR}/magfield/MagField)
include_directories(${CMAKE_SOURCE_DIR}/magfield/MagFieldElements)


#----------------------------------------------------------------------------
# Find ROOT (required package)
find_package(ROOT COMPONENTS EG Eve Geom Gui GuiHtml GenVector Hist Physics Matrix Graf RIO Tree Gpad RGL MathCore)
include(${ROOT_USE_FILE})

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
string(REGEX REPLACE "-std=c\\+\\+[0-9a-z]+" "-std=c++20" CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS}")
if(NOT CMAKE_CXX_FLAGS MATCHES "-std=c\\+\\+20")
  set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -std=c++20")
endif()


#----------------------------------------------------------------------------
include(kernel/GaugiKernel/cmake/InstallGaugiFunctions.cmake)
gaugi_initialize()




#set( Python_ADDITIONAL_VERSIONS 3.0)
find_package( PythonInterp REQUIRED)
find_package( PythonLibs REQUIRED)
#find_package( Boost COMPONENTS python system filesystem)
#include_directories( ${Boost_INCLUDE_DIR} )
#link_directories( ${Boost_LIBRARY_DIR} )

# include simulation tools
include_directories( ${FASTJET_INCLUDE_DIRS} )
include_directories( ${PYTHIA8_INCLUDE_DIRS} )
include_directories( ${HEPMC_INCLUDE_DIRS} )

# PyArrow include for tabular export (Parquet)
execute_process(COMMAND python3 -c "import pyarrow; print(pyarrow.get_include())" OUTPUT_VARIABLE PYARROW_INCLUDE OUTPUT_STRIP_TRAILING_WHITESPACE)
if(NOT PYARROW_INCLUDE AND EXISTS "/opt/lorenzetti-python/lib/python3.10/site-packages/pyarrow/include")
  set(PYARROW_INCLUDE "/opt/lorenzetti-python/lib/python3.10/site-packages/pyarrow/include")
endif()
if(PYARROW_INCLUDE)
  include_directories(${PYARROW_INCLUDE})
endif()


# kernel
add_subdirectory( kernel/GaugiKernel )
add_subdirectory( kernel/G4Kernel )
add_subdirectory( kernel/GenKernel )
add_subdirectory( kernel/GeoKernel )



# event packages
add_subdirectory( events/CaloHit )
add_subdirectory( events/CaloCell )
add_subdirectory( events/SpacePoint )
add_subdirectory( events/CaloCluster )
add_subdirectory( events/EventInfo )
add_subdirectory( events/TruthParticle )
add_subdirectory( events/CaloRings )
add_subdirectory( events/Egamma)
# magnetic field service
add_subdirectory( magfield/MagFieldElements )
add_subdirectory( magfield/MagField )
# detector definitions
add_subdirectory( geometry/GALTIC )
add_subdirectory( geometry/ATLAS )
# interactive web viewers (GeoView & ProdView)
add_subdirectory( viewers )



# reconstruction package

add_subdirectory( reconstruction/calorimeter/CaloCellBuilder )
add_subdirectory( reconstruction/calorimeter/CaloClusterBuilder )
add_subdirectory( reconstruction/calorimeter/CaloRingsBuilder )
add_subdirectory( reconstruction/calorimeter/CaloHitBuilder )
add_subdirectory( tools/calorimeter/CaloHitTools )
add_subdirectory( tools/calorimeter/AtlasCaloHitTools )
add_subdirectory( tools/calorimeter/CaloCellTools )
add_subdirectory( tools/calorimeter/CaloClusterTools )
add_subdirectory( tools/calorimeter/CaloRingsTools )
add_subdirectory( reconstruction/io/RootStreamBuilder )
add_subdirectory( reconstruction/physics/EgammaBuilder )
add_subdirectory( reconstruction/monitoring )
add_subdirectory( reconstruction/reco )
## generator package

add_subdirectory( generator/filters )
add_subdirectory( tests )






add_library(lorenzetti SHARED
  $<TARGET_OBJECTS:GaugiKernel>
  $<TARGET_OBJECTS:G4Kernel>
  $<TARGET_OBJECTS:MagFieldElements>
  $<TARGET_OBJECTS:MagField>
  $<TARGET_OBJECTS:GeoV1>
  $<TARGET_OBJECTS:GeoV2>
  $<TARGET_OBJECTS:CaloHit>
  $<TARGET_OBJECTS:CaloCell>
  $<TARGET_OBJECTS:CaloCluster>
  $<TARGET_OBJECTS:EventInfo>
  $<TARGET_OBJECTS:TruthParticle>
  $<TARGET_OBJECTS:CaloRings>
  $<TARGET_OBJECTS:Egamma>
  $<TARGET_OBJECTS:SpacePoint>
  $<TARGET_OBJECTS:CaloHitBuilder>
  $<TARGET_OBJECTS:CaloHitTools>
  $<TARGET_OBJECTS:AtlasCaloHitTools>
  $<TARGET_OBJECTS:CaloCellBuilder>
  $<TARGET_OBJECTS:CaloCellTools>
  $<TARGET_OBJECTS:CaloClusterBuilder>
  $<TARGET_OBJECTS:CaloClusterTools>
  $<TARGET_OBJECTS:CaloRingsBuilder>
  $<TARGET_OBJECTS:CaloRingsTools>
  $<TARGET_OBJECTS:RootStreamBuilder>
  $<TARGET_OBJECTS:EgammaBuilder>
  $<TARGET_OBJECTS:Monitoring>
  $<TARGET_OBJECTS:GenKernel>
  $<TARGET_OBJECTS:filters>
)

message( STATUS ${FASTJET_LIBRARIES} )
message( STATUS ${PYTHIA8_LIBRARIES} )
message( STATUS ${HEPMC_LIBRARIES} )

execute_process(COMMAND python3 -c "import pyarrow, os; print(os.path.dirname(pyarrow.__file__))" OUTPUT_VARIABLE PYARROW_LIB_DIR OUTPUT_STRIP_TRAILING_WHITESPACE)
if(NOT PYARROW_LIB_DIR AND EXISTS "/opt/lorenzetti-python/lib/python3.10/site-packages/pyarrow")
  set(PYARROW_LIB_DIR "/opt/lorenzetti-python/lib/python3.10/site-packages/pyarrow")
endif()
file(GLOB PYARROW_LIBRARIES "${PYARROW_LIB_DIR}/libarrow.so*" "${PYARROW_LIB_DIR}/libparquet.so*")

target_link_Libraries(lorenzetti ${ROOT_LIBRARIES} 
                                 ${ROOT_COMPONENT_LIBRARIES} 
                                 #${Boost_PYTHON_LIBRARIES} 
                                 ${PYTHON_LIBRARIES} 
                                 #${Boost_FILESYSTEM_LIBRARY} 
                                 #${Boost_SYSTEM_LIBRARY} 
                                 ${Geant4_LIBRARIES} 
                                 ${FASTJET_LIBRARIES} 
                                 ${HEPMC_LIBRARIES}
                                 ${PYTHIA8_LIBRARIES}
                                 ${PYARROW_LIBRARIES}
                                 ${GEOMODEL_LIBRARIES} )
set( LORENZETTI_RPATH "" )
if( PYARROW_LIB_DIR )
  list( APPEND LORENZETTI_RPATH "${PYARROW_LIB_DIR}" )
endif()
if( GEOMODEL_LIBRARIES )
  list( APPEND LORENZETTI_RPATH "${GEOMODEL_DIR}/lib" )
endif()
if( LORENZETTI_RPATH )
  set_target_properties( lorenzetti PROPERTIES BUILD_RPATH "${LORENZETTI_RPATH}" INSTALL_RPATH "${LORENZETTI_RPATH}" )
endif()



