
base_url = "http://localhost:8000/"

def test_send_email(client):

    url = f"{base_url}api/notifications/test-email"

    response = client.get(url)

    assert  response.status_code == 200


