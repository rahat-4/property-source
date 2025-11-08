import asyncio, os
from dotenv import load_dotenv, dotenv_values

config = dotenv_values(".env")


async def main():
    base_dir = os.path.dirname(os.path.realpath(__file__))
    from src.utils.init import app

    host = config.get("APP_ADDRESS")
    port = config.get("PORT")
    debug = config.get("DEBUG") == "true"
    socketio = config.get("SCOKETIO") == "true"
    await app.run(
        debug=debug, host=host, port=port, socketio=socketio, base_dir=base_dir
    )


if __name__ == "__main__":
    asyncio.run(main())
