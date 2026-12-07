IMAGE ?= property-api
TAG   ?= dev
REL   ?= pp

.PHONY: test build load deploy forward undeploy

test:
	cd app && pip install -q -r requirements-dev.txt && pytest

build:
	docker build -t $(IMAGE):$(TAG) app

# Minikube: load local image into the cluster
load: build
	minikube image load $(IMAGE):$(TAG)

deploy: load
	helm upgrade --install $(REL) helm/property-platform \
		--set image.repository=$(IMAGE) --set image.tag=$(TAG) \
		--set replicaCount=1 --wait

forward:
	kubectl port-forward svc/$(REL)-property-platform-api 8080:80

undeploy:
	helm uninstall $(REL)
