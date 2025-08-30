#!/usr/bin/env bats

setup_file() {
    # Run once before all tests
    pulumi stack output kubeconfig --stack "$PULUMI_STACK" > kubeconfig.yaml
    export KUBECONFIG="$PWD/kubeconfig.yaml"
    export DOCKER_NETWORK=$(pulumi stack output dockerNetwork --stack "$PULUMI_STACK")
    export CLUSTER_NAME=$(pulumi stack output clusterName --stack "$PULUMI_STACK")
}

teardown_file() {
    # Cleanup after all tests
    rm -f kubeconfig.yaml
}

@test "docker network exists" {
    run docker network inspect "$DOCKER_NETWORK"
    [ "$status" -eq 0 ]
}

@test "kubernetes cluster is accessible" {
    run kubectl get nodes --no-headers
    [ "$status" -eq 0 ]
    node_count=$(echo "$output" | wc -l)
    [ "$node_count" -ge 1 ]
}

@test "kubernetes nodes are ready" {
    run kubectl get nodes --no-headers
    [ "$status" -eq 0 ]
    echo "$output" | grep -q "Ready"
}

@test "flux is installed correctly" {
    run flux check
    [ "$status" -eq 0 ]
    echo "$output" | grep -q "all checks passed"
}

@test "flux gitrepository exists" {
    run kubectl get gitrepository -n flux-system
    [ "$status" -eq 0 ]
}