# Operational notes

Stats and Prometheus counters are process-local; historical analytics use shared history. Request timing excludes streaming iteration and history-write overhead. History writes are synchronous and can affect throughput. Trace propagation is manual for outgoing HTTP; service topology and Celery broker queue metrics are incomplete. Webhooks are not durable. No production load, Redis, Celery or security certification is claimed. The host application owns authentication, deployment and static serving.

