# Guide d'Intégration Backend Spring (8089) ↔ API Python IA Unifiée (8000)

## 📋 Vue d'Ensemble

Ce guide explique comment intégrer le backend Spring Boot (port 8089) avec l'API Python d'analyse crédit unifiée qui combine :
- **Analyse de risque de fraude** (ML + LLM)
- **Analyse assurance médicale** (OCR + LM Studio) 
- **Génération de rapport PDF global**

### Architecture

```
Backend Spring Boot (8089)
    ↓
    ↓ HTTP POST /credit-full-analysis (multipart: JSON + PDF médical)
    ↓
API Python Unifiée (8000)
    ├── Service Fraude (ML + LLM analyse)
    ├── Service Assurance (OCR + LM Studio) [port 8001 interne]
    └── Génération PDF Global
    ↓
Retour JSON unifié + PDF structuré
```

---

## 🚀 Étape 1: Démarrer le Système Unifié

### Prérequis

```powershell
# Activer l'environnement virtuel
.\.venv\Scripts\Activate.ps1

# Vérifier les dépendances
pip install -r requirements.txt

# S'assurer que LM Studio est démarré sur http://localhost:1234
```

### Lancer le Système Complet (Recommandé)

```powershell
# Depuis la racine du projet - lance les 2 services automatiquement
python run.py
```

Vous devriez voir:
```
============================================================
 Système AI d'Analyse Crédit — Démarrage unifié
============================================================
[run.py] ✓ Insurance AI (port 8001) démarré (PID xxxx)
[run.py] ✓ Unified API (port 8000) démarré (PID xxxx)
============================================================
 Services disponibles :
   API principale     : http://localhost:8000/docs
   Analyse complète   : POST http://localhost:8000/credit-full-analysis
============================================================
```

### Vérifier que le Système fonctionne

```powershell
# Test health check unifié
curl http://localhost:8000/health

# Test service assurance (interne)
curl http://localhost:8001/health

# Documentation interactive
# Ouvrir dans le navigateur: http://localhost:8000/docs
```

---

## 🔧 Étape 2: Configuration du Backend Spring (Port 8089)

### Dans `application.properties`

```properties
# Port Spring Boot
server.port=8089

# AI Unified Credit Analysis Service
ai.scoring.enabled=true
ai.scoring.base-url=http://localhost:8000
ai.scoring.predict-path=/credit-full-analysis
ai.scoring.endpoint=${ai.scoring.base-url}${ai.scoring.predict-path}
ai.scoring.connect-timeout-ms=10000
ai.scoring.read-timeout-ms=120000
ai.scoring.retries=3
ai.scoring.risk-threshold=0.7

# Timeouts plus longs pour l'analyse complète (fraude + assurance + PDF)
```

### Exemple de code Java - Appel à l'API Unifiée

```java
@Service
@Slf4j
public class CreditAnalysisApiClient {

    @Value("${ai.scoring.endpoint}")
    private String endpoint;
    
    @Value("${ai.scoring.read-timeout-ms}")
    private int readTimeout;

    private final WebClient webClient;

    public CreditAnalysisApiClient(WebClient.Builder webClientBuilder) {
        this.webClient = webClientBuilder.build();
    }

    public CreditFullAnalysisResponse analyzeCreditRequest(
            ClientDataRequest clientData, 
            MultipartFile medicalFile, 
            String requestId) {
        
        log.info("📤 Calling Unified Credit Analysis API for client: {}", clientData.getClientId());

        try {
            // Préparer multipart form
            MultiValueMap<String, Object> parts = new LinkedMultiValueMap<>();
            parts.add("client_data_json", objectMapper.writeValueAsString(clientData));
            parts.add("medical_file", medicalFile.getResource());
            parts.add("request_id", requestId);

            CreditFullAnalysisResponse response = webClient
                .post()
                .uri(endpoint)
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .bodyValue(parts)
                .retrieve()
                .bodyToMono(CreditFullAnalysisResponse.class)
                .timeout(Duration.ofMillis(readTimeout))
                .block();

            log.info("✅ Analysis completed - Fraud: {}, Insurance: {}, PDF: {}", 
                response.getFraudRiskCategory(), 
                response.getInsuranceIsReject() ? "REJECT" : response.getInsuranceRating(),
                response.getGlobalReportPdfPath());
                
            return response;

        } catch (Exception e) {
            log.error("❌ Error calling Unified Credit Analysis API", e);
            throw new RuntimeException("Credit Analysis API call failed: " + e.getMessage());
        }
    }
}
```

---

## 📡 Étape 3: Format des Données

### Request - Multipart Form (Spring vers Python)

**Form fields:**
- `client_data_json` (string): données client JSON
- `medical_file` (file): dossier médical PDF/image
- `request_id` (string, optionnel): identifiant unique

**Exemple client_data_json:**
```json
{
  "client_id": "CLIENT_12345",
  "avg_delay_days": 15.5,
  "payment_instability": 0.45,
  "credit_utilization": 0.78,
  "monthly_transaction_count": 32,
  "transaction_amount_std": 850.0,
  "high_risk_country_transaction": 1,
  "unusual_night_transaction": 1,
  "address_changed": 1,
  "phone_changed": 0,
  "email_changed": 1,
  "country_changed": 0,
  "income_change_percentage": 75.0,
  "employment_changed": 0
}
```

### Response - Analyse Unifiée (Python vers Spring)

```json
{
  "request_id": "REQ_CLIENT_12345_20260301_140530",
  "client_id": "CLIENT_12345",
  "generated_at": "2026-03-01T14:05:30.123456",
  
  "fraud_risk_probability": 0.8234,
  "fraud_risk_category": "HIGH",
  "fraud_risk_factors": ["payment_instability", "credit_utilization"],
  "fraud_report_path": "reports/rapport_CLIENT_12345_20260301_140530.txt",
  
  "insurance_ai_result": "REJECT",
  "insurance_rating": null,
  "insurance_is_reject": true,
  "insurance_scoring_report": "REJETÉ — MOTIF : Raison de santé...\n",
  
  "global_report_pdf_path": "reports/rapport_global_CLIENT_12345_20260301_140530.pdf",
  "global_report_saved": true,
  
  "global_decision": "REFUSÉ"
}
```

---

## 🧪 Étape 4: Tester l'Intégration

### Test 1: Tester l'API Unifiée

```powershell
# Lancer le système complet
python run.py

# Dans un autre terminal, tester les endpoints individuels
curl http://localhost:8000/health
curl http://localhost:8001/health  # Service assurance interne
curl http://localhost:8000/predict  # Fraude seule (JSON)
```

Ce script va:
1. Vérifier que les deux services fonctionnent
2. Tester la fréquence `/predict` (fraude seule)
3. Tester `/credit-full-analysis` (analyse complète)
4. Vérifier les PDF générés

### Test 2: Tester avec curl

```powershell
# Requête unifiée (multipart)
curl -X POST http://localhost:8000/credit-full-analysis `
  -F "client_data_json={
    \"client_id\": \"TEST_001\",
    \"avg_delay_days\": 25.5,
    \"payment_instability\": 0.78,
    \"credit_utilization\": 0.92,
    \"monthly_transaction_count\": 45,
    \"transaction_amount_std\": 1500.0,
    \"high_risk_country_transaction\": 1,
    \"unusual_night_transaction\": 1,
    \"address_changed\": 1,
    \"phone_changed\": 1,
    \"email_changed\": 1,
    \"country_changed\": 0,
    \"income_change_percentage\": 150.0,
    \"employment_changed\": 1
  }" `
  -F "medical_file=@C:\path\to\medical_report.pdf" `
  -F "request_id=TEST_REQ_001" -v
```

### Test 3: Depuis le Backend Spring

Une fois que votre backend Spring est configuré:

1. Lancer les services unifiés: `python run.py`
2. Lancer le backend Spring (port 8089)
3. Créer une `CreditRequest` avec dossier médical via l'endpoint Spring
4. Vérifier les logs Spring:
   - Multipart envoyé (JSON client + fichier médical)
   - Réponse unifiée reçue (fraude + assurance)
   - PDF global généré
5. Vérifier dans le dossier `reports/`:
   - `rapport_CLIENT_XXX_YYYYMMDD_HHMMSS.txt` (fraude)
   - `rapport_global_CLIENT_XXX_YYYYMMDD_HHMMSS.pdf` (unifié)
   - `analyse_CLIENT_XXX_YYYYMMDD_HHMMSS.json` (fraude)

---

## 📊 Étape 5: Vérifier les Résultats

### Dans la base de données Spring

Après l'appel à l'API unifiée, vérifiez que ces champs sont bien remplis:

```sql
SELECT 
    client_id,
    fraud_risk_score,
    fraud_risk_level, 
    insurance_rating,
    insurance_is_reject,
    global_decision,
    global_pdf_path,
    scored_at
FROM credit_requests
WHERE client_id = 'CLIENT_12345';
```

### Dans le dossier `reports/`

```powershell
# Lister les rapports générés (TXT fraude + PDF global)
ls reports/ | Sort-Object LastWriteTime -Descending | Select-Object -First 5

# Lire un rapport fraude texte
Get-Content reports/rapport_CLIENT_12345_20260301_140530.txt

# Ouvrir le PDF global (Windows)
Start-Process reports/rapport_global_CLIENT_12345_20260301_140530.pdf
```

---

## 🔍 Logs et Debugging

### Logs API Unifiée (port 8000)

```
INFO: [REQ_CLIENT_12345_20260301_140530] Démarrage analyse crédit complète — client=CLIENT_12345
INFO: 📈 Pipeline fraude: score 82.34% (HIGH), 3 facteurs
INFO: 📅 Pipeline assurance: REJECT - motif médical détecté
INFO: [REQ_CLIENT_12345_20260301_140530] Rapport PDF global généré: reports/rapport_global_CLIENT_12345_20260301_140530.pdf
INFO: ✅ Analyse complète terminée: Décision=REFUSÉ
```

### Logs Service Assurance (port 8001)

```
INFO: [abc123] Analyse assurance démarrée - fichier: medical_report.pdf
INFO: [abc123] Extraction OCR réussie (confidence: 0.92)
INFO: [abc123] LM Studio réponse: REJECT
INFO: [abc123] Rapport de scoring généré
```

### Logs Backend Spring

Configurez les logs dans `application.properties`:

```properties
logging.level.com.credit.frauddetection=DEBUG
logging.level.org.springframework.web.reactive=DEBUG
```

---

## ⚙️ Configuration Avancée

### Timeout

Si la génération de l'analyse complète (fraude + assurance + PDF) prend trop de temps:

```properties
# application.properties - timeouts plus longs pour analyse unifiée
ai.scoring.read-timeout-ms=120000  # 2 minutes
ai.scoring.connect-timeout-ms=15000  # 15 secondes
ai.scoring.retries=3
```

### Base URL différente

Pour un environnement de production:

```properties
# application-prod.properties
ai.scoring.base-url=http://credit-analysis-api:8000
ai.scoring.predict-path=/credit-full-analysis
```

### Désactiver temporairement l'analyse unifiée

```properties
ai.scoring.enabled=false
# Fallback possible vers l'ancien /predict-with-report ou logique locale
```

### Gestion des erreurs

L'API unifiée retourne différents codes HTTP:

- `200 OK`: Succès de l'analyse complète
- `503 Service Unavailable`: Modèle fraude pas chargé
- `502 Bad Gateway`: Service assurance indisponible
- `500 Internal Server Error`: Erreur lors de la génération
- `422 Unprocessable Entity`: Données client ou fichier invalide

Gérez ces erreurs côté Spring:

```java
try {
    response = creditAnalysisClient.analyzeCreditRequest(clientData, medicalFile, requestId);
} catch (WebClientResponseException.ServiceUnavailable e) {
    log.error("Fraud Model not loaded");
    // Fallback: analyse locale ou report d'erreur
} catch (WebClientResponseException.BadGateway e) {
    log.error("Insurance service unavailable: {}", e.getResponseBodyAsString());
    // Fallback: analyse fraude seule possible
} catch (WebClientResponseException.InternalServerError e) {
    log.error("Analysis processing error: {}", e.getResponseBodyAsString());
    // Retry logic ou error handling
}
```

---

## 📈 Métriques et Monitoring (Améliorations Futures)

### Prometheus/Grafana

Ajouter des métriques pour monitorer:

- Temps de réponse de l'API IA
- Distribution des scores de risque
- Taux de succès/échec
- Nombre de rapports générés par heure

### Exemple de métriques

```java
@Timed(value = "credit.analysis.unified", description = "Time for complete credit analysis")
public CreditFullAnalysisResponse analyzeCreditRequest(
        ClientDataRequest clientData, 
        MultipartFile medicalFile, 
        String requestId) {
    // ...
}

@Counter(value = "credit.analysis.decisions", description = "Credit analysis decisions by type")
// Tag: decision_type = {"REFUSÉ", "SURVEILLANCE_REQUISE", "APPROUVÉ_SOUS_CONDITIONS"}
```

---

## ✅ Checklist de Déploiement

- [ ] Services unifiés démarrent: `python run.py` (ports 8000+8001)
- [ ] Backend Spring démarre sur port 8089
- [ ] Health check unifié `/health` retourne `insurance_service_available: true`
- [ ] LM Studio accessible sur `http://localhost:1234`
- [ ] Test multipart vers `/credit-full-analysis` réussi
- [ ] PDF global généré dans `reports/rapport_global_*`
- [ ] Backend Spring peut appeler l'API unifiée
- [ ] Logs Spring montrent la réponse complète (fraude + assurance)
- [ ] Base de données contient les nouvelles colonnes (insurance, global_decision)
- [ ] Gestion d'erreurs testée (service assurance down, timeout)
- [ ] Tests avec différents formats de fichiers médicaux (PDF, PNG, JPG)

---

## 🆘 Dépannage

### Problème: "Service assurance unavailable"

```
❌ ERREUR: Service assurance (port 8001) injoignable
```

**Solution:**
- Vérifier: `curl http://localhost:8001/health`
- Utiliser `python run.py` au lieu de lancer les services séparément
- Vérifier les processus: `netstat -an | findstr 8001`

### Problème: "Model not loaded"

```json
{
  "detail": "Model not loaded. Please check server logs."
}
```

**Solution:**
- Vérifier que le modèle existe: `ls models/global_risk_model.pkl`
- Entraîner le modèle: `python src/model_training.py`

### Problème: Timeout

```
❌ ERREUR: Timeout - la génération du rapport a pris trop de temps
```

**Solution:**
- Augmenter le timeout dans `application.properties`
- Vérifier les performances du serveur

### Problème: Données invalides

```json
{
  "detail": [
    {
      "loc": ["client_data_json"],
      "msg": "client_data_json invalide: field required"
    }
  ]
}
```

**Solution:**
- Vérifier le JSON dans le champ `client_data_json` 
- Vérifier que le fichier médical est bien envoyé
- Consulter la doc: http://localhost:8000/docs

### Problème: "LM Studio unavailable"

```
❌ ERREUR: LM Studio non accessible sur http://localhost:1234
```

**Solution:**
- Démarrer LM Studio et charger un modèle
- Vérifier l'URL dans la config: `LM_STUDIO_URL`
- Tester: `curl http://localhost:1234/v1/models`

---

## 📞 Support

Pour toute question ou problème:
1. Consulter les logs de l'API unifiée (port 8000)
2. Consulter les logs du service assurance (port 8001)
3. Consulter les logs du backend Spring
4. Tester avec `python run.py` puis curl multipart
5. Vérifier la doc interactive: http://localhost:8000/docs

---

**Date de création:** 2026-02-28  
**Dernière mise à jour:** 2026-03-01 (système unifié)  
**Version:** 2.0
