from database import DatabaseHandler


def test_client_is_created_lazily_and_can_be_closed(settings):
    handler = DatabaseHandler()
    assert handler._client is None  # pylint: disable=protected-access

    handler.ping()
    assert handler.client is handler.client
    assert handler.history_db.name == settings.MONGO_DB_NAME

    handler.close()
    assert handler._client is None  # pylint: disable=protected-access
    handler.close()  # idempotent
