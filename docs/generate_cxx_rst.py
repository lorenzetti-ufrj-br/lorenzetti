import os
import glob

# Top-level directories to scan
SOURCE_DIRS = ['kernel', 'events', 'generator', 'geometry', 'magfield', 'reconstruction', 'tools']
OUTPUT_DIR = 'docs/source/cxx'
SKIP_DIRS = {'legacy', 'tests', 'test', 'python', 'build', 'data', 'scripts', '__pycache__'}
SKIP_FILES = {'LinkDef.h', 'json.hpp', 'geomodel_compat_format.h'}

def generate_rst():
    base_path = os.getcwd()

    # Ensure output directory exists
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    for top_dir in SOURCE_DIRS:
        top_name = top_dir
        top_path = os.path.join(base_path, top_dir)
        
        if not os.path.isdir(top_path):
            continue
            
        print(f"Checking {top_dir}...")
        
        subdirs = [d for d in os.listdir(top_path) if os.path.isdir(os.path.join(top_path, d)) and d not in SKIP_DIRS]
        subdirs.sort()
        
        # Prepare content for top_dir.rst
        toctree_entries = []
        
        for subdir in subdirs:
            subdir_path = os.path.join(top_path, subdir)
            headers = []
            for root, dirs, files in os.walk(subdir_path):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for f in files:
                    if f in SKIP_FILES:
                        continue
                    if f.endswith('.h') or f.endswith('.hpp') or f.endswith('.hh'):
                        rel_path = os.path.relpath(os.path.join(root, f), base_path)
                        headers.append(rel_path)
            
            if not headers:
                continue
                
            headers.sort()
            toctree_entries.append(subdir)
            
            # Create subdir RST
            subdir_out_dir = os.path.join(OUTPUT_DIR, top_dir)
            if not os.path.exists(subdir_out_dir):
                os.makedirs(subdir_out_dir)
                
            subdir_rst_path = os.path.join(subdir_out_dir, f"{subdir}.rst")
            print(f"  Generating {subdir_rst_path} with {len(headers)} headers.")
            
            with open(subdir_rst_path, 'w') as f:
                f.write(f"{subdir}\n")
                f.write("=" * len(subdir) + "\n\n")
                f.write(f"Contents of ``{top_dir}/{subdir}``\n\n")
                
                for header in headers:
                    # Use full repo-relative path to avoid ambiguous filename matches in Breathe
                    f.write(f".. doxygenfile:: {header}\n")
                    f.write(f"   :project: Lorenzetti\n\n")

        # Now write top_dir.rst
        if toctree_entries:
            with open(os.path.join(OUTPUT_DIR, f"{top_name}.rst"), 'w') as f:
                title = top_name.capitalize()
                f.write(f"{title}\n")
                f.write("=" * len(title) + "\n\n")
                f.write(".. toctree::\n")
                f.write("   :maxdepth: 2\n\n")
                for entry in toctree_entries:
                    f.write(f"   {top_name}/{entry}\n")

if __name__ == "__main__":
    generate_rst()
