"""Create local Compose settings in the repository containing this script."""
from pathlib import Path
from secrets import token_urlsafe


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    password = token_urlsafe(32)
    try:
        with (root / ".env").open("x", encoding="utf-8") as target:
            target.write(
                f"POSTGRES_PASSWORD={password}\n"
                f"DATABASE_URL=postgresql+psycopg://smartprocess:{password}@127.0.0.1:55439/smartprocess\n"
                "PROVIDER=rules\nOLLAMA_MODEL=qwen2.5:1.5b\n"
            )
    except FileExistsError:
        print("Die lokale .env ist bereits vorhanden.")


if __name__ == "__main__":
    main()
