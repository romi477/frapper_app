def test_web_page_shows_the_signed_in_account(client):
    response = client.get('/web')

    assert response.status_code == 200
    assert 'Signed in as <strong>test-user</strong>' in response.text
    assert '__ACCOUNT__' not in response.text


def test_web_page_shows_the_app_version(client):
    from app.main import APP_VERSION

    response = client.get('/web')

    assert f'<span class="menu-version">v{APP_VERSION}</span>' in response.text
    assert '__VERSION__' not in response.text
