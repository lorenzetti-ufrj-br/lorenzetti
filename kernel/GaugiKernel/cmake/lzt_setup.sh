

CURRENT_PATH=$PWD
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

cd $SCRIPT_DIR



# first level pcm
for file in "`pwd`"/*/*/*/*.pcm
do
  echo "ln -sf $file"
  ln -sf $file
done

for file in "`pwd`"/*/*/*.pcm
do
  echo "ln -sf $file"
  ln -sf $file
done

for file in "`pwd`"/*/*.pcm
do
  echo "ln -sf $file"
  ln -sf $file
done

# Link all libs
if [[ "$OSTYPE" == "darwin"* ]]; then
  for file in "`pwd`"/*.dylib
  do
    echo "ln -sf $file lib"
    ln -sf $file lib
  done
else # Unix system
  for file in "`pwd`"/*.so
  do
    echo "ln -sf $file lib"
    ln -sf $file lib
  done
fi




if [ ! -d "$SCRIPT_DIR/lib" ]; then
  # link all executables from generator package
  mkdir executables 
  for file in $PWD/*/*/*.exe
  do
    echo "copy executable: $file"
    ln -s $file executables
  done
fi




#
# Add libs and python to the path
#
if [ -d "/opt/lorenzetti-python/bin" ]; then
  export PATH=/opt/lorenzetti-python/bin:$PATH
fi
export LD_LIBRARY_PATH=$PWD/lib:$LD_LIBRARY_PATH
export PATH=$PWD/lib:$PWD:$PWD/executables:$PWD/scripts/filters:$PWD/scripts/reco:$PWD/scripts/monitoring:$PWD/scripts/ATLAS:$PWD/scripts/geoview:$PWD/scripts/prodview:$PWD/scripts/tests:$PWD/scripts/scripts:$PATH
export PYTHONPATH=$PWD/python:$PYTHONPATH
export LORENZETTI_SCRIPTS_DIR=$PWD/scripts
export LORENZETTI_DATA_DIR=$PWD/data
export LORENZETTI_GALTIC_DATA_DIR=$LORENZETTI_DATA_DIR/GALTIC
export LORENZETTI_ATLAS_DATA_DIR=$LORENZETTI_DATA_DIR/ATLAS
export LORENZETTI_GEOKERNEL_DATA_DIR=$LORENZETTI_DATA_DIR/GeoKernel
export LORENZETTI_GEOMETRY_DATA_DIR=$LORENZETTI_DATA_DIR/GeoKernel
export LORENZETTI_EVTGEN_DATA_DIR=$LORENZETTI_DATA_DIR/GenKernel
export LC_ALL=''
export RCM_NO_COLOR=0
export RCM_GRID_ENV=0

echo "Lorenzetti framework set."
cd $CURRENT_PATH
