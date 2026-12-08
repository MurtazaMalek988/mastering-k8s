# Component 1: Gateway API CRDs
# Teaches the cluster the kinds Gateway / HTTPRoute / GatewayClass / ReferenceGrant.
# Standard channel (GA). For TCPRoute/TLSRoute/UDPRoute later, use experimental-install.yaml.

$ErrorActionPreference = "Stop"

# --- Safety guard: never install into the wrong cluster ---
$ctx = (kubectl config current-context).Trim()
if ($ctx -ne "kind-lab") {
    Write-Error "Context is '$ctx' but expected 'kind-lab'. Aborting (a real OKE cloud cluster is in this kubeconfig)."
    exit 1
}
Write-Host "Context OK: $ctx" -ForegroundColor Green

$version = "v1.5.1"   # Gateway API version (per project brief / Istio docs)
$url = "https://github.com/kubernetes-sigs/gateway-api/releases/download/$version/standard-install.yaml"

# --server-side avoids the "metadata.annotations too long" error on big CRDs
kubectl apply --server-side -f $url

Write-Host "`nInstalled Gateway API $version (standard channel). Verify with:" -ForegroundColor Cyan
Write-Host "  kubectl get crds | Select-String gateway"
