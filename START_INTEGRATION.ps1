# Script de démarrage pour l'intégration Spring Boot + API Python
# Lance les deux services nécessaires

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  DÉMARRAGE INTÉGRATION BACKEND SPRING <-> API PYTHON IA" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

# Vérifier si on est dans le bon répertoire
if (-not (Test-Path ".\api\app.py")) {
    Write-Host "[ERREUR] Ce script doit être exécuté depuis la racine du projet" -ForegroundColor Red
    Write-Host "Répertoire actuel: $PWD" -ForegroundColor Yellow
    exit 1
}

Write-Host "[1/5] Vérification de l'environnement Python..." -ForegroundColor Yellow

# Activer l'environnement virtuel
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
    Write-Host "  -> Activation de l'environnement virtuel .venv" -ForegroundColor Green
    & .\.venv\Scripts\Activate.ps1
} elseif (Test-Path ".\venv\Scripts\Activate.ps1") {
    Write-Host "  -> Activation de l'environnement virtuel venv" -ForegroundColor Green
    & .\venv\Scripts\Activate.ps1
} else {
    Write-Host "  [AVERTISSEMENT] Aucun environnement virtuel trouvé" -ForegroundColor Yellow
    Write-Host "  Continuons avec l'environnement Python système..." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[2/5] Vérification du modèle de prédiction..." -ForegroundColor Yellow

# Vérifier que le modèle existe
if (-not (Test-Path ".\models\global_risk_model.pkl")) {
    Write-Host "  [ERREUR] Modèle non trouvé: models\global_risk_model.pkl" -ForegroundColor Red
    Write-Host "  Entraînez d'abord le modèle avec: python src\model_training.py" -ForegroundColor Yellow
    exit 1
} else {
    Write-Host "  -> Modèle trouvé: models\global_risk_model.pkl" -ForegroundColor Green
}

if (-not (Test-Path ".\models\scaler.pkl")) {
    Write-Host "  [ERREUR] Scaler non trouvé: models\scaler.pkl" -ForegroundColor Red
    Write-Host "  Entraînez d'abord le modèle avec: python src\model_training.py" -ForegroundColor Yellow
    exit 1
} else {
    Write-Host "  -> Scaler trouvé: models\scaler.pkl" -ForegroundColor Green
}

Write-Host ""
Write-Host "[3/5] Démarrage de l'API Python IA (port 8000)..." -ForegroundColor Yellow

# Lancer l'API Python en arrière-plan
$pythonJob = Start-Job -ScriptBlock {
    param($projectPath)
    Set-Location $projectPath
    
    # Activer l'environnement si disponible
    if (Test-Path ".\.venv\Scripts\Activate.ps1") {
        & .\.venv\Scripts\Activate.ps1
    } elseif (Test-Path ".\venv\Scripts\Activate.ps1") {
        & .\venv\Scripts\Activate.ps1
    }
    
    python api\app.py
} -ArgumentList $PWD

Write-Host "  -> Job ID: $($pythonJob.Id)" -ForegroundColor Green

# Attendre que l'API démarre
Write-Host "  -> Attente du démarrage de l'API (max 30s)..." -ForegroundColor Cyan

$maxWait = 30
$elapsed = 0
$apiReady = $false

while ($elapsed -lt $maxWait -and -not $apiReady) {
    Start-Sleep -Seconds 2
    $elapsed += 2
    
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -Method GET -TimeoutSec 2 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            $apiReady = $true
            Write-Host "  -> API Python démarrée avec succès!" -ForegroundColor Green
        }
    } catch {
        Write-Host "." -NoNewline -ForegroundColor Gray
    }
}

if (-not $apiReady) {
    Write-Host ""
    Write-Host "  [AVERTISSEMENT] L'API Python ne répond pas encore" -ForegroundColor Yellow
    Write-Host "  Vérifiez les logs du job: Receive-Job -Id $($pythonJob.Id)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[4/5] Vérification du backend Spring Boot (port 8089)..." -ForegroundColor Yellow

# Vérifier si Spring Boot tourne déjà
try {
    $springResponse = Invoke-WebRequest -Uri "http://localhost:8089" -Method GET -TimeoutSec 2 -ErrorAction SilentlyContinue
    Write-Host "  -> Backend Spring Boot déjà en cours d'exécution" -ForegroundColor Green
    $springRunning = $true
} catch {
    Write-Host "  -> Backend Spring Boot n'est pas démarré" -ForegroundColor Yellow
    Write-Host "  [INFO] Démarrez-le manuellement depuis IntelliJ IDEA" -ForegroundColor Cyan
    $springRunning = $false
}

Write-Host ""
Write-Host "[5/5] Test de l'intégration..." -ForegroundColor Yellow

# Lancer le script de test
Write-Host "  -> Exécution du script de test..." -ForegroundColor Cyan
Write-Host ""

python test_spring_integration.py

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  RÉSUMÉ DE L'ÉTAT DES SERVICES" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

Write-Host ""
Write-Host "API Python IA (port 8000):" -ForegroundColor White
if ($apiReady) {
    Write-Host "  Status: RUNNING" -ForegroundColor Green
    Write-Host "  Health: http://localhost:8000/health" -ForegroundColor Gray
    Write-Host "  Docs:   http://localhost:8000/docs" -ForegroundColor Gray
    Write-Host "  Job ID: $($pythonJob.Id) (arrêt: Stop-Job -Id $($pythonJob.Id); Remove-Job -Id $($pythonJob.Id))" -ForegroundColor Gray
} else {
    Write-Host "  Status: ERREUR ou LENT" -ForegroundColor Red
}

Write-Host ""
Write-Host "Backend Spring Boot (port 8089):" -ForegroundColor White
if ($springRunning) {
    Write-Host "  Status: RUNNING" -ForegroundColor Green
} else {
    Write-Host "  Status: NOT RUNNING" -ForegroundColor Yellow
    Write-Host "  Action: Démarrer depuis IntelliJ IDEA" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Rapports générés:" -ForegroundColor White
if (Test-Path ".\reports\") {
    $reportCount = (Get-ChildItem ".\reports\" -Filter "rapport_*.txt" | Measure-Object).Count
    Write-Host "  Location: .\reports\" -ForegroundColor Gray
    Write-Host "  Count:    $reportCount fichiers" -ForegroundColor Gray
}

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  COMMANDES UTILES" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Arrêter l'API Python:" -ForegroundColor White
Write-Host "  Stop-Job -Id $($pythonJob.Id); Remove-Job -Id $($pythonJob.Id)" -ForegroundColor Gray
Write-Host ""
Write-Host "Voir les logs de l'API Python:" -ForegroundColor White
Write-Host "  Receive-Job -Id $($pythonJob.Id) -Keep" -ForegroundColor Gray
Write-Host ""
Write-Host "Tester manuellement l'API:" -ForegroundColor White
Write-Host "  curl http://localhost:8000/health" -ForegroundColor Gray
Write-Host "  python test_spring_integration.py" -ForegroundColor Gray
Write-Host ""
Write-Host "Consulter les rapports:" -ForegroundColor White
Write-Host "  ls reports\ | Sort-Object LastWriteTime -Descending | Select -First 5" -ForegroundColor Gray
Write-Host "  Get-Content reports\rapport_CLIENT_TEST_001_*.txt" -ForegroundColor Gray
Write-Host ""

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""
