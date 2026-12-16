MESSAGES = {
    "validation.phone_invalid": "شماره موبایل معتبر نیست.",
    "validation.otp_invalid": "کد تایید معتبر نیست.",
    "otp.sent": "کد تایید برای شما ارسال شد.",
    "otp.user_not_found": "کاربری با این شماره در بله پیدا نشد.",
    "otp.send_failed": "ارسال کد تایید انجام نشد. لطفا کمی بعد دوباره تلاش کنید.",
    "otp.invalid": "کد تایید نامعتبر است یا اعتبار آن تمام شده است.",
    "otp.verified": "شماره موبایل با موفقیت تایید شد.",
    "errors.unauthorized": "اطلاعات وارد شده معتبر نیست",
}


def message(key: str) -> str:
    return MESSAGES[key]
