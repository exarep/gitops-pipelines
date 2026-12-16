# Pipelines

Shared Konflux build Pipelines, one file per project type (for example `maven-build.yaml`). Each app repository's `.tekton/` PipelineRuns reference a file here through the Tekton git resolver, pinned to a tag of this repository.
