MESSAGES = {
    "errors.server_error": "خطایی رخ داد، چند دقیقه دیگر دوباره تلاش کنید.",
}

def message(key: str) -> str:
    return MESSAGES[key]
