# gitops-pipelines

The shared Exarep build pipelines and the Konflux tenant configuration. Konflux runs on OpenShift Pipelines (Tekton). Every repository's commits and merges reach Konflux through one Pipelines as Code GitHub App, so developers don't run any CI/CD of their own. Konflux builds and tests each project, checks it against the release policy, publishes the container image to Red Hat Quay, and updates `gitops-apps`.

This repository holds two things:

- **Shared Pipelines and Tasks.** Each app repository keeps thin PipelineRuns in its own `.tekton/` folder. Those PipelineRuns load a Pipeline from this repository through the Tekton git resolver, so one change here updates every project that uses that tag.
- **Tenant configuration.** The Konflux Applications, Components, ImageRepositories, IntegrationTestScenarios, ReleasePlans and ReleasePlanAdmissions for each team. OpenShift GitOps (Argo CD) syncs these from the root `kustomization.yaml`.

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
├── pipelines/          Shared Pipelines, one per project type, loaded by the git resolver
├── tasks/              Exarep-specific Tasks, for steps the Konflux catalog doesn't cover
├── tenants/            Konflux tenant configuration, synced by Argo CD
└── kustomization.yaml  Root that Argo CD syncs (tenants only)
```

## Use a shared Pipeline from an app repository

In the app repository's `.tekton/` PipelineRuns, replace the embedded `pipelineSpec` with a git resolver reference. Pin `revision` to a release tag of this repository, not `main`:

```yaml
pipelineRef:
  resolver: git
  params:
    - name: url
      value: https://github.com/exarep/gitops-pipelines.git
    - name: revision
      value: v0.1.0
    - name: pathInRepo
      value: pipelines/maven-build.yaml
```

## What lives where

| Repository         | Owns                                                                                                                 |
| :---               | :---                                                                                                                 |
| `gitops-platform`  | The OpenShift Pipelines and Konflux operators, the Konflux instance, and the Argo CD Application for this repository |
| `gitops-pipelines` | Shared Pipelines and Tasks, and the Konflux tenant configuration                                                     |
| `gitops-apps`      | Desired state for each environment. Konflux releases commit new image references here                                |
| App repositories   | Thin `.tekton/` PipelineRuns that reference a Pipeline here                                                          |

## Conventions

- Use the `tekton.dev/v1` API for Pipelines and Tasks.
- Start each shared Pipeline from a Konflux default pipeline, and reference catalog Tasks by bundle digest.
- Resolve every dependency through <https://artifacts.exarep.com>. Pipelines sign in with the pipeline client, and tokens are read-only.
- Build images from Red Hat Hardened Images and push them to Red Hat Quay at `images.exarep.com`.
- Tag a release of this repository for every Pipeline change that app repositories should pick up.
- Never commit secrets. Pipelines read credentials from Vault.
- YAML files end in `.yaml`.
