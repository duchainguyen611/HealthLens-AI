import unicodedata


def normalize_vi(text: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng — để so khớp từ khóa ổn định."""
    text = text.lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return " ".join(text.split())
