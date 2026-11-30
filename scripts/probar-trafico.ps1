# Envía N peticiones a demo-canary-svc desde dentro del clúster y cuenta qué versión respondió.
# Uso:  .\scripts\probar-trafico.ps1 -Peticiones 40
param(
    [int]$Peticiones = 40,
    [string]$Servicio = 'http://demo-canary-svc/version'
)

$bucle = "i=0; while [ `$i -lt $Peticiones ]; do wget -qO- $Servicio || echo ERROR; echo; i=`$((i+1)); sleep 1; done"

$salida = kubectl -n rollouts-demo run probador --rm -i --restart=Never --image=busybox:1.36 -- sh -c $bucle 2>$null

$resultados = $salida | ForEach-Object {
    if ($_ -match '"version":\s*"([^"]+)"') { $Matches[1] }
    elseif ($_ -match '^ERROR$') { 'ERROR (HTTP 500)' }
} | Where-Object { $_ }

Write-Host "Respuestas por versión ($($resultados.Count) peticiones):" -ForegroundColor Cyan
$resultados | Group-Object | Sort-Object Count -Descending | Select-Object Name, Count | Format-Table -AutoSize
