# Kubernetes deployment contract — proposal, not a chart

Reviewed Core candidate [compose.dist.yml](https://github.com/vibress/vibress/blob/32eafda0399baa9ba8ba63ce19ca1f2a0d0c7ebc/compose.dist.yml) and [production runbook](https://github.com/vibress/vibress/blob/32eafda0399baa9ba8ba63ce19ca1f2a0d0c7ebc/docs/deployment/PRODUCTION.md). These are unmerged candidate contracts, not supported Kubernetes behavior.

## Proposed initial topology

- Six digest-pinned component images, using a separately authenticated release descriptor. Never resolve mutable tags.
- External PostgreSQL 16 and Redis 7, privately reachable; validate versions, extensions, persistence, authentication, encryption and recovery. No database service or credential generation is provided here.
- Separate existing Secrets for migration, API, Worker and Web; migration owner credentials must never reach runtime pods. Inspect exact required keys with Core and test least privilege. Values contain names only, not values.
- Shared persistent content mounted at the same Core paths by API, Worker and Web; require tested multi-node read/write semantics or a validated alternative. Preserve content, backups and theme/media behavior.
- Gateway only exposed through approved TLS ingress; upstream service DNS, proxy real-IP rewriting, trust hops, cookies, CORS and origin checks must be demonstrated. Do not expose PostgreSQL, Redis, API or worker directly.
- API /health/ready:7780; worker /health/ready:7782; Web :7778, Admin /admin/:8080, Portal /portal/:8080, Gateway /nginx-health:8080. Map probes and service ports to the actual image contracts; don't claim readiness from process liveness.
- Operator-controlled offline, quiesced migration: verify backup, stop old writers, run migration once with schema-owner credentials, verify success and runtime roles, then roll out. No automatic Helm hook, mixed-version rollout or unsafe down-migration.

The JSON schema and standard-library linter describe input **planning** only. They are not Helm templates, do not verify the signature, actual image digests, Secret contents, storage class, cluster state or migration success, and never contact Kubernetes. Use a reviewed private copy of values (no secrets) with `python3 -B scripts/check_values.py /path/to/values.json`. Populate values from independently verified current approval; do not substitute sample hashes or a PR SHA for an approved release. `deployable: false` is intentional.

## Chart implementation gates

Agree with Core on the exact image/env/secret, migration, storage, ingress and upgrade contracts. Implement chart only after these are accepted. Verify helm lint/template, Kubernetes API schema and real clean install on a disposable cluster, security contexts, NetworkPolicy with supported CNI, private secrets/RBAC, migration failure and interrupted upgrade, backup/restore, rolling compatibility and recovery, storage and gateway routing. Run workload/architecture tests using actual approved images. Helm rollback is not database rollback. No Chart.yaml, install command, chart repository or OCI release is provided by this change.

## العربية

هذا عقد تخطيط أولي وليس مخطط Helm قابلًا للتثبيت. يحدد الصور الست ببصماتها،
ومراجع الأسرار المنفصلة، وHTTPS والتخزين المشترك، وترحيل قاعدة البيانات بعد
إيقاف الخدمات الكاتبة. لا تتصل الأداة بعنقود Kubernetes ولا تتحقق من أسراره
أو توقيع الإصدار. لا يبدأ تنفيذ مخطط النشر قبل اعتماد العقد واختبار الترحيل
والاستعادة والتوجيه والعزل على عنقود فعلي.
