"""
UNI Kubernetes Operator

Manages UNI deployments in Kubernetes clusters.
"""

from kopf import on, daemon
from kubernetes import client
import yaml
import logging


# Custom Resource Definition
def create_crd():
    """Create the UNI CRD"""
    return {
        "apiVersion": "apiextensions.k8s.io/v1",
        "kind": "CustomResourceDefinition",
        "metadata": {"name": "uniservices.uni.sh"},
        "spec": {
            "group": "uni.sh",
            "versions": [
                {
                    "name": "v1",
                    "served": True,
                    "storage": True,
                    "schema": {
                        "openAPIV3Schema": {
                            "type": "object",
                            "properties": {
                                "spec": {
                                    "type": "object",
                                    "properties": {
                                        "replicas": {"type": "integer", "default": 3},
                                        "image": {
                                            "type": "string",
                                            "default": "uni/uni-api:latest",
                                        },
                                        "resources": {
                                            "type": "object",
                                            "properties": {
                                                "requests": {
                                                    "type": "object",
                                                    "properties": {
                                                        "cpu": {"type": "string"},
                                                        "memory": {"type": "string"},
                                                    },
                                                },
                                                "limits": {
                                                    "type": "object",
                                                    "properties": {
                                                        "cpu": {"type": "string"},
                                                        "memory": {"type": "string"},
                                                    },
                                                },
                                            },
                                        },
                                        "config": {"type": "object"},
                                        "ingress": {
                                            "type": "object",
                                            "properties": {
                                                "enabled": {"type": "boolean"},
                                                "host": {"type": "string"},
                                                "tls": {"type": "boolean"},
                                            },
                                        },
                                        "autoscaling": {
                                            "type": "object",
                                            "properties": {
                                                "enabled": {"type": "boolean"},
                                                "minReplicas": {"type": "integer"},
                                                "maxReplicas": {"type": "integer"},
                                                "targetCPUUtilization": {
                                                    "type": "integer"
                                                },
                                            },
                                        },
                                        "monitoring": {
                                            "type": "object",
                                            "properties": {
                                                "enabled": {"type": "boolean"},
                                                "serviceMonitor": {"type": "boolean"},
                                            },
                                        },
                                        "persistence": {
                                            "type": "object",
                                            "properties": {
                                                "enabled": {"type": "boolean"},
                                                "size": {"type": "string"},
                                                "storageClass": {"type": "string"},
                                            },
                                        },
                                    },
                                },
                                "status": {
                                    "type": "object",
                                    "properties": {
                                        "phase": {"type": "string"},
                                        "replicas": {"type": "integer"},
                                        "readyReplicas": {"type": "integer"},
                                        "conditions": {"type": "array"},
                                        "lastUpdate": {"type": "string"},
                                    },
                                },
                            },
                        }
                    },
                }
            ],
            "scope": "Namespaced",
            "names": {
                "plural": "uniservices",
                "singular": "uniservice",
                "kind": "UNIService",
                "shortNames": ["uni"],
            },
        },
    }


@on.create("uni.sh", "v1", "uniservices")
def create_uni_service(spec, name, namespace, logger, **kwargs):
    """Handle creation of UNI service"""
    logger.info(f"Creating UNI service: {name} in namespace {namespace}")

    # Create deployment
    deployment = create_deployment(spec, name, namespace)

    # Create service
    service = create_service(spec, name, namespace)

    # Create ingress if enabled
    if spec.get("ingress", {}).get("enabled", False):
        ingress = create_ingress(spec, name, namespace)

    # Create HPA if autoscaling enabled
    if spec.get("autoscaling", {}).get("enabled", False):
        hpa = create_hpa(spec, name, namespace)

    # Create PVC if persistence enabled
    if spec.get("persistence", {}).get("enabled", False):
        pvc = create_pvc(spec, name, namespace)

    # Create ConfigMap
    configmap = create_configmap(spec, name, namespace)

    # Create ServiceMonitor if monitoring enabled
    if spec.get("monitoring", {}).get("enabled", False):
        servicemonitor = create_service_monitor(spec, name, namespace)

    return {"children": [deployment, service, configmap]}


@on.update("uni.sh", "v1", "uniservices")
def update_uni_service(spec, name, namespace, logger, **kwargs):
    """Handle updates to UNI service"""
    logger.info(f"Updating UNI service: {name}")

    # Update deployment
    deployment = create_deployment(spec, name, namespace)

    # Update ConfigMap
    configmap = create_configmap(spec, name, namespace)

    return {"children": [deployment, configmap]}


@on.delete("uni.sh", "v1", "uniservices")
def delete_uni_service(spec, name, namespace, logger, **kwargs):
    """Handle deletion of UNI service"""
    logger.info(f"Deleting UNI service: {name}")
    # Kopf automatically deletes child resources


def create_deployment(spec, name, namespace):
    """Create Kubernetes Deployment"""
    replicas = spec.get("replicas", 3)
    image = spec.get("image", "uni/uni-api:latest")
    resources = spec.get("resources", {})

    deployment = {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            "name": name,
            "namespace": namespace,
            "labels": {"app": name, "managed-by": "uni-operator"},
        },
        "spec": {
            "replicas": replicas,
            "selector": {"matchLabels": {"app": name}},
            "template": {
                "metadata": {"labels": {"app": name}},
                "spec": {
                    "containers": [
                        {
                            "name": "uni-api",
                            "image": image,
                            "ports": [{"containerPort": 8888}],
                            "envFrom": [{"configMapRef": {"name": f"{name}-config"}}],
                            "env": [
                                {
                                    "name": "POD_NAME",
                                    "valueFrom": {
                                        "fieldRef": {"fieldPath": "metadata.name"}
                                    },
                                }
                            ],
                            "resources": resources,
                            "livenessProbe": {
                                "httpGet": {"path": "/health", "port": 8888},
                                "initialDelaySeconds": 30,
                                "periodSeconds": 10,
                            },
                            "readinessProbe": {
                                "httpGet": {"path": "/ready", "port": 8888},
                                "initialDelaySeconds": 5,
                                "periodSeconds": 5,
                            },
                        }
                    ]
                },
            },
        },
    }

    return deployment


def create_service(spec, name, namespace):
    """Create Kubernetes Service"""
    service = {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {"name": name, "namespace": namespace, "labels": {"app": name}},
        "spec": {
            "selector": {"app": name},
            "ports": [{"protocol": "TCP", "port": 80, "targetPort": 8888}],
            "type": "ClusterIP",
        },
    }

    return service


def create_ingress(spec, name, namespace):
    """Create Kubernetes Ingress"""
    ingress_config = spec.get("ingress", {})
    host = ingress_config.get("host", f"{name}.uni.sh")
    tls = ingress_config.get("tls", False)

    ingress = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "Ingress",
        "metadata": {
            "name": name,
            "namespace": namespace,
            "annotations": {
                "nginx.ingress.kubernetes.io/ssl-redirect": str(tls).lower()
            },
        },
        "spec": {
            "rules": [
                {
                    "host": host,
                    "http": {
                        "paths": [
                            {
                                "path": "/",
                                "pathType": "Prefix",
                                "backend": {
                                    "service": {"name": name, "port": {"number": 80}}
                                },
                            }
                        ]
                    },
                }
            ]
        },
    }

    if tls:
        ingress["spec"]["tls"] = [{"hosts": [host], "secretName": f"{name}-tls"}]

    return ingress


def create_hpa(spec, name, namespace):
    """Create HorizontalPodAutoscaler"""
    autoscaling = spec.get("autoscaling", {})

    hpa = {
        "apiVersion": "autoscaling/v2",
        "kind": "HorizontalPodAutoscaler",
        "metadata": {"name": name, "namespace": namespace},
        "spec": {
            "scaleTargetRef": {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "name": name,
            },
            "minReplicas": autoscaling.get("minReplicas", 2),
            "maxReplicas": autoscaling.get("maxReplicas", 10),
            "metrics": [
                {
                    "type": "Resource",
                    "resource": {
                        "name": "cpu",
                        "target": {
                            "type": "Utilization",
                            "averageUtilization": autoscaling.get(
                                "targetCPUUtilization", 70
                            ),
                        },
                    },
                }
            ],
        },
    }

    return hpa


def create_pvc(spec, name, namespace):
    """Create PersistentVolumeClaim"""
    persistence = spec.get("persistence", {})

    pvc = {
        "apiVersion": "v1",
        "kind": "PersistentVolumeClaim",
        "metadata": {"name": f"{name}-data", "namespace": namespace},
        "spec": {
            "accessModes": ["ReadWriteOnce"],
            "resources": {"requests": {"storage": persistence.get("size", "10Gi")}},
        },
    }

    if persistence.get("storageClass"):
        pvc["spec"]["storageClassName"] = persistence["storageClass"]

    return pvc


def create_configmap(spec, name, namespace):
    """Create ConfigMap with configuration"""
    config = spec.get("config", {})

    configmap = {
        "apiVersion": "v1",
        "kind": "ConfigMap",
        "metadata": {"name": f"{name}-config", "namespace": namespace},
        "data": {
            "ENVIRONMENT": "production",
            "LOG_LEVEL": "info",
            **{k: str(v) for k, v in config.items()},
        },
    }

    return configmap


def create_service_monitor(spec, name, namespace):
    """Create Prometheus ServiceMonitor"""
    monitoring = spec.get("monitoring", {})

    if not monitoring.get("serviceMonitor", True):
        return None

    servicemonitor = {
        "apiVersion": "monitoring.coreos.com/v1",
        "kind": "ServiceMonitor",
        "metadata": {"name": name, "namespace": namespace, "labels": {"app": name}},
        "spec": {
            "selector": {"matchLabels": {"app": name}},
            "endpoints": [{"port": "http", "path": "/metrics", "interval": "30s"}],
        },
    }

    return servicemonitor


@daemon("uni.sh", "v1", "uniservices")
def monitor_uni_service(stop, name, namespace, spec, status, logger, **kwargs):
    """Background monitoring of UNI service"""
    import time

    while not stop:
        try:
            # Check health
            # Update status
            # Send metrics
            time.sleep(60)
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
            time.sleep(5)


if __name__ == "__main__":
    # Run operator
    import kopf

    kopf.run()
