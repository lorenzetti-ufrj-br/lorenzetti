
import os
import shutil

# mapping based on grepped output
mapping = {
    'kernel/G4Kernel/python': 'G4Kernel',
    'kernel/GaugiKernel/python': 'GaugiKernel',
    'kernel/GenKernel/python': 'GenKernel',
    'kernel/GeoKernel/python': 'GeoKernel',
    'events/CaloCell/python': 'CaloCell',
    'events/CaloCluster/python': 'CaloCluster',
    'events/CaloRings/python': 'CaloRings',
    'events/Egamma/python': 'Egamma',
    'events/EventInfo/python': 'EventInfo',
    'events/SpacePoint/python': 'SpacePoint',
    'generator/filters/python': 'filters',
    'geometry/GALTIC/python': 'GALTIC',
    'geometry/ATLAS/python': 'ATLAS',
    'magfield/MagField/python': 'magfield',
    'reconstruction/calorimeter/CaloCellBuilder/python': 'CaloCellBuilder',
    'reconstruction/calorimeter/CaloClusterBuilder/python': 'CaloClusterBuilder',
    'reconstruction/calorimeter/CaloHitBuilder/python': 'CaloHitBuilder',
    'reconstruction/calorimeter/CaloRingsBuilder/python': 'CaloRingsBuilder',
    'reconstruction/io/RootStreamBuilder/python': 'RootStreamBuilder',
    'reconstruction/monitoring/python': 'Monitoring',
    'reconstruction/physics/EgammaBuilder/python': 'EgammaBuilder',
    'tools/calorimeter/CaloHitTools/python': 'CaloHitTools',
    'tools/calorimeter/AtlasCaloHitTools/python': 'AtlasCaloHitTools',
    'tools/calorimeter/CaloCellTools/python': 'CaloCellTools',
    'tools/calorimeter/CaloClusterTools/python': 'CaloClusterTools',
    'tools/calorimeter/CaloRingsTools/python': 'CaloRingsTools',
    'visualizer/python': 'visualizer',
}

base_dir = os.path.abspath('.')
mock_dir = os.path.join(base_dir, 'docs/mock_site_packages')

for src_rel, pkg_name in mapping.items():
    src = os.path.join(base_dir, src_rel)
    dst = os.path.join(mock_dir, pkg_name)
    if not os.path.exists(src):
        print(f"Skipping {src} (not found)")
        continue
    
    print(f"Copying {src} -> {dst}")
    # Overwrite existing directory without deleting it first to avoid permission issues
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
