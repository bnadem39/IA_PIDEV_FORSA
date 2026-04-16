import httpx, json
with open('reports/dummy_medical.pdf','rb') as f:
    files={'medical_file': ('dummy_medical.pdf', f, 'application/pdf')}
    data={'client_data_json': json.dumps({
        'client_id':'TEST_500','avg_delay_days':5.0,'payment_instability':0.1,'credit_utilization':0.2,'monthly_transaction_count':5,'transaction_amount_std':100.0,'high_risk_country_transaction':0,'unusual_night_transaction':0,'address_changed':0,'phone_changed':0,'email_changed':0,'country_changed':0,'income_change_percentage':10,'employment_changed':0
    }),'request_id':'TEST_500'}
    try:
        r = httpx.post('http://localhost:8000/credit-full-analysis', data=data, files=files, timeout=120.0)
        print('STATUS', r.status_code)
        print(r.text)
    except Exception as e:
        print('EXC', e)
