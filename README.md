# 🚀 Flask + MongoDB on Kubernetes

A production-style deployment of a **Flask REST API** with **MongoDB** on a local **Minikube** Kubernetes cluster. Includes persistent storage, secrets management, horizontal pod autoscaling (HPA), and full DNS-based internal service discovery.

---

## 📁 Project Structure

```
flask-k8s-assignment/
├── flask-app/
│   ├── app.py                  # Flask REST API application
│   ├── requirements.txt        # Python dependencies
│   └── Dockerfile              # Docker image build file
├── k8s/
│   ├── mongo-secret.yaml       # MongoDB credentials (Base64 encoded Secret)
│   ├── mongo-pv-pvc.yaml       # PersistentVolume & PersistentVolumeClaim
│   ├── mongo-statefulset.yaml  # MongoDB StatefulSet (stable identity)
│   ├── mongo-service.yaml      # MongoDB internal service (ClusterIP)
│   ├── flask-deployment.yaml   # Flask app Deployment (2 replicas)
│   ├── flask-service.yaml      # Flask external service (NodePort)
│   └── flask-hpa.yaml          # Horizontal Pod Autoscaler (2–5 pods)
└── README.md
```

---

## 🧰 Prerequisites

Install the following tools before getting started:

| Tool | Purpose | Link |
|------|---------|-------|
| **Docker Desktop** | Build images & run containers | [Download](https://docs.docker.com/get-docker/) |
| **Minikube** | Local Kubernetes cluster | [Download](https://minikube.sigs.k8s.io/docs/start/) |
| **kubectl** | Kubernetes CLI | [Download](https://kubernetes.io/docs/tasks/tools/) |

---

## 🐍 Flask Application

The Flask app exposes three endpoints:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/`      | Returns a welcome message with the current timestamp |
| `GET`  | `/data`  | Retrieves all documents from MongoDB |
| `POST` | `/data`  | Inserts a JSON document into MongoDB |

MongoDB connection is configured via the `MONGO_URI` environment variable:
```
mongodb://admin:password123@mongodb-service:27017/flask_db?authSource=admin
```

---

## 🐳 Part 1: Build & Push Docker Image

### Step 1 — Build the Docker image
```bash
cd flask-app
docker build -t your-dockerhub-username/flask-mongodb-app:latest .
```

### Step 2 — Login to Docker Hub
```bash
docker login
```

### Step 3 — Push image to Docker Hub
```bash
docker push your-dockerhub-username/flask-mongodb-app:latest
```

### Step 4 — Update flask-deployment.yaml
Open `k8s/flask-deployment.yaml` and replace the image field:
```yaml
image: your-dockerhub-username/flask-mongodb-app:latest
```

> **Note:** If using `imagePullPolicy: Never`, build the image inside Minikube's Docker environment instead (see Part 2).

---

## ☸️ Part 2: Deploy on Minikube

### Step 1 — Start Minikube
```bash
minikube start
```

> ⚠️ Make sure **Docker Desktop** is running before this step.

### Step 2 — Enable Metrics Server (required for HPA)
```bash
minikube addons enable metrics-server
```

### Step 3 — (Optional) Build image inside Minikube's Docker
If your `flask-deployment.yaml` uses `imagePullPolicy: Never`:
```bash
# Point your shell to Minikube's Docker daemon
eval $(minikube docker-env)        # Linux/macOS
# OR on Windows PowerShell:
minikube docker-env | Invoke-Expression

# Build inside Minikube
docker build -t kiyhvft/flask-mongodb-app:latest ./flask-app
```

### Step 4 — Apply all Kubernetes manifests **in order**

```bash
# 1. Create Secret first (MongoDB depends on it)
kubectl apply -f k8s/mongo-secret.yaml

# 2. Create PersistentVolume & PersistentVolumeClaim
kubectl apply -f k8s/mongo-pv-pvc.yaml

# 3. Deploy MongoDB StatefulSet
kubectl apply -f k8s/mongo-statefulset.yaml

# 4. Create MongoDB internal ClusterIP service
kubectl apply -f k8s/mongo-service.yaml

# 5. Deploy Flask application
kubectl apply -f k8s/flask-deployment.yaml

# 6. Create Flask external NodePort service
kubectl apply -f k8s/flask-service.yaml

# 7. Set up Horizontal Pod Autoscaler
kubectl apply -f k8s/flask-hpa.yaml
```

### Step 5 — Verify everything is running
```bash
# Check all pods are Running
kubectl get pods

# Check services
kubectl get services

# Check HPA status
kubectl get hpa

# Check PV and PVC are Bound
kubectl get pv,pvc
```

**Expected output:**
```
NAME                              READY   STATUS    RESTARTS   AGE
flask-deployment-xxxx-yyyy        1/1     Running   0          2m
flask-deployment-xxxx-zzzz        1/1     Running   0          2m
mongodb-0                         1/1     Running   0          3m
```

### Step 6 — Access the application
```bash
minikube service flask-service --url
```
This returns a URL like: `http://192.168.49.2:30007`

### Step 7 — Test the API endpoints
```bash
# Save the URL
export APP_URL=$(minikube service flask-service --url)

# Test root endpoint
curl $APP_URL/
# → Welcome to the Flask app! The current time is: 2024-...

# POST data to MongoDB
curl -X POST -H "Content-Type: application/json" \
     -d '{"name":"Varsha","role":"intern"}' \
     $APP_URL/data
# → {"status": "Data inserted"}

# GET all data from MongoDB
curl $APP_URL/data
# → [{"name": "Varsha", "role": "intern"}]
```

---

## 🌐 DNS Resolution in Kubernetes

Kubernetes runs **CoreDNS** as its built-in DNS server. Every Service gets an automatic DNS name:

```
<service-name>.<namespace>.svc.cluster.local
```

**Example for this project:**
```
mongodb-service.default.svc.cluster.local
```

### How Flask connects to MongoDB

```
Flask Pod
   │
   │ 1. Uses hostname: mongodb-service:27017
   ↓
CoreDNS (kube-dns)
   │
   │ 2. Resolves "mongodb-service" → ClusterIP (e.g., 10.96.45.23)
   ↓
MongoDB Service (ClusterIP)
   │
   │ 3. Routes traffic to MongoDB pod
   ↓
MongoDB Pod (mongodb-0)
```

✅ No hardcoded IPs needed — DNS handles everything automatically.

---

## 📊 Resource Requests & Limits

| Setting | Meaning |
|---------|---------|
| **Request** | Minimum resources guaranteed to the pod |
| **Limit** | Maximum resources the pod is allowed to use |

Both Flask and MongoDB pods are configured with:

```yaml
resources:
  requests:
    cpu: "200m"      # 0.2 CPU cores minimum
    memory: "250Mi"  # 250 MB RAM minimum
  limits:
    cpu: "500m"      # 0.5 CPU cores maximum
    memory: "500Mi"  # 500 MB RAM maximum
```

- **Requests** help Kubernetes schedule pods on nodes with sufficient capacity.
- **Limits** prevent a misbehaving pod from starving other pods of resources.

---

## 🏗️ Design Decisions

### Why StatefulSet for MongoDB?
- StatefulSet assigns a **stable, predictable pod name** (`mongodb-0`) that never changes.
- Essential for MongoDB's data consistency and future replication support.
- Deployments give random pod names — not suitable for stateful workloads.

### Why ClusterIP for MongoDB Service?
- MongoDB must **not** be accessible from outside the cluster — ClusterIP is internal only.
- Using NodePort/LoadBalancer would expose the database to the internet (security risk ❌).

### Why NodePort for Flask Service?
- NodePort allows access from your local machine via `minikube ip:port`.
- Simpler than LoadBalancer (requires cloud provider) or Ingress (extra complexity) for local dev.

### Why PersistentVolume for MongoDB?
- Without a PV, **all MongoDB data is lost** when the pod restarts.
- `hostPath` is used here for Minikube (single-node); in production use cloud storage (AWS EBS, GCP PD, Azure Disk).

---

## 📈 Horizontal Pod Autoscaler (HPA)

The HPA automatically scales Flask pods based on CPU usage:

| Setting | Value |
|---------|-------|
| Minimum replicas | 2 |
| Maximum replicas | 5 |
| Scale-up trigger | CPU > 70% |

### Test autoscaling

**Terminal 1 — Watch HPA:**
```bash
kubectl get hpa flask-hpa --watch
```

**Terminal 2 — Generate load:**
```bash
export APP_URL=$(minikube service flask-service --url)
for i in $(seq 1 1000); do curl -s $APP_URL/ & done
wait
```

**Terminal 3 — Watch pods scale:**
```bash
kubectl get pods --watch
```

Expected: pods scale from 2 → up to 5 under load, then back to 2 after cooldown (~5 min).

---

## 💾 MongoDB Data Persistence Test

```bash
# 1. Insert test data
curl -X POST -H "Content-Type: application/json" \
     -d '{"test":"persistence"}' $APP_URL/data

# 2. Simulate a MongoDB pod crash
kubectl delete pod mongodb-0

# 3. Wait for the pod to restart
kubectl get pods --watch

# 4. Verify data survived the restart
curl $APP_URL/data
# → Data is still there! ✅ (Thanks to PersistentVolume)
```

---

## 🐍 Virtual Environment Benefits

Using a Python virtual environment for local development:

1. **Dependency isolation** — each project has its own packages, no version conflicts
2. **Reproducibility** — `requirements.txt` captures exact dependency versions
3. **Clean system** — avoids polluting the global Python installation
4. **Easy cleanup** — just delete the `venv/` folder to start fresh

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r flask-app/requirements.txt
```

---

## 🔧 Troubleshooting

```bash
# View pod logs
kubectl logs <pod-name>

# Describe pod for events and errors
kubectl describe pod <pod-name>

# Check MongoDB secret values
kubectl get secret mongo-secret -o yaml

# Open a shell inside a pod
kubectl exec -it <pod-name> -- /bin/bash

# Verify MONGO_URI is set in Flask pod
kubectl exec -it <flask-pod-name> -- env | grep MONGO

# Check Minikube status
minikube status

# Restart Minikube if stuck
minikube stop && minikube start
```

---

## 📦 Dependencies

**Flask App (`requirements.txt`):**
```
flask
pymongo
```

**Kubernetes Versions:**
- Minikube: v1.38.1+
- Kubernetes: v1.35+
- MongoDB: latest (Docker Hub)
- Python: 3.9-slim (Docker base image)

---

## 👩‍💻 Author

**Varsha Katiyar**  
Flask + Kubernetes Assignment
