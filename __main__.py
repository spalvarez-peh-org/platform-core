import pulumi
from pulumi import Config

from modules import cluster, flux, network

app = Config("app")
cluster_info = app.require_object("cluster-info")
network_obj = app.require_object("network")
flux_info = app.require_object("flux")

# Map config -> dataclasses
net_cfg = network.NetworkConfig(
    dockerNetwork=network_obj["dockerNetwork"],
    vpcCidr=network_obj["vpcCidr"],
    podCidr=network_obj["podCidr"],
    serviceCidr=network_obj["serviceCidr"],
    extraPortMappings=[
        network.PortMap(**pm) for pm in network_obj.get("extraPortMappings", [])
    ]
    or None,
)
cls_cfg = cluster.ClusterConfig(
    name=cluster_info["name"],
    kind_image=cluster_info.get("kind-image"),
    wait_seconds=cluster_info.get("wait-seconds"),
)
flux_cfg = flux.FluxConfig(
    version=flux_info["version"],
)

# Network scaffolding + kind config
docker_net = network.ensure_docker_network(net_cfg)
kind_yaml = network.render_kind_config(cls_cfg.name, net_cfg)
kind_cfg_file = network.write_kind_config(cls_cfg.name, kind_yaml)

# Cluster + k8s provider
create, kubeconfig, k8s = cluster.create_kind_cluster(
    cls_cfg,
    cfg_file_path=f".pulumi/kind/{cls_cfg.name}.yaml",
    docker_network=net_cfg.dockerNetwork,
    depends_on=[docker_net, kind_cfg_file],
    replace_triggers=[kind_yaml, net_cfg.dockerNetwork, cls_cfg.kind_image or ""],
)

# Setup Flux
flux_install = flux.install(k8s, namespace="flux-system", version=flux_cfg.version)
git, ks = flux.seed_gitops(
    k8s,
    namespace="flux-system",
    repo_url="https://github.com/spalvarez-peh-org/platform-gitops.git",
    path=f"./environments/{pulumi.get_stack()}",
    depends_on=[flux_install],
)

# Outputs
pulumi.export("clusterName", cls_cfg.name)
pulumi.export("kubeconfig", kubeconfig.stdout)
pulumi.export("dockerNetwork", net_cfg.dockerNetwork)
pulumi.export("httpUrl", "http://localhost:8080")
pulumi.export("httpsUrl", "https://localhost:8443")
