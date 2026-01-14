import json
import asyncio
import aiohttp

API_BASE = "https://ff-jwt-theta.vercel.app/token"

INPUT_FILE = "acc.json"
OUTPUT_FILE = "token.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
}

CONCURRENT = 8
RETRIES = 3

tokens = []


async def fetch_token(session, acc, i, total, sem):
    uid = acc.get("uid")
    password = acc.get("password")

    if not uid or not password:
        return

    async with sem:
        for attempt in range(1, RETRIES + 1):
            try:
                async with session.get(
                    API_BASE,
                    params={"uid": uid, "password": password},
                    headers=HEADERS,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as r:

                    if r.status != 200:
                        if attempt == RETRIES:
                            print(f"[!] {i}/{total} فشل HTTP {r.status}")
                        await asyncio.sleep(0.6)
                        continue

                    data = await r.json()

                    token = (
                        data.get("token")
                        or data.get("jwt")
                        or data.get("access_token")
                    )

                    if token:
                        tokens.append({
                            "uid": uid,
                            "token": token
                        })
                        print(f"[✔] {i}/{total} Token OK")
                    else:
                        print(f"[!] {i}/{total} مفيش توكن")

                    return

            except Exception as e:
                if attempt == RETRIES:
                    print(f"[!] {i}/{total} Error | {e}")
                await asyncio.sleep(0.6)


async def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        accounts = json.load(f)

    total = len(accounts)
    sem = asyncio.Semaphore(CONCURRENT)

    async with aiohttp.ClientSession() as session:
        tasks = [
            fetch_token(session, acc, i + 1, total, sem)
            for i, acc in enumerate(accounts)
        ]
        await asyncio.gather(*tasks)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(tokens, f, indent=4)

    print(f"\n🔥 تم استخراج {len(tokens)} توكن → {OUTPUT_FILE}")


asyncio.run(main())
