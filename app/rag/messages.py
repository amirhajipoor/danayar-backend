from typing import Optional

MESSAGES = {
    "documents.validation.mime_type": "فرمت فایل نامعتبر است. فقط فرمت‌های PDF، DOCX و Markdown مجاز هستند.",
    "documents.validation.file_size": "حجم فایل نمی‌تواند از :attribute مگابایت بیشتر باشد.",
    "documents.accepted": "سند ثبت شد و در صف پردازش قرار گرفت.",
    "documents.errors.not_found": "سند پیدا نشد.",
    "documents.errors.empty": "محتوای سند یا فایل ارسالی نمی‌تواند خالی باشد.",
    "documents.errors.duplicate": "این سند قبلاً ثبت شده است.",
    "documents.errors.conversion": "تبدیل فایل به Markdown ناموفق بود.",
    "documents.errors.indexing": "ذخیره‌سازی سند در دیتابیس برداری ناموفق بود.",
    "documents.errors.server": "خطایی رخ داد، چند دقیقه دیگر دوباره تلاش کنید.",
}


def message(key: str, attribute: Optional[str | int] = None) -> str:
    msg = MESSAGES[key]

    if attribute is not None:
        return msg.replace(":attribute", str(attribute))

    return msg
