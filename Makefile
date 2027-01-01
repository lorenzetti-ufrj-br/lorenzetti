SHELL := /bin/bash

DOCKER_NAMESPACE=lorenzetti
SETUP_SCRIPT=../kernel/GaugiKernel/cmake/lzt_setup.sh

all: build_sources

build_sources:
	mkdir -p build
	cd build && cmake .. && make -j$$(nproc 2>/dev/null || echo 4) && cp ${SETUP_SCRIPT} . && cd ..

DETECTOR ?= GALTIC
VERSION ?= 3
NOV ?= 10
PTEST_NOV ?= 100
SEED ?= 512
TEST_OUT_DIR ?= build/reco_tests_out
ZTEST_OUT_DIR ?= build/physval_zee
JTEST_OUT_DIR ?= build/physval_jf17

test:
	source build/lzt_setup.sh && unit_tests.py

rtest:
	source build/lzt_setup.sh && reco_tests.py --stage all --detector $(DETECTOR) --version $(VERSION) --nov $(NOV) --seed $(SEED) --output-dir $(TEST_OUT_DIR)

ztest:
	source build/lzt_setup.sh && reco_tests.py \
		-s generation -s verify_evt_zee \
		-s simulation -s verify_hit \
		-s digitization -s verify_esd \
		-s reconstruction -s verify_aod \
		-s physval -s count_objects \
		--sample zee --detector $(DETECTOR) --version $(VERSION) --nov $(PTEST_NOV) --seed $(SEED) --output-dir $(ZTEST_OUT_DIR)

jtest:
	source build/lzt_setup.sh && reco_tests.py \
		-s generation -s verify_evt_zee \
		-s simulation -s verify_hit \
		-s digitization -s verify_esd \
		-s reconstruction -s verify_aod \
		-s physval \
		--sample jf17 --detector $(DETECTOR) --version $(VERSION) --nov $(PTEST_NOV) --seed $(SEED) --output-dir $(JTEST_OUT_DIR)

ptest: ztest

.PHONY: all build_sources test rtest ztest jtest ptest prod_env docs docs_serve docs_view doc_clean doc_venv_clean

VENV_PROD = build/venv_prod
VENV_DOC = docs/venv_doc
DOCS_PORT ?= 8000

prod_env:
	@mkdir -p build
	@if [ ! -d "$(VENV_PROD)" ]; then \
		echo "Creating host virtual environment for prod_manager in $(VENV_PROD)..."; \
		python3 -m venv $(VENV_PROD); \
	fi
	$(VENV_PROD)/bin/python -m pip install -r reconstruction/reco/requirements_prod.txt -r viewers/prodview/requirements.txt --no-cache-dir
	@printf '%s\n' \
		'#!/usr/bin/env bash' \
		'SCRIPT_DIR="$$( cd "$$( dirname "$${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"' \
		'export LORENZETTI_BUILD_DIR="$$SCRIPT_DIR"' \
		'export PATH="$$SCRIPT_DIR/venv_prod/bin:$$SCRIPT_DIR/scripts/reco:$$SCRIPT_DIR/scripts/prodview:$$SCRIPT_DIR/scripts/geoview:$$PATH"' \
		'export PYTHONPATH="$$SCRIPT_DIR/python:$$PYTHONPATH"' \
		'echo "Lorenzetti host production environment set (LORENZETTI_BUILD_DIR=$$LORENZETTI_BUILD_DIR)."' \
		> build/lzt_prod_setup.sh
	@chmod +x build/lzt_prod_setup.sh
	@echo "Done! Run: source build/lzt_prod_setup.sh"

docs:
	@if [ ! -d "$(VENV_DOC)" ]; then \
		echo "Creating virtual environment for documentation..."; \
		if ! command -v doxygen >/dev/null 2>&1 && command -v conda >/dev/null 2>&1; then \
			conda create -y -p $(VENV_DOC) -c conda-forge python=3.10 "doxygen<1.12" pandoc graphviz; \
		else \
			python3 -m venv $(VENV_DOC); \
		fi; \
		$(VENV_DOC)/bin/python -m pip install -r docs/requirements_doc.txt --no-cache-dir; \
	fi
	export LC_ALL=C.UTF-8 LANG=C.UTF-8 PATH="$(CURDIR)/$(VENV_DOC)/bin:$$PATH" LD_LIBRARY_PATH="$(CURDIR)/$(VENV_DOC)/lib" && \
	mkdir -p docs/doxygen/xml docs/source/api docs/source/cxx docs/source/tutorials && \
	cp notebooks/*.ipynb docs/source/tutorials/ && \
	printf "Python API\n==========\n\n.. toctree::\n   :maxdepth: 2\n\n   modules\n" > docs/source/api/index.rst && \
	printf "C++ API\n=======\n\n.. toctree::\n   :maxdepth: 2\n\n   kernel\n   events\n   generator\n   geometry\n   magfield\n   reconstruction\n   tools\n" > docs/source/cxx/index.rst && \
	cd docs && doxygen Doxyfile && cd .. && \
	$(VENV_DOC)/bin/python docs/setup_doc_env.py && \
	$(VENV_DOC)/bin/python -m sphinx.ext.apidoc -o docs/source/api docs/mock_site_packages -f && \
	$(VENV_DOC)/bin/python docs/generate_cxx_rst.py && \
	$(VENV_DOC)/bin/python -m sphinx.cmd.build -E -b html docs/source docs/build/html

docs_serve: docs
	@echo "Serving documentation at http://127.0.0.1:$(DOCS_PORT) (Ctrl+C to stop)"
	$(VENV_DOC)/bin/python -m http.server $(DOCS_PORT) -d docs/build/html

docs_view:
	@echo "Serving documentation at http://127.0.0.1:$(DOCS_PORT) (Ctrl+C to stop)"
	$(VENV_DOC)/bin/python -m http.server $(DOCS_PORT) -d docs/build/html

doc_clean:
	rm -rf docs/build docs/doxygen docs/source/api docs/source/cxx docs/source/tutorials docs/mock_site_packages
	rm -rf $(VENV_DOC)


