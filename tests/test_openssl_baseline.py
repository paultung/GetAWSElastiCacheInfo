"""確認執行環境的 OpenSSL 版本符合資安要求（不低於 3.5.10）。

boto3 透過 urllib3 使用 Python 內建的 ssl 模組，OpenSSL 版本由 Python 直譯器決定。
.python-version 只固定 Python 版本，不保證 OpenSSL 版本（較舊的 build 或系統 Python
可能連結較舊的 OpenSSL），所以用這個測試確認實際連結的 OpenSSL。
"""

import ssl

MIN_OPENSSL_VERSION = (3, 5, 10)


def test_openssl_version_meets_minimum():
    """ssl 模組連結的 OpenSSL 版本必須不低於 MIN_OPENSSL_VERSION。"""
    # OpenSSL 3.0 起 OPENSSL_VERSION_INFO 為 (major, minor, 0, patch, status)，
    # 例如 3.5.10 是 (3, 5, 0, 10, 0)，所以取索引 0、1、3。
    info = ssl.OPENSSL_VERSION_INFO
    actual = (info[0], info[1], info[3])
    assert actual >= MIN_OPENSSL_VERSION, (
        f"OpenSSL 版本過舊：{ssl.OPENSSL_VERSION}，"
        f"需要不低於 {'.'.join(map(str, MIN_OPENSSL_VERSION))}"
    )
