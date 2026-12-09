"""Live-mode default: on when a display is available, overridable by env."""

import pytest

from src import config as config_module
from src.config import Config

_DISPLAY_VARS = ("DISPLAY", "WAYLAND_DISPLAY", "SSH_CONNECTION", "SSH_TTY")


@pytest.fixture
def clean_env(monkeypatch):
    for var in (*_DISPLAY_VARS, "LIBRE_MCP_LIVE"):
        monkeypatch.delenv(var, raising=False)
    return monkeypatch


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_desktop_os_defaults_to_live(clean_env, platform):
    clean_env.setattr(config_module.sys, "platform", platform)
    assert Config().live is True


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_desktop_os_over_ssh_defaults_to_headless(clean_env, platform):
    clean_env.setattr(config_module.sys, "platform", platform)
    clean_env.setenv("SSH_CONNECTION", "10.0.0.1 50000 10.0.0.2 22")
    assert Config().live is False


def test_linux_without_display_defaults_to_headless(clean_env):
    clean_env.setattr(config_module.sys, "platform", "linux")
    assert Config().live is False


@pytest.mark.parametrize("var", ["DISPLAY", "WAYLAND_DISPLAY"])
def test_linux_with_display_defaults_to_live(clean_env, var):
    clean_env.setattr(config_module.sys, "platform", "linux")
    clean_env.setenv(var, ":0")
    assert Config().live is True


def test_env_forces_headless_despite_display(clean_env):
    clean_env.setattr(config_module.sys, "platform", "darwin")
    clean_env.setenv("LIBRE_MCP_LIVE", "0")
    assert Config().live is False


def test_env_forces_live_without_display(clean_env):
    clean_env.setattr(config_module.sys, "platform", "linux")
    clean_env.setenv("LIBRE_MCP_LIVE", "1")
    assert Config().live is True
