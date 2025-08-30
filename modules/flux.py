from dataclasses import dataclass
from typing import Optional

from pulumi import ResourceOptions
from pulumi_kubernetes import Provider, apiextensions, helm


@dataclass
class FluxConfig:
    version: Optional[str] = None


def install(provider: Provider, namespace="flux-system", version: str | None = None):
    return helm.v3.Release(
        "flux2",
        helm.v3.ReleaseArgs(
            chart="flux2",
            version=version,
            repository_opts=helm.v3.RepositoryOptsArgs(
                repo="https://fluxcd-community.github.io/helm-charts",
            ),
            namespace=namespace,
            create_namespace=True,
            values={"installCRDs": True},  # set if the chart expects this flag
        ),
        opts=ResourceOptions(provider=provider),
    )


def seed_gitops(
    provider: Provider,
    *,
    namespace="flux-system",
    repo_url: str,
    path: str,
    interval="1m",
    depends_on=None,
):
    create_opts = ResourceOptions(
        provider=provider, depends_on=depends_on if depends_on else None
    )

    git = apiextensions.CustomResource(
        "flux-git",
        api_version="source.toolkit.fluxcd.io/v1",
        kind="GitRepository",
        metadata={"name": "platform-gitops", "namespace": namespace},
        spec={"url": repo_url, "interval": interval, "ref": {"branch": "main"}},
        opts=create_opts,
    )
    ks = apiextensions.CustomResource(
        "flux-kustomization",
        api_version="kustomize.toolkit.fluxcd.io/v1",
        kind="Kustomization",
        metadata={"name": "platform-gitops", "namespace": namespace},
        spec={
            "interval": interval,
            "prune": True,
            "wait": True,
            "sourceRef": {"kind": "GitRepository", "name": "platform-gitops"},
            "path": path,
        },
        opts=ResourceOptions(provider=provider, depends_on=[git]),
    )
    return git, ks
