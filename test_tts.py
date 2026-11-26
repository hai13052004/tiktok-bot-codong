import asyncio
import os

import tts
from fortune import make_fortune


def size(p):
    return os.path.getsize(p) if p else None


async def main():
    text = make_fortune("An", "15/08/1998")
    p = await tts.synth(text)
    print("edge:", p, size(p))

    p = await tts.synth(text)
    print("cache:", p, size(p))

    async def bad(t, o):
        raise RuntimeError("gia lap loi")

    tts.edge = bad
    p = await tts.synth(text + " Thu lai.")
    print("fallback gtts:", p, size(p))


asyncio.run(main())
