.PHONY: test diff fmt tf-init tf-test

test:
	python3 -m unittest discover -s tests -v

diff:
	python3 -m driftwatch.cli samples/baseline.json samples/current.json

fmt:
	cd terraform/environments/dev && terraform fmt -check -recursive ../..

tf-init:
	cd terraform/environments/dev && terraform init -backend=false -input=false

tf-test: tf-init
	cd terraform/environments/dev && terraform test
