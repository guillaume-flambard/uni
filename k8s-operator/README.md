# UNI Kubernetes Operator

Kubernetes operator for managing UNI deployments at scale.

## Features

- **Custom Resource Definition (CRD)** - Define UNI services declaratively
- **Automated Deployment** - Deployments, Services, Ingress
- **Auto-scaling** - Horizontal Pod Autoscaler integration
- **Monitoring** - Prometheus ServiceMonitor support
- **Configuration Management** - ConfigMap and Secret management
- **Persistence** - PVC support for stateful deployments

## Installation

### Prerequisites

- Kubernetes 1.20+
- kubectl configured
- Helm 3.x (optional)

### Install CRD

```bash
kubectl apply -f https://raw.githubusercontent.com/uni/uni/main/k8s-operator/crd.yaml
```

### Install Operator

```bash
# Using kubectl
kubectl apply -f https://raw.githubusercontent.com/uni/uni/main/k8s-operator/operator.yaml

# Using Helm
helm repo add uni https://charts.uni.sh
helm install uni-operator uni/uni-operator
```

## Usage

### Basic UNI Service

```yaml
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: my-uni-service
spec:
  replicas: 3
  image: uni/uni-api:v1.0.0
```

### Production Configuration

```yaml
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: production-uni
  namespace: production
spec:
  replicas: 5
  image: uni/uni-api:v1.0.0
  
  resources:
    requests:
      cpu: "500m"
      memory: "512Mi"
    limits:
      cpu: "2000m"
      memory: "2Gi"
  
  config:
    LOG_LEVEL: info
    ENVIRONMENT: production
    CACHE_ENABLED: "true"
    MAX_WORKERS: "10"
  
  ingress:
    enabled: true
    host: api.uni.sh
    tls: true
  
  autoscaling:
    enabled: true
    minReplicas: 5
    maxReplicas: 50
    targetCPUUtilization: 70
  
  monitoring:
    enabled: true
    serviceMonitor: true
  
  persistence:
    enabled: true
    size: 100Gi
    storageClass: fast-ssd
```

### Development Configuration

```yaml
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: dev-uni
  namespace: development
spec:
  replicas: 1
  image: uni/uni-api:latest
  
  config:
    LOG_LEVEL: debug
    ENVIRONMENT: development
    DEBUG: "true"
  
  resources:
    requests:
      cpu: "100m"
      memory: "256Mi"
  
  ingress:
    enabled: true
    host: dev-api.uni.sh
    tls: false
```

## CRD Specification

### Spec Fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `replicas` | integer | 3 | Number of replicas |
| `image` | string | uni/uni-api:latest | Container image |
| `resources` | object | {} | CPU/memory resources |
| `config` | object | {} | Environment variables |
| `ingress` | object | {enabled: false} | Ingress configuration |
| `autoscaling` | object | {enabled: false} | HPA configuration |
| `monitoring` | object | {enabled: false} | Monitoring setup |
| `persistence` | object | {enabled: false} | PVC configuration |

### Status Fields

| Field | Type | Description |
|-------|------|-------------|
| `phase` | string | Current phase (Pending, Running, Failed) |
| `replicas` | integer | Configured replicas |
| `readyReplicas` | integer | Ready replicas |
| `conditions` | array | Status conditions |
| `lastUpdate` | string | Last update timestamp |

## Advanced Features

### Multi-Region Deployment

```yaml
# us-east deployment
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: uni-us-east
  namespace: production
  labels:
    region: us-east
spec:
  replicas: 5
  config:
    REGION: us-east
    DB_HOST: db-us-east.uni.sh
---
# eu-west deployment
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: uni-eu-west
  namespace: production
  labels:
    region: eu-west
spec:
  replicas: 5
  config:
    REGION: eu-west
    DB_HOST: db-eu-west.uni.sh
```

### Blue-Green Deployment

```yaml
# Blue (current)
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: uni-blue
spec:
  replicas: 5
  image: uni/uni-api:v1.0.0
  config:
    VERSION: blue
---
# Green (new)
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: uni-green
spec:
  replicas: 5
  image: uni/uni-api:v1.1.0
  config:
    VERSION: green
```

### Canary Deployment

```yaml
apiVersion: uni.sh/v1
kind: UNIService
metadata:
  name: uni-canary
spec:
  replicas: 6  # 5 stable + 1 canary
  image: uni/uni-api:v1.1.0-canary
  config:
    CANARY: "true"
```

## Monitoring

### Prometheus Metrics

The operator exposes metrics:

```
# Operator metrics
uni_operator_managed_services_total
cuni_operator_reconcile_duration_seconds
cuni_operator_errors_total

# Service metrics
uni_service_replicas{service="my-uni"}
cuni_service_ready_replicas{service="my-uni"}
```

### Grafana Dashboard

Import the dashboard:

```bash
kubectl apply -f https://raw.githubusercontent.com/uni/uni/main/k8s-operator/grafana-dashboard.yaml
```

## Troubleshooting

### Check Operator Logs

```bash
kubectl logs -n uni-operator -l app=uni-operator
```

### Check Service Status

```bash
kubectl describe uniservice my-uni-service
```

### Common Issues

**Pod not starting:**
```bash
kubectl get pods -l app=my-uni-service
kubectl describe pod <pod-name>
kubectl logs <pod-name>
```

**HPA not scaling:**
```bash
kubectl describe hpa my-uni-service
kubectl top pods -l app=my-uni-service
```

**Ingress not working:**
```bash
kubectl describe ingress my-uni-service
kubectl get events --field-selector involvedObject.name=my-uni-service
```

## Uninstallation

```bash
# Delete all UNI services
kubectl delete uniservices --all --all-namespaces

# Delete operator
kubectl delete -f https://raw.githubusercontent.com/uni/uni/main/k8s-operator/operator.yaml

# Delete CRD
kubectl delete -f https://raw.githubusercontent.com/uni/uni/main/k8s-operator/crd.yaml
```

## Contributing

See [CONTRIBUTING.md](../CONTRIBUTING.md)

## License

MIT License - see [LICENSE](../LICENSE)
