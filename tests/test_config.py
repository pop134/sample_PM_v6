from app.core.config import Settings


def test_settings_defaults():
    settings = Settings()
    assert settings.app_name
    assert settings.default_page_size >= 1
    assert settings.max_page_size >= settings.default_page_size


def test_environment_flags():
    assert Settings(environment="production").is_production
    assert Settings(environment="test").is_testing
