# Component 2: Istio (ambient profile)
# Installs istiod + istio-cni + ztunnel. Ambient dataplane AND sidecar injection
# both work. Also makes Istio the Gateway API controller (creates the `istio` GatewayClass).
# Requires: istioctl on PATH (see 02a-install-istioctl.ps1) and Gateway API CRDs (01).

$ErrorActionPreference = "Stop"

# --- Safety guard: never install into the wrong cluster ---
$ctx = (kubectl config current-context).Trim()
if ($ctx -ne "kind-lab") {
    Write-Error "Context is '$ctx' but expected 'kind-lab'. Aborting (a real OKE cloud cluster is in this kubeconfig)."
    exit 1
}
Write-Host "Context OK: $ctx" -ForegroundColor Green

# Command found in the Istio docs: https://istio.io/latest/docs/ambient/install/istioctl/
istioctl install --set profile=ambient --skip-confirmation

Write-Host "`nVerify with:" -ForegroundColor Cyan
Write-Host "  kubectl get pods -n istio-system"
Write-Host "  kubectl get gatewayclass            # should now show 'istio'"
Write-Host "  kubectl get crds | Select-String istio"
