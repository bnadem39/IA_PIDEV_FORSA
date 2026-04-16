@echo off
REM Script de test automatique de l'endpoint /credit-full-analysis

echo ========================================
echo  Test de l'Analyse Crédit Complète
echo ========================================
echo.

REM Activer l'environnement virtuel
call .\.venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ❌ Erreur: Impossible d'activer l'environnement virtuel
    pause
    exit /b 1
)

REM Créer le PDF de test si nécessaire
if not exist "reports\dummy_medical.pdf" (
    echo [+] Création du PDF de test...
    python create_dummy_pdf.py
    if %errorlevel% neq 0 (
        echo ❌ Erreur lors de la création du PDF
        pause
        exit /b 1
    )
)

REM Tester l'endpoint
echo [+] Test de l'endpoint /credit-full-analysis...
python test_simple.py

echo.
echo ========================================
echo  Test terminé
echo ========================================
echo.
echo Si le test a réussi, le système fonctionne correctement !
echo Le rapport PDF devrait être dans le dossier reports/
echo.

pause