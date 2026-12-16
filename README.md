# gitops-pipelines

The single Exarep build pipeline, built on OpenShift Pipelines (Tekton). Every repository sends its pushes and pull requests to one webhook, <https://pipelines.exarep.com>, signed with that repository's own secret. The pipeline clones the repository, detects whether it is a Java, Angular or Python project, and runs the matching build and tests. Developers don't maintain any CI/CD of their own.

OpenShift GitOps (Argo CD) syncs this repository into the `exarep-pipelines` namespace from the root `kustomization.yaml`.

## Validate locally

You need `kustomize` and `yamllint`:

```bash
yamllint .
kustomize build .
```

Run both before every commit. Argo CD applies whatever `kustomize build .` produces.

## Onboard a repository

Each repository gets its own webhook secret, so one leaked secret can't trigger builds for any other repository.

1. Generate a secret and store it in Vault:

    ```bash
    vault kv put secret/pipelines/webhooks/<repo> token="$(openssl rand -hex 32)"
    ```

2. Copy `repositories/api-customer/` to `repositories/<repo>/`, and replace `api-customer` with the repository name in both files.
3. Add the folder to `repositories/kustomization.yaml`, and add `- triggerRef: <repo>` to `triggers/event-listener.yaml`.
4. Commit and push, then wait for Argo CD to sync.
5. In the GitHub repository, go to **Settings > Webhooks** and add a webhook:

    | Field        | Value                                            |
    | :---         | :---                                             |
    | Payload URL  | `https://pipelines.exarep.com`                   |
    | Content type | `application/json`                               |
    | Secret       | The `token` value from Vault                     |
    | Events       | **Pushes** and **Pull requests**                 |

## How a build runs

```
GitHub webhook (per-repository secret)
  ▼
pipelines.exarep.com ─► EventListener "github"
  │  Trigger <repo>: CEL matches exarep/<repo> and the event type,
  │  then the GitHub interceptor checks the HMAC signature
  ▼
PipelineRun "build"
  clone ─► detect ─┬─ java:    maven-verify  (mvn verify)
                   ├─ angular: npm-build     (npm ci, test, build)
                   └─ python:  python-test   (pip install, pytest)
```

- **Events that trigger a build:** pushes to a branch, and pull requests opened, updated or reopened from a branch of the same repository. Pull requests from forks never trigger a build.
- **Detection:** `pom.xml` means java, `angular.json` means angular, and `pyproject.toml` or `requirements.txt` means python, checked in that order. A Quarkus project with an Angular UI builds as java.
- **Dependencies:** every build task starts with a `sign-in` step. It gets a read-only token for the `artifacts-pipeline` client and writes Maven, npm and pip configuration that points at <https://artifacts.exarep.com>.

## Layout

```
gitops-pipelines/
├── pipelines/build.yaml          The one pipeline every repository runs
├── tasks/                        detect-build-type, maven-verify, npm-build, python-test
│   └── scripts/artifacts-login.py  Sign-in step, mounted from a ConfigMap
├── triggers/                     EventListener, TriggerBinding, TriggerTemplate, Route
├── repositories/<repo>/          Per-repository Trigger and webhook secret
└── kustomization.yaml            Root that Argo CD syncs
```

## Platform prerequisites

`gitops-platform` provides these. The pipeline doesn't work until they exist:

- The `exarep-pipelines` namespace and the Red Hat OpenShift Pipelines operator.
- The External Secrets Operator for Red Hat OpenShift, with a `ClusterSecretStore` named `vault` on the `secret/` KV v2 mount at <https://secrets.exarep.com>.
- A TLS certificate for `pipelines.exarep.com` on the Route, and a DNS record that points it at the cluster ingress. GitHub rejects webhooks whose certificate doesn't match the host.
- Vault secrets at `secret/pipelines/artifacts` (`client-secret` for the `artifacts-pipeline` Keycloak client) and `secret/pipelines/webhooks/<repo>` (`token`).

## Known gaps

- **Tests that need containers.** `api-customer` tests use Quarkus dev services, which start PostgreSQL and Keycloak in containers. Build pods have no container runtime, so `mvn verify` fails for these projects until we choose an approach.
- **Token lifetime.** Pipeline tokens last five minutes. A build that downloads dependencies for longer than that gets 401 errors partway through.
- **Image pinning.** Task images use `:latest` tags. Pin them by digest before production use.
- **Not built yet:** security scans, container image build, SBOM, push to `images.exarep.com`, Tekton Chains keyless signing with Red Hat Trusted Artifact Signer, SBOM upload to Red Hat Trusted Profile Analyzer, the `gitops-apps` update, and Conforma checks at promotion. These run after the build tasks and read build output from the shared workspace. Pull request builds stop after the tests.

## Conventions

- Use the `tekton.dev/v1` and `triggers.tekton.dev/v1` APIs.
- Take standard tasks from the `openshift-pipelines` namespace with the cluster resolver.
- Use Red Hat images from `registry.access.redhat.com` or `registry.redhat.io`.
- Never commit secrets. Secrets come from Vault through External Secrets.
- YAML files end in `.yaml`.
