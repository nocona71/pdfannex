.PHONY: help check test test-fast smoke e2e doc package install install-release clean

check: ## Tests and smoke builds (run before a pull request)
	./scripts/check

test: ## l3build regression tests
	l3build check

test-fast: ## Packaging and TDS installer tests only
	python3 testfiles/test_packaging.py
	python3 testfiles/test_tds_installer.py

smoke: ## Compile sample documents with all three engines
	./scripts/smoke-tex

e2e: package ## Build the CTAN archive and test it in a clean TEXMFHOME
	./scripts/e2e-ctan build/pdfannex-ctan.zip

doc: ## Build the manual into build/doc/
	./scripts/run-l3build doc

package: ## Build the CTAN and TDS archives into build/
	./scripts/run-l3build ctan

install: ## Install from this source tree (l3build)
	l3build install

install-release: ## Install or upgrade the latest GitHub release
	./scripts/install-latest.sh

clean: ## Remove build output
	l3build clean
	rm -rf build

help: ## List the targets
	@awk -F':.*## ' '/^[a-z0-9-]+:.*## /{printf "  make %-16s %s\n", $$1, $$2}' Makefile
