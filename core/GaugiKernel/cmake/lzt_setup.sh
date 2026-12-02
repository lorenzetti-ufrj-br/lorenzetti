CURRENT_PATH=$PWD
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

cd $SCRIPT_DIR

# LZT_ROOT: raiz do projeto (o lzt_setup.sh gerado fica em build/)
if [ -d "$SCRIPT_DIR/../reconstruction" ]; then
  LZT_ROOT="$( cd "$SCRIPT_DIR/.." &> /dev/null && pwd )"
else
  LZT_ROOT="$SCRIPT_DIR"
fi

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
export LD_LIBRARY_PATH=$PWD/lib:$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LZT_ROOT/build/events/MuonHit:$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LZT_ROOT/build/events/MuonCell:$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LZT_ROOT/build/events/MuonCluster:$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LZT_ROOT/build/events/Muon:$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LZT_ROOT/build/reconstruction/MuonChamber/MuonCellBuilder:$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LZT_ROOT/build/reconstruction/MuonChamber/MuonClusterBuilder:$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LZT_ROOT/build/reconstruction/physics/MuonBuilder:$LD_LIBRARY_PATH

export PATH=$PWD/lib:$PATH:$PWD:$PWD/executables:$PWD/scripts/filters:$PWD/scripts/reco:$PWD/scripts/ATLAS:$PWD/scripts/scripts

export PYTHONPATH=$PWD/python:$PYTHONPATH
export PYTHONPATH=$LZT_ROOT/reconstruction/MuonChamber/MuonCellBuilder/python:$PYTHONPATH
export PYTHONPATH=$LZT_ROOT/reconstruction/MuonChamber/MuonClusterBuilder/python:$PYTHONPATH
export PYTHONPATH=$LZT_ROOT/reconstruction/physics/MuonBuilder/python:$PYTHONPATH

export LORENZETTI_SCRIPTS_DIR=$PWD/scripts
export LORENZETTI_EVTGEN_DATA_DIR=$PWD/data/evtgen
export LORENZETTI_GEOMETRY_DATA_DIR=$PWD/data/geometry
export LC_ALL=''
export RCM_NO_COLOR=0
export RCM_GRID_ENV=0

echo "Lorenzetti framework set."
echo "LZT_ROOT = $LZT_ROOT"
cd $CURRENT_PATH
