# gitops-pipelines

The shared Exarep build and test pipelines, built on OpenShift Pipelines (Tekton). Every project sends its commits and merges to one webhook at <https://pipelines.exarep.com>. The pipelines build and test the project, run the security checks, publish the container image to Red Hat Quay, and update `gitops-apps` with the new image. Developers don't maintain any CI/CD of their own.

OpenShift GitOps (Argo CD) deploys this repository. `gitops-platform` installs the OpenShift Pipelines operator, creates the namespace, and defines the Argo CD Application that points at this repository's root `kustomization.yaml`.

## Validate locally

You need `kustomize` and `yamllint`:

```bash
yamllint .
kustomize build .
```

Run both before every commit. Argo CD applies whatever `kustomize build .` produces.

## Layout

```
gitops-pipelines/
├── tasks/              Reusable Tekton Tasks (build, test, scan, push, update GitOps)
├── pipelines/          Pipelines that chain the Tasks for each project type
├── triggers/           EventListener, TriggerBindings and TriggerTemplates behind the webhook
└── kustomization.yaml  Root that Argo CD syncs
```

Each folder has its own `kustomization.yaml`. Add a new resource by putting its file in the folder and listing it under `resources`.

## What lives where

| Repository         | Owns                                                                                               |
| :---               | :---                                                                                               |
| `gitops-platform`  | OpenShift Pipelines operator, pipeline namespaces, and the Argo CD Application for this repository |
| `gitops-pipelines` | Tasks, Pipelines, triggers, the webhook Route, and pipeline service accounts and RBAC              |
| `gitops-apps`      | Desired state for each environment. The pipelines commit new image references here                 |

## Conventions

- Use the `tekton.dev/v1` API for Tasks and Pipelines.
- Resolve every dependency through <https://artifacts.exarep.com>. Pipelines sign in with the pipeline client, and tokens are read-only.
- Build images from Red Hat Hardened Images and push them to Red Hat Quay at `images.exarep.com`.
- Never commit secrets. Pipelines read credentials from Vault.
- YAML files end in `.yaml`.
