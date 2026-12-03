from app.settings import SERVER_DIR, Settings


def test_env_example_lists_every_setting() -> None:
    lines = (SERVER_DIR / ".env.example").read_text(encoding="utf-8").splitlines()
    documented = {
        line.split("=", 1)[0].strip().lower()
        for line in lines
        if "=" in line and not line.lstrip().startswith("#")
    }

    assert documented == set(Settings.model_fields)
