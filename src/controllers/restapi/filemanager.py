from aiohttp import web
import os
from datetime import datetime
import random
import string


async def generate_file_url(request, filename: str) -> str:
    scheme = request.headers.get("X-Forwarded-Proto", request.scheme)
    domain = f"{scheme}://{request.host}"  # Get the domain dynamically from the request
    return f"{domain}/media/{filename}"


async def generate_file_name(filename: str) -> str:
    return f"{datetime.now().strftime('%Y/%m/%d')}/{filename.split('.')[0]}_{''.join(random.choice(string.ascii_letters) for _ in range(16))}.{filename.split('.')[-1]}"


class FileManager(web.View):
    async def post(self):
        reader = await self.request.multipart()
        fields = {}
        while True:
            field = await reader.next()
            if not field:
                break
            filename = field.filename
            if filename:
                unique_filename = await generate_file_name(filename)
                directory = os.path.join(
                    os.environ.get("BASE_DIR"),
                    "media",
                    os.path.dirname(unique_filename),
                )
                os.makedirs(directory, exist_ok=True)
                with open(
                    os.path.join(
                        os.environ.get("BASE_DIR"), f"media/{unique_filename}"
                    ),
                    "wb",
                ) as f:
                    while True:
                        chunk = await field.read_chunk()
                        if not chunk:
                            break
                        f.write(chunk)
                if field.name in fields:
                    if isinstance(fields[field.name], list):
                        fields[field.name].append(
                            await generate_file_url(self.request, unique_filename)
                        )
                    else:
                        fields[field.name] = [
                            fields[field.name],
                            await generate_file_url(self.request, unique_filename),
                        ]
                else:
                    fields[field.name] = await generate_file_url(
                        self.request, unique_filename
                    )
            else:
                fields[field.name] = (await field.read(decode=True)).decode("utf-8")
        return web.json_response(fields)
