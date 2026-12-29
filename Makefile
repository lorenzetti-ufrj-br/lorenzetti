SHELL := /bin/bash

DOCKER_NAMESPACE=lorenzetti
SETUP_SCRIPT=../kernel/GaugiKernel/cmake/lzt_setup.sh

all: build_sources

build_sources:
	mkdir -p build
	cd build && cmake .. && make -j$$(nproc 2>/dev/null || echo 4) && cp ${SETUP_SCRIPT} . && cd ..

DETECTOR ?= GALTIC
VERSION ?= 2
NOV ?= 10
PTEST_NOV ?= 500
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

.PHONY: all build_sources test rtest ztest jtest ptest docs doc_clean doc_venv_clean

VENV_DOC = docs/venv_doc

docs:
	@if [ ! -d "$(VENV_DOC)" ]; then \
		echo "Creating virtual environment for documentation..."; \
		virtualenv -p python $(VENV_DOC); \
		$(VENV_DOC)/bin/python -m pip install -r docs/requirements_doc.txt --no-cache-dir; \
	fi
	mkdir -p docs/doxygen/xml docs/source/api docs/source/cxx docs/source/tutorials && \
	cp notebooks/*.ipynb docs/source/tutorials/ && \
	printf "Python API\n==========\n\n.. toctree::\n   :maxdepth: 2\n\n   modules\n" > docs/source/api/index.rst && \
	printf "C++ API\n=======\n\n.. toctree::\n   :maxdepth: 2\n\n   kernel\n   events\n   generator\n   geometry\n   reconstruction\n" > docs/source/cxx/index.rst && \
	cd docs && doxygen Doxyfile && cd .. && \
	$(VENV_DOC)/bin/python docs/setup_doc_env.py && \
	$(VENV_DOC)/bin/python -m sphinx.ext.apidoc -o docs/source/api docs/mock_site_packages -f && \
	$(VENV_DOC)/bin/python docs/generate_cxx_rst.py && \
	$(VENV_DOC)/bin/python -m sphinx.cmd.build -E -b html docs/source docs/build/html

doc_clean:
	rm -rf docs/build docs/doxygen docs/source/api docs/source/cxx docs/source/tutorials docs/mock_site_packages
	rm -rf $(VENV_DOC)


