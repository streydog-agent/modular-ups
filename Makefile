# Read-only offline checks. No hardware access or programming.
.PHONY: check verify layout control electronics mechanical firmware engineering
export PYTHONDONTWRITEBYTECODE := 1
export OPENBLAS_NUM_THREADS := 1
KICAD_PYTHON ?= /usr/bin/python3

check: layout
	sh firmware/verify.sh host
	sh verification/verify.sh quick

verify: layout electronics mechanical firmware engineering

layout:
	python3 -B tools/check.py

control:
	python3 -B electronics/Power/check.py --check
	python3 -B electronics/Control/check.py --check
	python3 -B verification/control-removals/check.py --check
	python3 -B verification/cold-tap/check.py

electronics: control
	cd electronics && "$(KICAD_PYTHON)" -B verify.py
	"$(KICAD_PYTHON)" -B electronics/check_projects.py
	"$(KICAD_PYTHON)" -B electronics/distribution/check.py --cad
	@set -eu; scratch=$$(mktemp -d); trap 'rm -rf -- "$$scratch"' EXIT; \
	  "$(KICAD_PYTHON)" -B electronics/distribution/Assembly/build.py --check --cad "$$scratch/variant"
	if test -f electronics/extra_rules.py; then python3 -B electronics/extra_rules.py; fi

mechanical:
	bash mechanical/rebuild.sh verify

firmware:
	sh firmware/verify.sh full

engineering:
	sh verification/verify.sh full
