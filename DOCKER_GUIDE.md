# 🐳 UNI Docker Guide

Guide complet pour dockeriser et scaler UNI en production.

## 📁 Architecture Docker

```
uni/
├── Dockerfile                    # Image optimisée multi-stage
├── docker-compose.yml           # Développement
├── docker-compose.prod.yml      # Production scalable
├── nginx.conf                   # Load balancer dev
├── nginx.prod.conf             # Load balancer prod
├── .env.example                # Variables d'environnement
├── .dockerignore              # Fichiers exclus du build
└── data/                      # Volume persistant
```

## 🚀 Démarrage Rapide

### 1. Configuration

```bash
# Copier le fichier d'environnement
cp .env.example .env

# Éditer les clés API
nano .env
```

### 2. Mode Développement

```bash
# Build et démarrage
docker-compose up -d

# Vérification
curl http://localhost/health

# Logs en temps réel
docker-compose logs -f uni-api
```

### 3. Mode Production

```bash
# 3 instances par défaut
docker-compose -f docker-compose.prod.yml up -d

# Scale à 5 instances
docker-compose -f docker-compose.prod.yml up -d --scale uni-api=5

# Vérifier le load balancing
curl http://localhost/health
```

## 📊 Commandes Utiles

### Gestion des Conteneurs

```bash
# Démarrer
docker-compose up -d

# Arrêter
docker-compose down

# Redémarrer
docker-compose restart

# Voir les logs
docker-compose logs -f [service]

# Shell dans le conteneur
docker-compose exec uni-api sh

# Stats des ressources
docker-compose stats
```

### Scaling Horizontal

```bash
# Scale dynamique
docker-compose up -d --scale uni-api=5

# Ou avec Docker Swarm
docker swarm init
docker stack deploy -c docker-compose.prod.yml uni
docker service scale uni_uni-api=10
```

### Monitoring

```bash
# Activer monitoring (Prometheus + Grafana)
docker-compose --profile monitoring up -d

# Accès
open http://localhost:9090  # Prometheus
open http://localhost:3000  # Grafana (admin/admin)
```

## 🔧 Configuration Avancée

### Variables d'Environnement

| Variable | Description | Défaut |
|----------|-------------|--------|
| `KIMI_API_KEY` | Clé API Kimi | - |
| `OPENAI_API_KEY` | Clé API OpenAI | - |
| `ANTHROPIC_API_KEY` | Clé API Anthropic | - |
| `PORT` | Port d'écoute | 8000 |
| `WORKERS` | Workers Uvicorn | 4 |
| `DATABASE_URL` | URL de la BDD | sqlite:///app/data/uni.db |
| `REDIS_URL` | URL Redis | redis://redis:6379/0 |

### Volumes

```yaml
volumes:
  - ./data:/app/data        # Persistance SQLite
  - ./src:/app/src          # Hot reload (dev uniquement)
```

### Networks

```yaml
networks:
  uni-network:              # Réseau isolé
    driver: bridge
```

## 🏗️ Build Personnalisé

### Build Multi-Stage

```bash
# Build optimisé
docker build -t uni-api:latest .

# Tag version
docker build -t uni-api:v0.2.0 .

# Push registry
docker tag uni-api:latest your-registry/uni-api:v0.2.0
docker push your-registry/uni-api:v0.2.0
```

### Optimisation Image

```dockerfile
# Étape 1: Builder
FROM python:3.11-slim as builder
# ... compile dependencies

# Étape 2: Runtime minimal
FROM python:3.11-slim
COPY --from=builder ...
# Image finale: ~150MB vs ~1GB
```

## 📈 Scaling Strategies

### 1. Vertical Scaling (Plus de ressources)

```yaml
services:
  uni-api:
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 1G
```

### 2. Horizontal Scaling (Plus d'instances)

```bash
# Docker Compose
docker-compose up -d --scale uni-api=5

# Docker Swarm
docker stack deploy -c docker-compose.prod.yml uni
docker service scale uni_uni-api=10

# Kubernetes
kubectl scale deployment uni-api --replicas=20
```

### 3. Auto-Scaling (Kubernetes)

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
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
        averageUtilization: 70
```

## 🔒 Sécurité

### Production Checklist

- [ ] Variables sensibles dans Docker Secrets
- [ ] HTTPS avec certificats valides
- [ ] Rate limiting activé
- [ ] Network policies
- [ ] Health checks configurés
- [ ] Pas de privilèges root
- [ ] Read-only filesystem où possible

### Docker Secrets

```bash
# Créer un secret
echo "sk-xxx" | docker secret create kimi_api_key -

# Utiliser dans docker-compose
docker-compose -f docker-compose.secrets.yml up -d
```

## 🌐 Déploiement Cloud

### AWS ECS

```bash
# Enregistrer task definition
aws ecs register-task-definition --cli-input-json file://ecs-task.json

# Créer service
aws ecs create-service \
  --cluster uni-cluster \
  --service-name uni-api \
  --task-definition uni-api:1 \
  --desired-count 3

# Auto-scaling
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --resource-id service/uni-cluster/uni-api \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 3 \
  --max-capacity 20
```

### Railway/Render (Simple)

```bash
# Railway
railway login
railway init
railway up

# Render
# 1. Connecter repo GitHub
# 2. Sélectionner Dockerfile
# 3. Définir variables d'environnement
# 4. Deploy auto sur push
```

## 🐛 Debugging

### Logs

```bash
# Logs d'un service
docker-compose logs uni-api

# Logs temps réel
docker-compose logs -f --tail=100 uni-api

# Logs depuis le début
docker-compose logs --since=0
```

### Shell dans le Conteneur

```bash
# Accès shell
docker-compose exec uni-api sh

# Python interactif
docker-compose exec uni-api python

# Test de connectivité
docker-compose exec uni-api curl redis:6379
```

### Health Check

```bash
# Vérifier santé
docker-compose exec uni-api curl localhost:8888/health

# Stats
docker-compose stats

# Inspect
docker-compose ps
```

## 📊 Performance Tuning

### Optimisation Workers

```bash
# Règle: 2-4 workers par CPU
# CPU 4 cores → 8-16 workers
WORKERS=8

# Docker Compose
services:
  uni-api:
    environment:
      - WORKERS=8
    deploy:
      resources:
        limits:
          cpus: '4'
```

### Caching

```bash
# Activer Redis
REDIS_URL=redis://redis:6379/0

# TTL par défaut: 300s
# Hit ratio cible: >80%
```

### Connection Pooling

```python
# Uvicorn utilise déjà pooling
# Ajustable avec:
--limit-concurrency 1000
--backlog 2048
```

## 🔄 CI/CD Pipeline

### GitHub Actions

```yaml
name: Docker Build
on: [push]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Build Docker
        run: docker build -t uni-api:${{ github.sha }} .
      
      - name: Test
        run: docker run uni-api:${{ github.sha }} pytest
      
      - name: Push
        run: |
          docker tag uni-api:${{ github.sha }} your-registry/uni-api:latest
          docker push your-registry/uni-api:latest
```

## 🎯 Commandes Récapitulatives

```bash
# Démarrage rapide
docker-compose up -d

# Production
docker-compose -f docker-compose.prod.yml up -d --scale uni-api=5

# Monitoring
docker-compose --profile monitoring up -d

# Logs
docker-compose logs -f

# Scale
docker-compose up -d --scale uni-api=10

# Stop
docker-compose down

# Cleanup
docker system prune -a
```

## 📞 Support

- Documentation API: http://localhost/docs
- Health Check: http://localhost/health
- Metrics: http://localhost:9090 (Prometheus)
- Dashboard: http://localhost:3000 (Grafana)

---

**Ready to scale! 🚀**
