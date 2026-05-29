import asyncio
import tempfile
import os
from concurrent.futures import ThreadPoolExecutor
import edge_tts

_executor = ThreadPoolExecutor(max_workers=1)

def _synthesize_sync(text: str) -> bytes:
    async def run():
        voice = "fr-FR-DeniseNeural"

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp_path = tmp.name

        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(tmp_path)

        with open(tmp_path, "rb") as f:
            data = f.read()

        os.unlink(tmp_path)
        return data

    return asyncio.run(run())

async def synthesize(text: str) -> bytes:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(_executor, _synthesize_sync, text)