"""
Enterprise-Scale Synthetic Data Generator
59 services, 8 layers, 3 months, logs/telemetry/incidents/deployments/changes
"""
import json, random
from datetime import datetime, timedelta

random.seed(42)
DATA_START = datetime(2026, 1, 10)
DATA_END = datetime(2026, 4, 10)
TOTAL_DAYS = (DATA_END - DATA_START).days

SERVICES = {
    "edge-cdn":{"type":"infrastructure","layer":"edge","team":"platform-infra","language":"Nginx/Cloudflare","criticality":"critical","description":"Global CDN and static asset delivery","region":"global","replicas":12},
    "load-balancer-primary":{"type":"infrastructure","layer":"edge","team":"platform-infra","language":"HAProxy","criticality":"critical","description":"Primary L7 load balancer","region":"us-east-1","replicas":4},
    "load-balancer-secondary":{"type":"infrastructure","layer":"edge","team":"platform-infra","language":"HAProxy","criticality":"high","description":"Secondary LB for failover","region":"us-west-2","replicas":4},
    "waf-gateway":{"type":"security","layer":"edge","team":"security","language":"ModSecurity","criticality":"critical","description":"Web Application Firewall","region":"global","replicas":6},
    "api-gateway-v2":{"type":"gateway","layer":"api","team":"platform-core","language":"Java/Spring Cloud Gateway","criticality":"critical","description":"Central API gateway with rate limiting, auth, routing","region":"us-east-1","replicas":8},
    "api-gateway-internal":{"type":"gateway","layer":"api","team":"platform-core","language":"Java/Spring Cloud Gateway","criticality":"high","description":"Internal service-to-service gateway","region":"us-east-1","replicas":4},
    "service-mesh-istio":{"type":"infrastructure","layer":"api","team":"platform-core","language":"Istio/Envoy","criticality":"critical","description":"Service mesh for mTLS, traffic management","region":"us-east-1","replicas":0},
    "graphql-gateway":{"type":"gateway","layer":"api","team":"frontend-platform","language":"Node.js/Apollo","criticality":"high","description":"GraphQL federation gateway","region":"us-east-1","replicas":6},
    "user-service":{"type":"application","layer":"business","team":"identity","language":"Python/FastAPI","criticality":"critical","description":"User registration, auth, profiles, SSO","region":"us-east-1","replicas":6},
    "auth-service":{"type":"application","layer":"business","team":"identity","language":"Go","criticality":"critical","description":"OAuth2/OIDC, JWT, MFA","region":"us-east-1","replicas":8},
    "session-service":{"type":"application","layer":"business","team":"identity","language":"Go","criticality":"high","description":"Distributed session management","region":"us-east-1","replicas":4},
    "order-service":{"type":"application","layer":"business","team":"commerce","language":"Java/Spring Boot","criticality":"critical","description":"Order lifecycle, cart, checkout","region":"us-east-1","replicas":10},
    "payment-service":{"type":"application","layer":"business","team":"fintech","language":"Go","criticality":"critical","description":"Payment processing, refunds, PCI-DSS","region":"us-east-1","replicas":8},
    "payment-gateway-adapter":{"type":"application","layer":"business","team":"fintech","language":"Go","criticality":"critical","description":"Stripe/PayPal/Razorpay adapter","region":"us-east-1","replicas":6},
    "inventory-service":{"type":"application","layer":"business","team":"supply-chain","language":"Python/Django","criticality":"high","description":"Inventory tracking, warehouse sync","region":"us-east-1","replicas":6},
    "catalog-service":{"type":"application","layer":"business","team":"product","language":"Java/Spring Boot","criticality":"high","description":"Product catalog, categories, pricing","region":"us-east-1","replicas":6},
    "pricing-service":{"type":"application","layer":"business","team":"commerce","language":"Python/FastAPI","criticality":"high","description":"Dynamic pricing, discounts, coupons","region":"us-east-1","replicas":4},
    "search-service":{"type":"application","layer":"business","team":"discovery","language":"Python/FastAPI","criticality":"high","description":"Full-text search, autocomplete","region":"us-east-1","replicas":6},
    "recommendation-service":{"type":"application","layer":"business","team":"ml-platform","language":"Python/FastAPI","criticality":"medium","description":"ML product recommendations","region":"us-east-1","replicas":4},
    "notification-service":{"type":"application","layer":"business","team":"engagement","language":"Node.js/Express","criticality":"medium","description":"Email/SMS/Push notifications","region":"us-east-1","replicas":4},
    "email-renderer":{"type":"application","layer":"business","team":"engagement","language":"Node.js","criticality":"low","description":"Email template rendering","region":"us-east-1","replicas":2},
    "shipping-service":{"type":"application","layer":"business","team":"logistics","language":"Java/Spring Boot","criticality":"high","description":"Shipping rates, carrier integration","region":"us-east-1","replicas":4},
    "returns-service":{"type":"application","layer":"business","team":"commerce","language":"Java/Spring Boot","criticality":"medium","description":"Return/refund workflow, RMA","region":"us-east-1","replicas":3},
    "loyalty-service":{"type":"application","layer":"business","team":"engagement","language":"Python/FastAPI","criticality":"medium","description":"Loyalty points, rewards, tiers","region":"us-east-1","replicas":3},
    "review-service":{"type":"application","layer":"business","team":"product","language":"Node.js/Express","criticality":"low","description":"Product reviews, ratings","region":"us-east-1","replicas":2},
    "cms-service":{"type":"application","layer":"business","team":"frontend-platform","language":"Node.js/Strapi","criticality":"medium","description":"Content management","region":"us-east-1","replicas":2},
    "fraud-detection-service":{"type":"application","layer":"business","team":"security","language":"Python/FastAPI","criticality":"critical","description":"Real-time fraud scoring, ML models","region":"us-east-1","replicas":6},
    "audit-service":{"type":"application","layer":"business","team":"compliance","language":"Java/Spring Boot","criticality":"high","description":"Audit trail, compliance reporting","region":"us-east-1","replicas":3},
    "report-service":{"type":"application","layer":"business","team":"data","language":"Python/FastAPI","criticality":"low","description":"Business reporting","region":"us-east-1","replicas":2},
    "file-upload-service":{"type":"application","layer":"business","team":"platform-core","language":"Go","criticality":"medium","description":"File upload, image processing, S3","region":"us-east-1","replicas":3},
    "kafka-cluster":{"type":"middleware","layer":"messaging","team":"platform-data","language":"Apache Kafka","criticality":"critical","description":"Event streaming - 12 brokers, 500+ topics","region":"us-east-1","replicas":12},
    "rabbitmq-cluster":{"type":"middleware","layer":"messaging","team":"platform-data","language":"RabbitMQ","criticality":"high","description":"Task queue for async jobs","region":"us-east-1","replicas":5},
    "redis-cache-primary":{"type":"middleware","layer":"caching","team":"platform-data","language":"Redis Cluster","criticality":"critical","description":"Primary distributed cache","region":"us-east-1","replicas":6},
    "redis-cache-replica":{"type":"middleware","layer":"caching","team":"platform-data","language":"Redis","criticality":"high","description":"Read replica cache","region":"us-west-2","replicas":3},
    "elasticsearch-cluster":{"type":"middleware","layer":"search","team":"platform-data","language":"Elasticsearch 8.x","criticality":"high","description":"Search index - 15 nodes","region":"us-east-1","replicas":15},
    "celery-workers":{"type":"middleware","layer":"processing","team":"platform-core","language":"Python/Celery","criticality":"medium","description":"Background task workers","region":"us-east-1","replicas":20},
    "postgres-primary":{"type":"database","layer":"data","team":"platform-data","language":"PostgreSQL 16","criticality":"critical","description":"Primary OLTP database (3 TB)","region":"us-east-1","replicas":1},
    "postgres-replica-1":{"type":"database","layer":"data","team":"platform-data","language":"PostgreSQL 16","criticality":"high","description":"Read replica for reporting","region":"us-east-1","replicas":1},
    "postgres-replica-2":{"type":"database","layer":"data","team":"platform-data","language":"PostgreSQL 16","criticality":"high","description":"Read replica for search","region":"us-west-2","replicas":1},
    "mongodb-cluster":{"type":"database","layer":"data","team":"platform-data","language":"MongoDB 7.0","criticality":"high","description":"Document store - catalog (sharded)","region":"us-east-1","replicas":9},
    "dynamodb-sessions":{"type":"database","layer":"data","team":"platform-data","language":"AWS DynamoDB","criticality":"high","description":"Session store, distributed locks","region":"us-east-1","replicas":0},
    "s3-storage":{"type":"storage","layer":"data","team":"platform-infra","language":"AWS S3","criticality":"high","description":"Object storage (50 TB)","region":"us-east-1","replicas":0},
    "data-warehouse":{"type":"database","layer":"data","team":"data-engineering","language":"Snowflake","criticality":"medium","description":"Analytics data warehouse","region":"us-east-1","replicas":0},
    "kubernetes-cluster":{"type":"infrastructure","layer":"platform","team":"platform-infra","language":"Kubernetes 1.29","criticality":"critical","description":"Primary K8s - 80 nodes, 500+ pods","region":"us-east-1","replicas":80},
    "vault-secrets":{"type":"security","layer":"platform","team":"security","language":"HashiCorp Vault","criticality":"critical","description":"Secret management","region":"us-east-1","replicas":5},
    "consul-discovery":{"type":"infrastructure","layer":"platform","team":"platform-core","language":"HashiCorp Consul","criticality":"high","description":"Service discovery","region":"us-east-1","replicas":5},
    "config-server":{"type":"infrastructure","layer":"platform","team":"platform-core","language":"Spring Cloud Config","criticality":"high","description":"Centralized configuration","region":"us-east-1","replicas":3},
    "ci-cd-pipeline":{"type":"infrastructure","layer":"platform","team":"devops","language":"Jenkins/ArgoCD","criticality":"medium","description":"CI/CD automation","region":"us-east-1","replicas":5},
    "terraform-controller":{"type":"infrastructure","layer":"platform","team":"devops","language":"Terraform/Atlantis","criticality":"medium","description":"Infrastructure-as-code","region":"us-east-1","replicas":2},
    "dns-service":{"type":"infrastructure","layer":"platform","team":"platform-infra","language":"Route53/CoreDNS","criticality":"critical","description":"DNS resolution","region":"global","replicas":0},
    "prometheus-server":{"type":"observability","layer":"monitoring","team":"sre","language":"Prometheus","criticality":"high","description":"Metrics collection, alerting","region":"us-east-1","replicas":3},
    "grafana-dashboards":{"type":"observability","layer":"monitoring","team":"sre","language":"Grafana","criticality":"medium","description":"Metrics visualization","region":"us-east-1","replicas":2},
    "elk-stack":{"type":"observability","layer":"monitoring","team":"sre","language":"ELK","criticality":"high","description":"Log aggregation","region":"us-east-1","replicas":10},
    "jaeger-tracing":{"type":"observability","layer":"monitoring","team":"sre","language":"Jaeger","criticality":"medium","description":"Distributed tracing","region":"us-east-1","replicas":5},
    "pagerduty-integration":{"type":"observability","layer":"monitoring","team":"sre","language":"PagerDuty API","criticality":"high","description":"Incident alerting","region":"global","replicas":0},
    "statuspage-service":{"type":"observability","layer":"monitoring","team":"sre","language":"Statuspage","criticality":"low","description":"Public status page","region":"global","replicas":0},
    "stripe-integration":{"type":"external","layer":"integration","team":"fintech","language":"API Client","criticality":"critical","description":"Stripe payment integration","region":"external","replicas":0},
    "sendgrid-integration":{"type":"external","layer":"integration","team":"engagement","language":"API Client","criticality":"medium","description":"Email delivery","region":"external","replicas":0},
    "twilio-integration":{"type":"external","layer":"integration","team":"engagement","language":"API Client","criticality":"medium","description":"SMS delivery","region":"external","replicas":0},
}
SERVICE_NAMES = list(SERVICES.keys())

DEPENDENCIES = {
    "edge-cdn":{"direct":["load-balancer-primary","s3-storage"],"indirect":["load-balancer-secondary"],"hidden":["dns-service","prometheus-server"]},
    "load-balancer-primary":{"direct":["api-gateway-v2","graphql-gateway","waf-gateway"],"indirect":["consul-discovery"],"hidden":["elk-stack","config-server"]},
    "load-balancer-secondary":{"direct":["api-gateway-v2","graphql-gateway"],"indirect":["consul-discovery"],"hidden":["dns-service"]},
    "waf-gateway":{"direct":["api-gateway-v2"],"indirect":["elk-stack"],"hidden":["redis-cache-primary","fraud-detection-service"]},
    "api-gateway-v2":{"direct":["user-service","order-service","catalog-service","search-service","auth-service"],"indirect":["redis-cache-primary","consul-discovery","config-server"],"hidden":["elk-stack","jaeger-tracing","session-service"]},
    "api-gateway-internal":{"direct":["payment-service","inventory-service","shipping-service","notification-service"],"indirect":["consul-discovery","vault-secrets"],"hidden":["elk-stack","jaeger-tracing"]},
    "service-mesh-istio":{"direct":["consul-discovery","jaeger-tracing","prometheus-server"],"indirect":["vault-secrets"],"hidden":["elk-stack","config-server"]},
    "graphql-gateway":{"direct":["user-service","catalog-service","order-service","search-service","review-service"],"indirect":["redis-cache-primary","auth-service"],"hidden":["jaeger-tracing","elk-stack"]},
    "user-service":{"direct":["postgres-primary","redis-cache-primary","auth-service"],"indirect":["notification-service","kafka-cluster"],"hidden":["elk-stack","session-service","audit-service"]},
    "auth-service":{"direct":["postgres-primary","redis-cache-primary","vault-secrets"],"indirect":["session-service","dynamodb-sessions"],"hidden":["elk-stack","audit-service","pagerduty-integration"]},
    "session-service":{"direct":["redis-cache-primary","dynamodb-sessions"],"indirect":["auth-service"],"hidden":["elk-stack","prometheus-server"]},
    "order-service":{"direct":["postgres-primary","payment-service","inventory-service","kafka-cluster"],"indirect":["notification-service","user-service","shipping-service","pricing-service"],"hidden":["redis-cache-primary","elk-stack","fraud-detection-service","audit-service","loyalty-service"]},
    "payment-service":{"direct":["postgres-primary","payment-gateway-adapter","kafka-cluster","vault-secrets"],"indirect":["notification-service","fraud-detection-service"],"hidden":["redis-cache-primary","elk-stack","audit-service","pagerduty-integration"]},
    "payment-gateway-adapter":{"direct":["stripe-integration","vault-secrets"],"indirect":["kafka-cluster"],"hidden":["elk-stack","prometheus-server"]},
    "inventory-service":{"direct":["postgres-primary","redis-cache-primary","kafka-cluster"],"indirect":["rabbitmq-cluster","elasticsearch-cluster"],"hidden":["elk-stack","search-service","catalog-service"]},
    "catalog-service":{"direct":["mongodb-cluster","redis-cache-primary","elasticsearch-cluster"],"indirect":["s3-storage","kafka-cluster"],"hidden":["elk-stack","pricing-service","search-service"]},
    "pricing-service":{"direct":["postgres-primary","redis-cache-primary"],"indirect":["catalog-service","kafka-cluster"],"hidden":["elk-stack","recommendation-service"]},
    "search-service":{"direct":["elasticsearch-cluster","redis-cache-replica"],"indirect":["catalog-service","inventory-service"],"hidden":["elk-stack","recommendation-service","kafka-cluster"]},
    "recommendation-service":{"direct":["redis-cache-replica","mongodb-cluster"],"indirect":["kafka-cluster","user-service"],"hidden":["elk-stack","data-warehouse","s3-storage"]},
    "notification-service":{"direct":["rabbitmq-cluster","sendgrid-integration","twilio-integration"],"indirect":["kafka-cluster","email-renderer"],"hidden":["elk-stack","redis-cache-primary"]},
    "email-renderer":{"direct":["s3-storage"],"indirect":[],"hidden":["elk-stack"]},
    "shipping-service":{"direct":["postgres-primary","kafka-cluster"],"indirect":["notification-service","order-service"],"hidden":["elk-stack","redis-cache-primary"]},
    "returns-service":{"direct":["postgres-primary","kafka-cluster"],"indirect":["order-service","payment-service","inventory-service"],"hidden":["elk-stack","notification-service"]},
    "loyalty-service":{"direct":["postgres-primary","redis-cache-primary"],"indirect":["kafka-cluster","user-service"],"hidden":["elk-stack","notification-service"]},
    "review-service":{"direct":["mongodb-cluster","elasticsearch-cluster"],"indirect":["kafka-cluster"],"hidden":["elk-stack","catalog-service"]},
    "cms-service":{"direct":["mongodb-cluster","s3-storage","redis-cache-primary"],"indirect":[],"hidden":["elk-stack","edge-cdn"]},
    "fraud-detection-service":{"direct":["redis-cache-primary","kafka-cluster","postgres-primary"],"indirect":["user-service","payment-service"],"hidden":["elk-stack","data-warehouse","pagerduty-integration"]},
    "audit-service":{"direct":["kafka-cluster","elasticsearch-cluster","s3-storage"],"indirect":["postgres-primary"],"hidden":["elk-stack"]},
    "report-service":{"direct":["postgres-replica-1","data-warehouse","s3-storage"],"indirect":["celery-workers"],"hidden":["elk-stack","redis-cache-primary"]},
    "file-upload-service":{"direct":["s3-storage","redis-cache-primary"],"indirect":["kafka-cluster"],"hidden":["elk-stack","prometheus-server"]},
    "kafka-cluster":{"direct":[],"indirect":["prometheus-server"],"hidden":["elk-stack","consul-discovery"]},
    "rabbitmq-cluster":{"direct":[],"indirect":["prometheus-server"],"hidden":["elk-stack","consul-discovery"]},
    "redis-cache-primary":{"direct":[],"indirect":["prometheus-server"],"hidden":["elk-stack","config-server"]},
    "redis-cache-replica":{"direct":["redis-cache-primary"],"indirect":[],"hidden":["elk-stack"]},
    "elasticsearch-cluster":{"direct":[],"indirect":["prometheus-server"],"hidden":["config-server"]},
    "celery-workers":{"direct":["rabbitmq-cluster","redis-cache-primary"],"indirect":["postgres-primary"],"hidden":["elk-stack"]},
    "postgres-primary":{"direct":[],"indirect":["prometheus-server"],"hidden":["elk-stack","config-server"]},
    "postgres-replica-1":{"direct":["postgres-primary"],"indirect":[],"hidden":["elk-stack"]},
    "postgres-replica-2":{"direct":["postgres-primary"],"indirect":[],"hidden":["elk-stack"]},
    "mongodb-cluster":{"direct":[],"indirect":["prometheus-server"],"hidden":["elk-stack"]},
    "dynamodb-sessions":{"direct":[],"indirect":[],"hidden":["prometheus-server"]},
    "s3-storage":{"direct":[],"indirect":[],"hidden":["prometheus-server"]},
    "data-warehouse":{"direct":["postgres-replica-1","s3-storage"],"indirect":["kafka-cluster"],"hidden":["elk-stack"]},
    "kubernetes-cluster":{"direct":["consul-discovery","vault-secrets","config-server"],"indirect":["prometheus-server","elk-stack"],"hidden":["dns-service"]},
    "vault-secrets":{"direct":["consul-discovery"],"indirect":[],"hidden":["elk-stack","audit-service"]},
    "consul-discovery":{"direct":[],"indirect":[],"hidden":["elk-stack"]},
    "config-server":{"direct":["consul-discovery","vault-secrets"],"indirect":[],"hidden":["elk-stack"]},
    "prometheus-server":{"direct":["grafana-dashboards","pagerduty-integration"],"indirect":[],"hidden":["consul-discovery"]},
    "elk-stack":{"direct":["elasticsearch-cluster"],"indirect":["s3-storage"],"hidden":["kafka-cluster"]},
    "jaeger-tracing":{"direct":["elasticsearch-cluster"],"indirect":[],"hidden":["elk-stack"]},
}

VULNERABILITIES = [
    {"id":"VULN-001","service":"user-service","severity":"critical","type":"security","title":"Unsanitized SQL query in login endpoint","description":"The /api/v2/auth/login passes email into raw SQL.","cve":"CVE-2025-4821","remediation":"Use parameterized queries via SQLAlchemy ORM. Add Pydantic validation."},
    {"id":"VULN-002","service":"payment-gateway-adapter","severity":"critical","type":"security","title":"Hardcoded Stripe API key in source","description":"Production sk_live_*** in config/payment.yaml in Git.","cve":None,"remediation":"Rotate keys. Move to Vault. Add pre-commit hooks."},
    {"id":"VULN-003","service":"auth-service","severity":"critical","type":"security","title":"JWT signing key shared across envs","description":"Same HMAC secret in dev/staging/prod. Dev tokens valid in prod.","cve":None,"remediation":"Unique RSA key pairs per env. Migrate to RS256."},
    {"id":"VULN-004","service":"config-server","severity":"critical","type":"security","title":"Config endpoint without authentication","description":"GET /config/{service}/production returns secrets without auth.","cve":None,"remediation":"Add mTLS. RBAC for config. Encrypt at rest."},
    {"id":"VULN-005","service":"fraud-detection-service","severity":"critical","type":"security","title":"ML endpoint allows arbitrary model loading","description":"/model/load accepts unvalidated path, allowing unsafe deserialization.","cve":"CVE-2025-7892","remediation":"Whitelist paths. SafeTensors format. Signature verification."},
    {"id":"VULN-006","service":"api-gateway-v2","severity":"high","type":"security","title":"Rate limiting bypass via X-Forwarded-For","description":"Rate limiter trusts XFF header without validation.","cve":None,"remediation":"Trusted proxy list. Rightmost non-trusted IP."},
    {"id":"VULN-007","service":"redis-cache-primary","severity":"high","type":"configuration","title":"Redis without AUTH, FLUSHALL enabled","description":"No password. Dangerous commands unrestricted.","cve":None,"remediation":"Enable AUTH. Rename commands. Network policies."},
    {"id":"VULN-008","service":"postgres-primary","severity":"high","type":"performance","title":"Missing indexes on high-traffic patterns","description":"orders, payments lack composite indexes. Full scans 50M+ rows.","cve":None,"remediation":"Add composite indexes on (user_id,created_at), (status,updated_at)."},
    {"id":"VULN-009","service":"elasticsearch-cluster","severity":"high","type":"performance","title":"Unoptimized mappings - excessive heap","description":"Dynamic mapping all fields. 85% heap. 30s GC pauses.","cve":None,"remediation":"Explicit mappings. ILM policy. Circuit breaker settings."},
    {"id":"VULN-010","service":"kubernetes-cluster","severity":"high","type":"security","title":"Pods running as root with hostNetwork","description":"12 pods UID 0 with hostNetwork including payment/auth.","cve":None,"remediation":"PodSecurityStandards. runAsNonRoot. NetworkPolicies."},
    {"id":"VULN-011","service":"vault-secrets","severity":"high","type":"configuration","title":"Vault audit log rotation missing","description":"Audit log 2GB/day. 89% disk. Risk of lockout.","cve":None,"remediation":"Configure rotation. Syslog backend. Disk alerts."},
    {"id":"VULN-012","service":"kafka-cluster","severity":"high","type":"reliability","title":"Consumer lag 2h+ on order-events","description":"2.3M pending. Analytics pipeline stuck.","cve":None,"remediation":"Scale consumers 3 to 8. Batch processing. Lag autoscaling."},
    {"id":"VULN-013","service":"order-service","severity":"medium","type":"performance","title":"N+1 queries in order history","description":"GET /orders N+1 pattern. 100+ orders = 5s+.","cve":None,"remediation":"Eager loading JOINs. Cursor pagination."},
    {"id":"VULN-014","service":"inventory-service","severity":"medium","type":"reliability","title":"Concurrency conflict in stock reservation","description":"No optimistic locking. 12 oversells this month.","cve":None,"remediation":"Version column. SELECT FOR UPDATE. Redis lock."},
    {"id":"VULN-015","service":"notification-service","severity":"medium","type":"reliability","title":"No DLQ for failed notifications","description":"Failed sends silently dropped. 3% failure rate.","cve":None,"remediation":"DLQ on RabbitMQ. Exponential backoff retry."},
    {"id":"VULN-016","service":"search-service","severity":"medium","type":"dependency","title":"Elasticsearch client 2 versions behind","description":"Using 7.17 with ES 8.x. Known memory leak.","cve":None,"remediation":"Upgrade to 8.x. Update query DSL."},
    {"id":"VULN-017","service":"graphql-gateway","severity":"medium","type":"security","title":"GraphQL introspection in production","description":"Full schema exposed. Internal types visible.","cve":None,"remediation":"Disable introspection. Query depth limits."},
    {"id":"VULN-018","service":"celery-workers","severity":"medium","type":"reliability","title":"Memory leak - OOM every 48h","description":"Workers accumulate memory. Results not cleaned.","cve":None,"remediation":"MAX_TASKS_PER_CHILD=1000. Result cleanup."},
    {"id":"VULN-019","service":"review-service","severity":"low","type":"performance","title":"Review images bypass CDN","description":"Images from S3 origin. 200-400ms extra.","cve":None,"remediation":"CloudFront for review images bucket."},
    {"id":"VULN-020","service":"statuspage-service","severity":"low","type":"configuration","title":"Status page not reflecting health","description":"Manual only. Showed OK during 45-min outage.","cve":None,"remediation":"Prometheus alertmanager integration."},
    {"id":"VULN-021","service":"cms-service","severity":"low","type":"security","title":"CMS admin publicly accessible","description":"Strapi /admin public. No MFA or IP whitelist.","cve":None,"remediation":"VPN restrict. MFA. IP whitelist."},
    {"id":"VULN-022","service":"data-warehouse","severity":"medium","type":"compliance","title":"PII not masked in warehouse","description":"Email/phone/address cleartext. GDPR violation.","cve":None,"remediation":"Column masking. Hash PII. Dynamic masking."},
    {"id":"VULN-023","service":"ci-cd-pipeline","severity":"medium","type":"security","title":"Jenkins default admin password","description":"admin/admin123 with prod deploy access.","cve":None,"remediation":"Change creds. SSO/LDAP. RBAC. MFA."},
    {"id":"VULN-024","service":"mongodb-cluster","severity":"high","type":"reliability","title":"Sharding imbalance - shard-2 hotspot","description":"category_id key: 70% queries hit shard-2.","cve":None,"remediation":"Hashed shard key on product_id. Rebalance."},
    {"id":"VULN-025","service":"service-mesh-istio","severity":"high","type":"configuration","title":"mTLS disabled between 8 service pairs","description":"PERMISSIVE for payment/fraud namespaces.","cve":None,"remediation":"STRICT mode. Rotate certs. istioctl analyze."},
]


# ============================================================
# LOG TEMPLATES & GENERATORS
# ============================================================
def _rand_id(prefix="", length=8):
    return f"{prefix}{random.randint(10**(length-1), 10**length-1)}"

def _rand_ip():
    return f"{random.choice([10,172,192])}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"

LOG_TEMPLATES = {
    "edge-cdn":[
        {"level":"INFO","msg":"Cache HIT: {path} ({size}KB) served from {region} edge"},
        {"level":"INFO","msg":"Cache MISS: {path} -> origin load-balancer-primary ({latency}ms)"},
        {"level":"ERROR","msg":"Origin load-balancer-primary unreachable. Stale content (age={age}s)"},
        {"level":"WARN","msg":"Bandwidth spike: {bandwidth} Gbps from {region} (threshold: 10 Gbps)"},
    ],
    "load-balancer-primary":[
        {"level":"INFO","msg":"Routed to api-gateway-v2 pod {pod}: {method} {path} -> {status_code} ({latency}ms)"},
        {"level":"WARN","msg":"Backend api-gateway-v2 pod {pod} health check failed ({attempt}/3)"},
        {"level":"ERROR","msg":"All backends unhealthy. 503 for {method} {path}"},
    ],
    "waf-gateway":[
        {"level":"INFO","msg":"Allowed: {method} {path} from {ip} (score={score}/100)"},
        {"level":"WARN","msg":"Blocked: {method} {path} from {ip} rule={waf_rule}"},
        {"level":"WARN","msg":"Rate limit: IP {ip} {req_count} req/60s (limit: {rate_limit})"},
    ],
    "api-gateway-v2":[
        {"level":"INFO","msg":"Routed {method} {path} -> {target} ({latency}ms, {status_code}) trace={trace_id}"},
        {"level":"WARN","msg":"Latency: {target} {latency}ms (SLA: 500ms) trace={trace_id}"},
        {"level":"ERROR","msg":"Circuit breaker OPEN for {target}: {error_count} failures/60s"},
        {"level":"ERROR","msg":"Upstream {target} timeout {latency}ms. Retry {retry_count}/3"},
        {"level":"WARN","msg":"Auth expired user={user_id}. Redirect auth-service. session-service check"},
    ],
    "graphql-gateway":[
        {"level":"INFO","msg":"Query: {operation} ({num_resolvers} resolvers, {latency}ms) user={user_id}"},
        {"level":"WARN","msg":"Depth exceeded: {operation} depth={depth} (max: 10). Rejected."},
        {"level":"ERROR","msg":"Resolver error in {target}: {error_msg}. Partial response."},
    ],
    "user-service":[
        {"level":"INFO","msg":"Login: user={user_id} ip={ip} auth-service token issued"},
        {"level":"INFO","msg":"Profile update: user={user_id} cache invalidated redis-cache-primary"},
        {"level":"WARN","msg":"Failed login #{attempt} user={user_id} ip={ip}"},
        {"level":"ERROR","msg":"postgres-primary pool exhausted: {active_conns}/{max_conns}"},
        {"level":"INFO","msg":"Registered: user={user_id} event -> kafka-cluster topic=user-events"},
        {"level":"WARN","msg":"Cache MISS redis-cache-primary user:{user_id} fallback postgres-primary ({latency}ms)"},
    ],
    "auth-service":[
        {"level":"INFO","msg":"JWT issued: user={user_id} ttl={ttl}s alg=RS256 aud=api-gateway-v2"},
        {"level":"WARN","msg":"Invalid token: signature mismatch ip={ip}"},
        {"level":"ERROR","msg":"vault-secrets unreachable: signing key fetch failed. Cached key (age={cache_age}s)"},
        {"level":"ERROR","msg":"OIDC callback failed: state mismatch from {ip}"},
    ],
    "order-service":[
        {"level":"INFO","msg":"Order created: order={order_id} user={user_id} items={item_count} ${amount}"},
        {"level":"INFO","msg":"Payment dispatched to payment-service: order={order_id} ${amount}"},
        {"level":"INFO","msg":"Inventory check inventory-service: order={order_id}"},
        {"level":"ERROR","msg":"inventory-service 503 order={order_id}. Retry {retry_count}/3"},
        {"level":"WARN","msg":"Slow: /orders?user={user_id} {latency}ms ({query_count} queries postgres-primary)"},
        {"level":"INFO","msg":"Event -> kafka-cluster: order.{event_type} order={order_id}"},
        {"level":"WARN","msg":"fraud-detection-service flagged order={order_id} score={score}/100"},
    ],
    "payment-service":[
        {"level":"INFO","msg":"Payment OK: txn={txn_id} ${amount} {provider} via payment-gateway-adapter"},
        {"level":"ERROR","msg":"Payment failed: txn={txn_id} {error_msg} {provider}. Retry {retry_count}/3"},
        {"level":"WARN","msg":"Gateway latency: {provider} {latency}ms via payment-gateway-adapter"},
        {"level":"INFO","msg":"Refund: txn={txn_id} ${amount} reason={reason} -> kafka-cluster"},
        {"level":"ERROR","msg":"vault-secrets: key fetch failed. Using cached (elevated risk)"},
    ],
    "inventory-service":[
        {"level":"INFO","msg":"Stock: product={product_id} delta={qty_delta} new={qty} wh={warehouse}"},
        {"level":"ERROR","msg":"Lock conflict: product={product_id} v={version}/actual={actual_version} postgres-primary"},
        {"level":"WARN","msg":"Low stock: product={product_id} qty={qty} -> kafka-cluster"},
        {"level":"INFO","msg":"Cache invalidated redis-cache-primary inventory:{product_id}. search-service reindex"},
    ],
    "catalog-service":[
        {"level":"INFO","msg":"Indexed: product={product_id} on elasticsearch-cluster"},
        {"level":"INFO","msg":"Cache SET redis-cache-primary catalog:{product_id} ttl={ttl}s"},
        {"level":"WARN","msg":"mongodb-cluster slow: find(category={category}) {latency}ms"},
        {"level":"ERROR","msg":"elasticsearch-cluster write failed: circuit_breaker_tripped"},
    ],
    "search-service":[
        {"level":"INFO","msg":"Search: q={search_query} results={result_count} ({latency}ms) elasticsearch-cluster"},
        {"level":"WARN","msg":"elasticsearch-cluster timeout: q={search_query}. redis-cache-replica stale"},
        {"level":"ERROR","msg":"elasticsearch-cluster refused. Failover redis-cache-replica"},
    ],
    "notification-service":[
        {"level":"INFO","msg":"Email: user={user_id} template={template} sendgrid-integration ({latency}ms)"},
        {"level":"ERROR","msg":"sendgrid-integration error: {error_msg}. Queued rabbitmq-cluster"},
        {"level":"WARN","msg":"rabbitmq-cluster queue: notifications {queue_depth} pending"},
        {"level":"ERROR","msg":"Dropped: user={user_id} {notif_type} max_retries. No DLQ."},
    ],
    "fraud-detection-service":[
        {"level":"INFO","msg":"Check: txn={txn_id} user={user_id} score={score}/100 verdict={verdict}"},
        {"level":"WARN","msg":"High-risk: txn={txn_id} ${amount} score={score}/100. Held."},
        {"level":"ERROR","msg":"ML model error: {model_version} timeout {latency}ms. Rules-only fallback."},
    ],
    "kafka-cluster":[
        {"level":"WARN","msg":"Consumer lag: group={consumer_group} topic={topic} lag={lag_count} ({lag_time}s)"},
        {"level":"ERROR","msg":"Broker {broker_id} unreachable: election for {partition_count} partitions"},
        {"level":"WARN","msg":"Disk: broker {broker_id} at {disk_pct}%"},
    ],
    "redis-cache-primary":[
        {"level":"INFO","msg":"SET: key={cache_key} ttl={ttl}s client={client_service}"},
        {"level":"WARN","msg":"Memory: {mem_pct}% eviction active"},
        {"level":"ERROR","msg":"Max clients ({max_clients}). Rejecting {client_service}"},
    ],
    "elasticsearch-cluster":[
        {"level":"WARN","msg":"Circuit breaker: {breaker_type} {usage_pct}%. Rejecting."},
        {"level":"ERROR","msg":"Shard alloc failed: idx={index} disk_watermark ({disk_pct}%)"},
        {"level":"WARN","msg":"GC: {gc_type} {gc_time}ms (heap: {heap_pct}%)"},
    ],
    "postgres-primary":[
        {"level":"INFO","msg":"Query: {query_type} {table} {rows} rows ({latency}ms) client={client_service}"},
        {"level":"WARN","msg":"Slow: {query_type} {table} {latency}ms client={client_service}"},
        {"level":"ERROR","msg":"Pool: {active_conns}/{max_conns}. {waiting} waiting. Client: {client_service}"},
        {"level":"WARN","msg":"Full scan: {table} no index on {column}. Rows: {rows}"},
        {"level":"ERROR","msg":"Deadlock: {table} client={client_service}"},
    ],
    "mongodb-cluster":[
        {"level":"WARN","msg":"Slow: {op_type}({collection}) {latency}ms no index {filter_field}"},
        {"level":"ERROR","msg":"Shard {shard} election. Writes paused {pause}ms"},
        {"level":"WARN","msg":"Imbalance: shard-2 {chunk_pct}%. Balancer running."},
    ],
    "kubernetes-cluster":[
        {"level":"WARN","msg":"Pod restart: {pod_name} count={restart_count} exit={exit_code}"},
        {"level":"ERROR","msg":"Node {node} NotReady {age}min. {pod_count} pods affected"},
        {"level":"ERROR","msg":"OOM-Terminated: {pod_name} used {mem_used}Mi (limit: {mem_limit}Mi)"},
        {"level":"INFO","msg":"HPA scaled: {deployment} {old_replicas}->{new_replicas} (cpu: {cpu_pct}%)"},
    ],
    "vault-secrets":[
        {"level":"INFO","msg":"Secret read: {secret_path} by {client_service}"},
        {"level":"ERROR","msg":"Vault node sealed. Unseal keys required."},
    ],
    "prometheus-server":[
        {"level":"WARN","msg":"Alert firing: {alert_name} severity={severity} for {target}"},
        {"level":"ERROR","msg":"Scrape failed: {target} connection_refused"},
    ],
    "elk-stack":[
        {"level":"WARN","msg":"Rate spike: {index} {rate}/s (normal: {normal_rate}/s)"},
        {"level":"ERROR","msg":"Pipeline stalled: elasticsearch-cluster slow ({latency}ms)"},
    ],
    "celery-workers":[
        {"level":"INFO","msg":"Task: {task_name} {latency}ms SUCCESS"},
        {"level":"ERROR","msg":"Failed: {task_name} {error_msg} retry {retry_count}/3"},
        {"level":"WARN","msg":"Memory: pid={pid} rss={mem_mb}MB (limit: 512MB)"},
    ],
    "rabbitmq-cluster":[
        {"level":"WARN","msg":"Queue critical: {queue_name} {queue_depth} pending"},
        {"level":"ERROR","msg":"Consumer crashed: {consumer_service} on {queue_name}. {unacked} unacked"},
    ],
    "audit-service":[
        {"level":"INFO","msg":"Audit: {user_id} {action} {resource} -> elasticsearch-cluster"},
        {"level":"ERROR","msg":"Write failed: elasticsearch-cluster {status_code}. Buffered {buffer_size}"},
    ],
    "shipping-service":[
        {"level":"INFO","msg":"Shipment: tracking={tracking_id} carrier={carrier} -> kafka-cluster"},
        {"level":"ERROR","msg":"Carrier {carrier} timeout {latency}ms. Retry {retry_count}/3"},
    ],
    "consul-discovery":[
        {"level":"WARN","msg":"Health failing: {target} check={check_type}"},
        {"level":"ERROR","msg":"Deregistered: {target} reason=critical_health"},
    ],
}

def _get_replacements(service_name):
    deps = DEPENDENCIES.get(service_name, {})
    targets = deps.get("direct", []) + deps.get("indirect", [])
    if not targets: targets = [s for s in SERVICE_NAMES if s != service_name][:5]
    t = random.choice(targets) if targets else "unknown"
    return {
        "{target}":t,"{method}":random.choice(["GET","GET","POST","PUT","DELETE"]),
        "{path}":random.choice(["/api/v2/users","/api/v2/orders","/api/v2/products","/api/v2/search","/api/v2/payments","/api/v2/cart"]),
        "{status_code}":str(random.choices([200,201,400,404,429,500,503],weights=[40,10,8,8,5,5,4])[0]),
        "{latency}":str(random.randint(5,5000)),"{error_count}":str(random.randint(5,100)),
        "{user_id}":_rand_id("USR-"),"{ip}":_rand_ip(),"{attempt}":str(random.randint(1,5)),
        "{active_conns}":str(random.randint(50,150)),"{max_conns}":str(random.choice([100,200,500])),
        "{waiting}":str(random.randint(0,50)),"{queue_depth}":str(random.randint(100,50000)),
        "{order_id}":_rand_id("ORD-"),"{amount}":f"{random.uniform(5,2500):.2f}",
        "{item_count}":str(random.randint(1,20)),"{query_count}":str(random.randint(1,200)),
        "{event_type}":random.choice(["created","updated","cancelled","shipped","delivered"]),
        "{txn_id}":_rand_id("TXN-"),"{retry_count}":str(random.randint(1,3)),
        "{provider}":random.choice(["stripe","paypal","razorpay","adyen"]),
        "{reason}":random.choice(["customer_request","duplicate_charge","product_defect"]),
        "{error_msg}":random.choice(["connection_timeout","rate_limited","circuit_breaker_open","service_unavailable"]),
        "{product_id}":_rand_id("PROD-"),"{qty}":str(random.randint(0,1000)),
        "{qty_delta}":str(random.choice([-50,-10,-1,1,10,100])),
        "{warehouse}":random.choice(["WH-EAST-1","WH-WEST-1","WH-CENTRAL","WH-EU-1"]),
        "{version}":str(random.randint(1,50)),"{actual_version}":str(random.randint(51,100)),
        "{cache_key}":random.choice(["user:","product:","order:","session:","inventory:"])+_rand_id("",6),
        "{ttl}":str(random.choice([60,300,600,3600,86400])),"{size}":str(random.randint(1,2048)),
        "{mem_pct}":str(random.randint(65,98)),"{max_clients}":str(random.choice([1000,5000])),
        "{client_service}":random.choice(targets) if targets else service_name,
        "{queue_name}":random.choice(["orders","notifications","analytics","audit-events"]),
        "{routing_key}":random.choice(["order.created","payment.completed","stock.updated"]),
        "{consumer_group}":random.choice(["order-processor","notification-sender","analytics-pipeline"]),
        "{consumer_service}":random.choice(["notification-service","analytics-service","audit-service"]),
        "{query_type}":random.choice(["SELECT","SELECT","INSERT","UPDATE","DELETE"]),
        "{table}":random.choice(["users","orders","payments","products","inventory_items","user_sessions","audit_log"]),
        "{column}":random.choice(["user_id","order_date","status","product_id","created_at"]),
        "{rows}":str(random.randint(1,100000)),"{pod}":f"pod-{random.choice('abcdef')}{random.randint(1,9)}",
        "{pod_name}":f"{random.choice(SERVICE_NAMES[:20])}-{_rand_id('',5)}",
        "{node}":f"node-{random.choice(['east','west'])}-{random.randint(1,80)}",
        "{deployment}":random.choice(SERVICE_NAMES[:20]),"{trace_id}":_rand_id("trace-",16),
        "{region}":random.choice(["us-east-1","us-west-2","eu-west-1"]),
        "{age}":str(random.randint(1,1440)),"{bandwidth}":f"{random.uniform(1,25):.1f}",
        "{waf_rule}":random.choice(["RULE-001","RULE-002","RULE-004"]),
        "{score}":str(random.randint(1,100)),"{rate_limit}":str(random.choice([100,500,1000])),
        "{req_count}":str(random.randint(100,10000)),
        "{operation}":random.choice(["GetUser","ListOrders","SearchProducts","GetCart"]),
        "{num_resolvers}":str(random.randint(2,15)),"{depth}":str(random.randint(5,20)),
        "{cache_age}":str(random.randint(60,7200)),"{notif_type}":random.choice(["email","sms","push"]),
        "{template}":random.choice(["order_confirm","shipping_update","password_reset","welcome"]),
        "{carrier}":random.choice(["FedEx","UPS","DHL","BlueDart"]),
        "{tracking_id}":_rand_id("TRK-",12),"{model_version}":random.choice(["v2.3","v2.4","v3.0-beta"]),
        "{verdict}":random.choice(["pass","pass","pass","review","block"]),
        "{search_query}":random.choice(["headphones","laptop","shoes","USB-C","chair"]),
        "{result_count}":str(random.randint(0,500)),"{category}":random.choice(["electronics","clothing","home"]),
        "{topic}":random.choice(["order-events","payment-events","user-events","inventory-events"]),
        "{lag_count}":str(random.randint(1000,5000000)),"{lag_time}":str(random.randint(10,7200)),
        "{broker_id}":str(random.randint(1,12)),"{disk_pct}":str(random.randint(70,95)),
        "{partition_count}":str(random.randint(3,24)),
        "{index}":random.choice(["products","orders","audit-events"]),
        "{breaker_type}":random.choice(["fielddata","request"]),"{usage_pct}":str(random.randint(80,100)),
        "{shard}":str(random.randint(0,5)),"{gc_type}":random.choice(["young","old"]),
        "{gc_time}":str(random.randint(100,30000)),"{heap_pct}":str(random.randint(60,95)),
        "{task_name}":random.choice(["send_email","gen_report","sync_inventory"]),
        "{pid}":str(random.randint(1000,65000)),"{mem_mb}":str(random.randint(128,1024)),
        "{op_type}":random.choice(["find","aggregate","update"]),
        "{collection}":random.choice(["products","reviews","categories"]),
        "{filter_field}":random.choice(["category_id","brand","price"]),
        "{chunk_pct}":str(random.randint(50,80)),"{pause}":str(random.randint(500,10000)),
        "{restart_count}":str(random.randint(1,50)),"{exit_code}":str(random.choice([1,137,143])),
        "{pod_count}":str(random.randint(5,30)),"{old_replicas}":str(random.randint(2,5)),
        "{new_replicas}":str(random.randint(5,15)),"{cpu_pct}":str(random.randint(50,95)),
        "{mem_used}":str(random.randint(512,8192)),"{mem_limit}":str(random.choice([512,1024,2048])),
        "{secret_path}":"secret/data/"+random.choice(["db-creds","api-keys","jwt-key"]),
        "{check_type}":random.choice(["http","tcp","grpc"]),
        "{alert_name}":random.choice(["HighErrorRate","HighLatency","DiskPressure","ConsumerLag"]),
        "{severity}":random.choice(["critical","warning"]),"{rate}":str(random.randint(1000,50000)),
        "{normal_rate}":str(random.randint(500,5000)),
        "{action}":random.choice(["login","order.create","config.update","secret.read"]),
        "{resource}":random.choice(["user:123","order:456","config:prod"]),
        "{status_code_num}":str(random.choice([200,400,500,503])),"{buffer_size}":str(random.randint(100,5000)),
        "{unacked}":str(random.randint(1,1000)),"{base_price}":f"{random.uniform(10,500):.2f}",
        "{mem_gb}":f"{random.uniform(8,60):.1f}","{max_gb}":"64",
    }

def _fill_template(template, service_name):
    r = _get_replacements(service_name)
    msg = template["msg"]
    for k, v in r.items():
        msg = msg.replace(k, v)
    return msg

UNHEALTHY = {"order-service","redis-cache-primary","payment-service","elasticsearch-cluster","celery-workers","kafka-cluster"}
DEGRADED = {"search-service","inventory-service","postgres-primary","notification-service","graphql-gateway"}
HIGH_TRAFFIC = ["api-gateway-v2","order-service","user-service","auth-service","payment-service","search-service","catalog-service","redis-cache-primary","postgres-primary"]
MED_TRAFFIC = ["inventory-service","notification-service","kafka-cluster","elasticsearch-cluster","graphql-gateway","pricing-service","waf-gateway","fraud-detection-service"]

def generate_logs(num_logs=2000, days_back=None):
    logs = []
    start = DATA_START if not days_back else DATA_END - timedelta(days=days_back)
    total_sec = int((DATA_END - start).total_seconds())
    avail = list(LOG_TEMPLATES.keys())
    for _ in range(num_logs):
        r = random.random()
        svc = random.choice([s for s in HIGH_TRAFFIC if s in avail]) if r < 0.5 else (random.choice([s for s in MED_TRAFFIC if s in avail]) if r < 0.8 else random.choice(avail))
        t = random.choice(LOG_TEMPLATES[svc])
        ts = start + timedelta(seconds=random.randint(0, total_sec))
        if ts.hour in range(10,14) or ts.hour in range(18,22):
            if random.random() < 0.3:
                errs = [x for x in LOG_TEMPLATES[svc] if x["level"] in ["ERROR","WARN"]]
                if errs: t = random.choice(errs)
        logs.append({"timestamp":ts.isoformat(),"service":svc,"level":t["level"],"message":_fill_template(t,svc),
            "trace_id":_rand_id("trace-",16),"span_id":_rand_id("span-",8),
            "host":f"{svc}-{random.choice(['pod-a1','pod-a2','pod-b1','pod-b2'])}",
            "region":random.choice(["us-east-1","us-west-2"]),"environment":"production"})
    logs.sort(key=lambda x: x["timestamp"])
    return logs

def generate_telemetry(timestamp=None):
    t = {}
    for svc in SERVICES:
        u,d = svc in UNHEALTHY, svc in DEGRADED
        t[svc] = {"cpu_pct":round(random.uniform(70,95) if u else (random.uniform(40,70) if d else random.uniform(5,40)),1),
            "mem_pct":round(random.uniform(80,98) if u else (random.uniform(55,75) if d else random.uniform(15,50)),1),
            "error_rate_pct":round(random.uniform(8,30) if u else (random.uniform(2,8) if d else random.uniform(0,1.5)),2),
            "avg_latency_ms":round(random.uniform(800,5000) if u else (random.uniform(200,800) if d else random.uniform(5,150)),1),
            "p99_latency_ms":round(random.uniform(3000,15000) if u else random.uniform(100,800),1),
            "req_per_sec":round(random.uniform(500,5000) if SERVICES[svc].get("layer") in ["business","api"] else random.uniform(10,500),1),
            "active_conns":random.randint(80,200) if u else random.randint(5,50),
            "uptime_pct":round(random.uniform(94,99) if u else random.uniform(99.9,99.999),3),
            "disk_pct":round(random.uniform(75,95) if u else random.uniform(20,60),1)}
    return t

def generate_incidents(num=20):
    tpls = [
        {"t":"Order service latency - checkout failures","s":"order-service","sv":"P1-Critical","r":"N+1 queries during flash sale","i":"$2.3M loss"},
        {"t":"Payment timeout - Stripe degradation","s":"payment-service","sv":"P1-Critical","r":"Stripe 30s+ response times","i":"40% payments failing"},
        {"t":"Redis memory exhaustion","s":"redis-cache-primary","sv":"P1-Critical","r":"Session keys missing TTL","i":"5-10x latency all services"},
        {"t":"Postgres replication lag >30min","s":"postgres-primary","sv":"P2-High","r":"2M row UPDATE without partitioning","i":"Replicas stale data"},
        {"t":"Elasticsearch circuit breaker","s":"elasticsearch-cluster","sv":"P2-High","r":"Reindex during peak search","i":"Partial results 45min"},
        {"t":"Kafka consumer lag 2h","s":"kafka-cluster","sv":"P2-High","r":"Analytics consumer deadlocked","i":"2h+ email delays"},
        {"t":"K8s node failure - pods evicted","s":"kubernetes-cluster","sv":"P2-High","r":"node-east-23 OOM","i":"3 services degraded"},
        {"t":"Vault seal during cert rotation","s":"vault-secrets","sv":"P1-Critical","r":"Auto cert rotation restart","i":"Secrets unavailable 8min"},
        {"t":"WAF false positive blocking API","s":"waf-gateway","sv":"P2-High","r":"Rule matching JSON payloads","i":"12% blocked 3h"},
        {"t":"MongoDB shard-2 hotspot","s":"mongodb-cluster","sv":"P2-High","r":"category_id shard key","i":"8-15s catalog pages"},
        {"t":"DNS resolution failure","s":"dns-service","sv":"P1-Critical","r":"CoreDNS OOM-Terminated","i":"Complete failure 5min"},
        {"t":"Celery OOM - task loss","s":"celery-workers","sv":"P3-Medium","r":"Memory leak reports","i":"15% tasks lost"},
        {"t":"Notification silent failures","s":"notification-service","sv":"P3-Medium","r":"SendGrid key rotated","i":"30K emails lost"},
        {"t":"Inventory overselling","s":"inventory-service","sv":"P2-High","r":"No optimistic locking","i":"47 bad orders"},
        {"t":"GraphQL excessive depth query","s":"graphql-gateway","sv":"P3-Medium","r":"No depth limiting","i":"CPU 100% 20min"},
        {"t":"CI/CD deploy without approval","s":"ci-cd-pipeline","sv":"P2-High","r":"Missing approval gate","i":"Untested code in prod"},
        {"t":"Config server exposing secrets","s":"config-server","sv":"P1-Critical","r":"Auth disabled committed","i":"Creds exposed 4h"},
        {"t":"S3 bucket public access","s":"s3-storage","sv":"P2-High","r":"Terraform wrong policy","i":"PII exposed 2h"},
        {"t":"Search stale after reindex fail","s":"search-service","sv":"P3-Medium","r":"Reindex failed 60%","i":"Outdated prices 12h"},
        {"t":"Fraud model defaults","s":"fraud-detection-service","sv":"P2-High","r":"Corrupted weights","i":"$180K fraud 8h"},
    ]
    out = []
    for i, tp in enumerate(tpls[:num]):
        c = DATA_START + timedelta(days=random.randint(0,TOTAL_DAYS-1),hours=random.randint(0,23))
        rh = random.uniform(0.5,8) if "P1" in tp["sv"] else (random.uniform(2,48) if "P2" in tp["sv"] else random.uniform(8,168))
        st = random.choice(["Open","In Progress","Resolved","Closed"])
        out.append({"id":f"INC-{2001+i}","title":tp["t"],"affected_service":tp["s"],"severity":tp["sv"],
            "status":st,"root_cause":tp["r"],"impact":tp["i"],"created_at":c.isoformat(),
            "resolved_at":(c+timedelta(hours=rh)).isoformat() if st in ["Resolved","Closed"] else None,
            "mttr_hours":round(rh,1),"assigned_team":SERVICES[tp["s"]]["team"],
            "related_services":DEPENDENCIES.get(tp["s"],{}).get("direct",[])[:5]})
    return out

def generate_deployments(num=60):
    svcs = [s for s,i in SERVICES.items() if i["type"] in ["application","gateway"]]
    out = []
    for i in range(num):
        svc = random.choice(svcs)
        dt = DATA_START + timedelta(days=random.randint(0,TOTAL_DAYS-1),hours=random.randint(6,22))
        ok = random.random() > 0.1
        out.append({"id":f"DEPLOY-{3001+i}","service":svc,
            "version":f"v{random.randint(2,4)}.{random.randint(0,15)}.{random.randint(0,30)}",
            "deployed_at":dt.isoformat(),"strategy":random.choice(["rolling","blue-green","canary"]),
            "status":"success" if ok else random.choice(["rolled_back","failed"]),
            "change_type":random.choice(["feature","bugfix","hotfix","security_patch","dependency_update"]),
            "rollback_reason":None if ok else random.choice(["Error rate >5%","Latency breach","Health check fail"])})
    out.sort(key=lambda x: x["deployed_at"])
    return out

def generate_change_records(num=40):
    out = []
    cats = [("infrastructure","scaling"),("network","firewall"),("security","certificate"),("security","credential"),("configuration","feature_flag"),("configuration","config_update"),("maintenance","patching")]
    for i in range(num):
        c = random.choice(cats)
        ct = DATA_START + timedelta(days=random.randint(0,TOTAL_DAYS-1))
        out.append({"id":f"CHG-{4001+i}","category":c[0],"type":c[1],
            "affected_services":random.sample(SERVICE_NAMES, random.randint(1,5)),
            "scheduled_at":ct.isoformat(),"status":random.choice(["completed","completed","failed","rolled_back"]),
            "risk_level":random.choice(["low","medium","high"])})
    out.sort(key=lambda x: x["scheduled_at"])
    return out

def get_all_data(log_count=2000, days_back=None):
    return {"services":SERVICES,"service_count":len(SERVICES),"dependencies":DEPENDENCIES,
        "vulnerabilities":VULNERABILITIES,"logs":generate_logs(log_count,days_back),
        "incidents":generate_incidents(20),"telemetry":generate_telemetry(),
        "deployments":generate_deployments(60),"change_records":generate_change_records(40),
        "data_range":{"start":DATA_START.isoformat(),"end":DATA_END.isoformat(),"days":TOTAL_DAYS}}

if __name__ == "__main__":
    d = get_all_data()
    layers = {}
    for s,i in SERVICES.items(): layers[i["layer"]] = layers.get(i["layer"],0)+1
    td = sum(len(v.get("direct",[]))+len(v.get("indirect",[]))+len(v.get("hidden",[])) for v in DEPENDENCIES.values())
    print(f"Services: {len(SERVICES)} | Layers: {layers}")
    print(f"Dependencies: {td} links | Vulns: {len(VULNERABILITIES)}")
    print(f"Logs: {len(d['logs'])} | Incidents: {len(d['incidents'])} | Deploys: {len(d['deployments'])} | Changes: {len(d['change_records'])}")
    print(f"Date range: {DATA_START.date()} to {DATA_END.date()} ({TOTAL_DAYS} days)")
