@echo off
REM Script de démarrage automatique du système AI d'analyse crédit
REM Démarre les services sur les ports 8000 (API unifiée) et 8001 (Assurance)

echo ========================================
echo  Système AI d'Analyse Crédit
echo ========================================
echo.

REM Activer l'environnement virtuel
call .\.venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ❌ Erreur: Impossible d'activer l'environnement virtuel
    pause
    exit /b 1
)

REM Vérifier les dépendances
python -c "import pytesseract, PIL" >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Erreur: pytesseract ou Pillow non installé
    echo Exécutez: pip install pytesseract Pillow
    pause
    exit /b 1
)

REM Ajouter Tesseract au PATH
set PATH=%PATH%;C:\Program Files\Tesseract-OCR

REM Démarrer le service assurance en arrière-plan
echo [+] Démarrage du service assurance (port 8001)...
start "Insurance AI" cmd /c "python -m uvicorn insurance_ai.app:app --host 0.0.0.0 --port 8001 --log-level info"

REM Attendre que le service assurance démarre
timeout /t 5 /nobreak >nul

REM Démarrer l'API unifiée
echo [+] Démarrage de l'API unifiée (port 8000)...
python -m uvicorn unified_app:app --host 0.0.0.0 --port 8000 --log-level info

pause