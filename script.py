import os
import json
import urllib.request
import urllib.error


def get_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Secret/env {name} kosong atau belum diatur.")
    return value


def generate_script_with_gemini(api_key: str) -> str:
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )

    prompt = (
        "Buatkan naskah konten harian umum atau edukasi singkat dalam bahasa Indonesia "
        "untuk dibaca pagi hari (sekitar 150-250 kata). "
        "Struktur: 1 judul menarik, 1 fakta atau konsep inti yang mudah dipahami, "
        "2-3 poin praktis sehari-hari, dan 1 kalimat penutup reflektif. "
        "Gunakan format teks bersih untuk Telegram (hindari tabel rumit)."
    )

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ]
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API error {e.code}: {err_detail}") from e

    candidates = body.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"Respons Gemini kosong: {body}")

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise RuntimeError("Teks naskah dari Gemini kosong.")
    return text


def send_telegram_message(bot_token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    max_len = 4000
    chunks = [text[i : i + max_len] for i in range(0, len(text), max_len)]

    for chunk in chunks:
        payload = {
            "chat_id": chat_id,
            "text": chunk,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            if not result.get("ok"):
                raise RuntimeError(f"Gagal kirim Telegram: {result}")


def main() -> None:
    api_key = get_env("GEMINI_API_KEY")
    bot_token = get_env("TELEGRAM_BOT_TOKEN")
    chat_id = get_env("TELEGRAM_CHAT_ID")

    naskah = generate_script_with_gemini(api_key)
    send_telegram_message(bot_token, chat_id, naskah)
    print("Naskah berhasil dikirim ke Telegram.")


if __name__ == "__main__":
    main()
