"""確認執行環境的 OpenSSL 版本符合資安要求（不低於 3.5.10）。

boto3 透過 urllib3 使用 Python 內建的 ssl 模組，OpenSSL 版本由 Python 直譯器決定。
.python-version 只固定 Python 版本，不保證 OpenSSL 版本（較舊的 build 或系統 Python
可能連結較舊的 OpenSSL），所以用這個測試確認實際連結的 OpenSSL。
"""

import logging
import ssl
from unittest.mock import MagicMock, patch

import pytest
from rich.console import Console
from typer.testing import CliRunner

from elasticache_info.cli import app
from elasticache_info.utils import (
    MIN_OPENSSL_VERSION,
    check_openssl_version,
    get_openssl_version,
)


def test_openssl_version_meets_minimum():
    """ssl 模組連結的 OpenSSL 版本必須不低於 MIN_OPENSSL_VERSION。"""
    assert get_openssl_version() >= MIN_OPENSSL_VERSION, (
        f"OpenSSL 版本過舊：{ssl.OPENSSL_VERSION}，"
        f"需要不低於 {'.'.join(map(str, MIN_OPENSSL_VERSION))}"
    )


@pytest.mark.parametrize(
    "version_info, expected",
    [
        ((3, 5, 0, 10, 0), (3, 5, 10)),  # OpenSSL 3.5.10
        ((4, 1, 0, 1, 0), (4, 1, 1)),  # OpenSSL 4.1.1
        ((1, 1, 1, 23, 15), (1, 1, 1)),  # OpenSSL 1.1.1w（23 是字母 w，不是 patch）
    ],
)
def test_get_openssl_version_parses_tuple(version_info, expected):
    assert get_openssl_version(version_info) == expected


@pytest.mark.parametrize(
    "version_info",
    [
        (3, 5, 0, 10, 0),  # 3.5.10：剛好符合
        (3, 6, 0, 0, 0),  # 3.6.0
        (4, 1, 0, 1, 0),  # 4.1.1
    ],
)
def test_check_openssl_version_ok(version_info):
    assert check_openssl_version(version_info, "OpenSSL x") is None


def test_check_openssl_version_default_uses_ssl_module():
    """不帶參數時檢查實際連結的 OpenSSL；baseline 測試已要求它符合，所以不應有警告。"""
    assert check_openssl_version() is None


def test_check_openssl_version_default_warns_when_ssl_module_too_old():
    """不帶參數時必須讀取 ssl 模組的值：模組回報舊版本時要回傳警告。"""
    with patch("elasticache_info.utils.ssl") as mock_ssl:
        mock_ssl.OPENSSL_VERSION_INFO = (3, 5, 0, 5, 0)
        mock_ssl.OPENSSL_VERSION = "OpenSSL 3.5.5 27 Jan 2026"
        message = check_openssl_version()
    assert message is not None
    assert "OpenSSL 3.5.5 27 Jan 2026" in message


# cli.console 在模組載入時就依 COLUMNS 決定寬度，測試時換成固定寬度、不輸出顏色的 Console，
# 避免折行或 FORCE_COLOR 產生的 ANSI 色碼讓字串比對失敗
_WIDE_CONSOLE = Console(width=200, color_system=None)


@pytest.mark.parametrize(
    "version_info, version_text",
    [
        ((3, 5, 0, 9, 0), "OpenSSL 3.5.9 30 Sep 2026"),
        ((3, 5, 0, 5, 0), "OpenSSL 3.5.5 27 Jan 2026"),
        ((1, 1, 1, 23, 15), "OpenSSL 1.1.1w  11 Sep 2023"),
        ((2, 0, 0, 0, 0), "LibreSSL 2.8.3"),
    ],
)
def test_check_openssl_version_too_old(version_info, version_text):
    message = check_openssl_version(version_info, version_text)
    assert message is not None
    assert version_text in message
    assert "3.5.10" in message


@patch("elasticache_info.cli.console", _WIDE_CONSOLE)
@patch("elasticache_info.cli.ElastiCacheClient")
@patch("elasticache_info.cli.check_openssl_version")
def test_cli_warns_and_continues_when_openssl_too_old(mock_check, mock_client_cls, caplog):
    """OpenSSL 過舊時 CLI 顯示警告，但仍然繼續查詢。"""
    mock_check.return_value = "OpenSSL 版本過舊 [test]"
    mock_client = MagicMock()
    mock_client.get_elasticache_info.return_value = []
    mock_client_cls.return_value = mock_client

    with caplog.at_level(logging.WARNING, logger="elasticache_info"):
        result = CliRunner().invoke(app, ["-r", "us-east-1"])

    assert result.exit_code == 0
    # Rich 的輸出：訊息中的 [test] 必須經過 escape 才會完整顯示
    assert "警告：OpenSSL 版本過舊 [test]" in result.output
    # logger 的輸出（用 caplog 檢查，Click 8.1 與 8.2+ 都適用）
    assert any(
        r.levelno == logging.WARNING and r.getMessage() == "OpenSSL 版本過舊 [test]"
        for r in caplog.records
    )
    mock_check.assert_called_once_with()
    mock_client.get_elasticache_info.assert_called_once()


@patch("elasticache_info.cli.console", _WIDE_CONSOLE)
@patch("elasticache_info.cli.ElastiCacheClient")
@patch("elasticache_info.cli.check_openssl_version")
def test_cli_no_warning_when_openssl_ok(mock_check, mock_client_cls):
    mock_check.return_value = None
    mock_client = MagicMock()
    mock_client.get_elasticache_info.return_value = []
    mock_client_cls.return_value = mock_client

    result = CliRunner().invoke(app, ["-r", "us-east-1"])

    assert result.exit_code == 0
    assert "警告" not in result.output
    assert "WARNING" not in result.output
    mock_check.assert_called_once_with()
    mock_client.get_elasticache_info.assert_called_once()
