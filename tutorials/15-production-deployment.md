# Tutorial 15: Production Deployment

Deploy UNI in production environments with confidence.

## Docker Deployment

### Production Dockerfile

```dockerfile
# Dockerfile.production
FROM python:3.11-slim as builder

# Build dependencies
WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim

# Security: Run as non-root
RUN groupadd -r uni && useradd -r -g uni uni

# Copy dependencies
COPY --from=builder /root/.local /home/uni/.local
ENV PATH=/home/uni/.local/bin:$PATH

# Copy application
WORKDIR /app
COPY --chown=uni:uni . .

# Switch to non-root user
USER uni

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8888/health')"

# Expose port
EXPOSE 8888

# Run with gunicorn for production
CMD ["gunicorn", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "uni.server:app", "--bind", "0.0.0.0:8888"]
```

### Build and Push

```bash
# Build production image
docker build -f Dockerfile.production -t uni/uni-api:v1.0.0 .

# Tag for registry
docker tag uni/uni-api:v1.0.0 registry.example.com/uni/uni-api:v1.0.0

# Push to registry
docker push registry.example.com/uni/uni-api:v1.0.0
```

## Kubernetes Deployment

### Deployment Configuration

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: uni-api
  labels:
    app: uni-api
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: uni-api
  template:
    metadata:
      labels:
        app: uni-api
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
      - name: uni-api
        image: uni/uni-api:v1.0.0
        ports:
        - containerPort: 8888
          protocol: TCP
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: uni-secrets
              key: openai-api-key
        - name: LOG_LEVEL
          value: "info"
        - name: ENVIRONMENT
          value: "production"
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8888
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8888
          initialDelaySeconds: 5
          periodSeconds: 5
        volumeMounts:
        - name: uni-config
          mountPath: /app/config
          readOnly: true
      volumes:
      - name: uni-config
        configMap:
          name: uni-config
```

### Service Configuration

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: uni-api
spec:
  selector:
    app: uni-api
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8888
  type: ClusterIP
```

### Ingress Configuration

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: uni-api
  annotations:
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    cert-manager.io/cluster-issuer: "letsencrypt"
spec:
  tls:
  - hosts:
    - api.uni.sh
    secretName: uni-api-tls
  rules:
  - host: api.uni.sh
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: uni-api
            port:
              number: 80
```

### Horizontal Pod Autoscaler

```yaml
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: uni-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: uni-api
  minReplicas: 3
  maxReplicas: 50
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  - type: Pods
    pods:
      metric:
        name: http_requests_per_second
      target:
        type: AverageValue
        averageValue: "1000"
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 100
        periodSeconds: 15
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
```

## Database Setup

### PostgreSQL

```yaml
# docker-compose.db.yaml
version: '3.8'
services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: uni_production
      POSTGRES_USER: uni
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U uni"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"

volumes:
  postgres_data:
  redis_data:
```

### Connection Pooling (PgBouncer)

```yaml
# pgbouncer/pgbouncer.ini
[databases]
uni_production = host=postgres port=5432 dbname=uni_production

[pgbouncer]
listen_port = 6432
listen_addr = 0.0.0.0
auth_type = md5
auth_file = /etc/pgbouncer/userlist.txt
max_client_conn = 10000
default_pool_size = 25
min_pool_size = 10
reserve_pool_size = 5
reserve_pool_timeout = 3
max_db_connections = 100
max_user_connections = 100
server_idle_timeout = 600
server_lifetime = 3600
```

## Monitoring Stack

### Prometheus & Grafana

```yaml
# docker-compose.monitoring.yaml
version: '3.8'
services:
  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--storage.tsdb.retention.time=30d'
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana:latest
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD}
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./grafana/datasources:/etc/grafana/provisioning/datasources
    ports:
      - "3000:3000"

  loki:
    image: grafana/loki:latest
    ports:
      - "3100:3100"
    volumes:
      - ./loki-config.yml:/etc/loki/local-config.yaml
    command: -config.file=/etc/loki/local-config.yaml

  promtail:
    image: grafana/promtail:latest
    volumes:
      - /var/log:/var/log:ro
      - ./promtail-config.yml:/etc/promtail/config.yml
    command: -config.file=/etc/promtail/config.yml

volumes:
  prometheus_data:
  grafana_data:
```

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'uni-api'
    static_configs:
      - targets: ['uni-api:8888']
    metrics_path: /metrics
    scrape_interval: 10s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

rule_files:
  - /etc/prometheus/rules/*.yml
```

## CI/CD Pipeline

### GitHub Actions

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [ main ]
    tags: [ 'v*' ]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r requirements-dev.txt
    
    - name: Run tests
      run: pytest --cov=uni --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3

  build:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v2
    
    - name: Log in to Container Registry
      uses: docker/login-action@v2
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ github.actor }}
        password: ${{ secrets.GITHUB_TOKEN }}
    
    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v4
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=semver,pattern={{version}}
          type=semver,pattern={{major}}.{{minor}}
    
    - name: Build and push
      uses: docker/build-push-action@v4
      with:
        context: .
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  deploy:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: production
    steps:
    - uses: actions/checkout@v3
    
    - name: Configure kubectl
      uses: azure/setup-kubectl@v3
    
    - name: Deploy to Kubernetes
      run: |
        echo "${{ secrets.KUBECONFIG }}" | base64 -d > kubeconfig
        export KUBECONFIG=kubeconfig
        kubectl set image deployment/uni-api uni-api=${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:${{ github.sha }}
        kubectl rollout status deployment/uni-api
```

## Secrets Management

### Kubernetes Secrets

```bash
# Create secrets
kubectl create secret generic uni-secrets \
  --from-literal=openai-api-key=sk-xxx \
  --from-literal=db-password=secret123 \
  --from-literal=redis-password=secret456

# Create TLS secret
kubectl create secret tls uni-api-tls \
  --cert=cert.pem \
  --key=key.pem
```

### HashiCorp Vault

```python
# config/vault.py
import hvac

class VaultClient:
    """HashiCorp Vault integration"""
    
    def __init__(self, url, token):
        self.client = hvac.Client(url=url, token=token)
    
    def get_secret(self, path):
        """Get secret from Vault"""
        response = self.client.secrets.kv.v2.read_secret_version(
            path=path
        )
        return response['data']['data']
    
    def get_database_creds(self, role):
        """Get dynamic database credentials"""
        response = self.client.secrets.database.generate_credentials(
            name=role
        )
        return {
            'username': response['data']['username'],
            'password': response['data']['password']
        }

# Usage
vault = VaultClient(
    url="https://vault.uni.sh",
    token=os.getenv("VAULT_TOKEN")
)

secrets = vault.get_secret("uni/production")
```

## Backup and Disaster Recovery

### Automated Backups

```bash
#!/bin/bash
# backup.sh

set -e

BACKUP_DIR="/backups/$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR

# Database backup
echo "Backing up PostgreSQL..."
pg_dump -h postgres -U uni uni_production > $BACKUP_DIR/database.sql

# Configuration backup
echo "Backing up configurations..."
kubectl get configmap uni-config -o yaml > $BACKUP_DIR/configmap.yaml
kubectl get secret uni-secrets -o yaml > $BACKUP_DIR/secrets.yaml

# Compress
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR

# Upload to S3
aws s3 cp $BACKUP_DIR.tar.gz s3://uni-backups/

# Cleanup old backups (keep 30 days)
aws s3 ls s3://uni-backups/ | awk '$1 < "'$(date -d "30 days ago" +%Y-%m-%d)'" {print $4}' | xargs -I {} aws s3 rm s3://uni-backups/{}

echo "Backup complete: $BACKUP_DIR.tar.gz"
```

### Disaster Recovery Runbook

```markdown
# Disaster Recovery Runbook

## Database Failure

1. **Identify failure**
   ```bash
   kubectl get pods -l app=postgres
   kubectl logs postgres-xxx
   ```

2. **Restore from backup**
   ```bash
   # Download latest backup
   aws s3 cp s3://uni-backups/latest.tar.gz .
   
   # Restore
   tar -xzf latest.tar.gz
   psql -h postgres -U uni uni_production < database.sql
   ```

3. **Verify restoration**
   ```bash
   psql -h postgres -U uni -c "SELECT COUNT(*) FROM documents;"
   ```

## Complete Cluster Failure

1. **Provision new cluster**
   ```bash
   # Use infrastructure as code
   terraform apply
   ```

2. **Restore all services**
   ```bash
   kubectl apply -f k8s/
   ```

3. **Verify health**
   ```bash
   kubectl get pods
   curl https://api.uni.sh/health
   ```
```

## Security Hardening

### Network Policies

```yaml
# k8s/network-policy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: uni-api-network-policy
spec:
  podSelector:
    matchLabels:
      app: uni-api
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8888
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    ports:
    - protocol: TCP
      port: 5432
  - to:
    - podSelector:
        matchLabels:
          app: redis
    ports:
    - protocol: TCP
      port: 6379
```

### Pod Security Policy

```yaml
# k8s/psp.yaml
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: uni-api-psp
spec:
  privileged: false
  allowPrivilegeEscalation: false
  requiredDropCapabilities:
    - ALL
  volumes:
    - 'configMap'
    - 'emptyDir'
    - 'projected'
    - 'secret'
  runAsUser:
    rule: 'MustRunAsNonRoot'
  seLinux:
    rule: 'RunAsAny'
  fsGroup:
    rule: 'RunAsAny'
```

## Next Steps

- Study [Security Deep Dive](16-security-deep-dive.md)
- Learn [Performance at Scale](17-performance-scale.md)
- Review [Testing Strategies](18-testing-strategies.md)

---

*Previous: [Advanced Patterns](14-advanced-patterns.md) | Next: [Security Deep Dive](16-security-deep-dive.md)*
