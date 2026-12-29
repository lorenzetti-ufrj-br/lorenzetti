# GeoKernel CMakeLists.txt
gaugi_install_python_modules(${CMAKE_CURRENT_SOURCE_DIR}/python GeoKernel)
gaugi_download(pulseLar.dat  calorimeter/pulses/pulseLar.dat)
gaugi_download(pulseTile.dat calorimeter/pulses/pulseTile.dat)
