from tests.conftest import auth


def test_health(client):
    r = client.get('/api/v1/health')
    assert r.status_code == 200
    assert r.json()['medical_device'] is False


def test_auth_and_measurements(client, accounts):
    patient = auth(client, accounts['patient'])
    data = {'source':'user_entered','hr_bpm':74.2,'mean_rr_ms':809.0,'sdrr_ms':80.0,
            'rmssd_ms':14.1,'pnn50_pct':0.46,'quality':0.93}
    r = client.post('/api/v1/measurements',headers=patient,json=data)
    assert r.status_code == 201, r.text
    assert r.json()['patient_id'] == accounts['patient']['id']
    assert r.json()['prediction_status'] == 'research_only_prediction'
    r = client.get('/api/v1/measurements',headers=patient)
    assert r.status_code == 200 and len(r.json()) >= 1
    assert client.get('/api/v1/measurements').status_code == 401


def test_abstain_missing_features(client, accounts):
    headers=auth(client,accounts['patient'])
    r=client.post('/api/v1/measurements',headers=headers,json={
      'source':'camera_experimental','hr_bpm':72,'quality':0.98})
    assert r.status_code==201
    assert r.json()['stress_label'] is None
    assert r.json()['prediction_status']=='abstained_missing_features'
    bad=client.post('/api/v1/measurements',headers=headers,json={
      'source':'camera_experimental','hr_bpm':72,'rmssd_ms':34,'quality':0.98})
    assert bad.status_code==422


def test_doctor_tenant_isolation(client, accounts):
    patient=auth(client,accounts['patient'])
    doctor=auth(client,accounts['doctor'])
    admin=auth(client,accounts['admin'])
    other=auth(client,accounts['outsider'])
    pid=accounts['patient']['id']; did=accounts['doctor']['id']
    assert client.post('/api/v1/measurements',headers=patient,json={
      'hr_bpm':78,'quality':0.91}).status_code == 201
    # Unassigned doctor cannot read.
    assert client.get(f'/api/v1/patients/{pid}/measurements',headers=doctor).status_code==404
    assert client.get(f'/api/v1/patients/{pid}/measurements',headers=other).status_code==404
    assert client.post('/api/v1/enterprise/assign-doctor',headers=admin,
      json={'doctor_id':did,'patient_id':pid}).status_code==201
    assert client.get(f'/api/v1/patients/{pid}/measurements',headers=doctor).status_code==200
    assert client.get(f'/api/v1/patients/{pid}/measurements',headers=other).status_code==404
    assert client.get(f'/api/v1/patients/{pid}/measurements',headers=admin).status_code==404


def test_research_privacy(client, accounts):
    patient = auth(client,accounts['patient'])
    researcher = auth(client,accounts['researcher'])
    r=client.get('/api/v1/research/summary',headers=researcher)
    assert r.status_code == 200
    assert r.json()['status'] == 'suppressed_small_sample'
    assert client.get('/api/v1/measurements',headers=researcher).status_code==403
    assert client.get('/api/v1/research/summary',headers=patient).status_code==403


def test_reject_invalid_values(client,accounts):
    headers=auth(client,accounts['patient'])
    assert client.post('/api/v1/measurements',headers=headers,json={
      'hr_bpm':500,'quality':1.2}).status_code==422


def test_csv_export_is_owner_only(client,accounts):
    patient=auth(client,accounts['patient'])
    other=auth(client,accounts['doctor'])
    assert client.get('/api/v1/me/export.csv').status_code==401
    assert client.get('/api/v1/me/export.csv',headers=other).status_code==403
    result=client.get('/api/v1/me/export.csv',headers=patient)
    assert result.status_code==200
    assert result.text.startswith('id,created_at,source,hr_bpm')

def test_model_rejects_out_of_distribution(client,accounts):
    patient=auth(client,accounts['patient'])
    response=client.post('/api/v1/measurements',headers=patient,json={
      'source':'user_entered','hr_bpm':74.2,'mean_rr_ms':810,'sdrr_ms':80,
      'rmssd_ms':450,'pnn50_pct':0.46,'quality':0.94})
    assert response.status_code==201,response.text
    assert response.json()['prediction_status']=='abstained_out_of_distribution'
