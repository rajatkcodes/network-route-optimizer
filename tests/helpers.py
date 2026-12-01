def error_code(response):
    return response.json()["code"]


def post_json(client, url, payload):
    return client.post(url, payload, format="json")
