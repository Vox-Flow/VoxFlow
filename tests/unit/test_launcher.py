import pytest
from tests.conftest import SpyLauncher

from voice_assistant.adapters.platforms.launcher import AllowlistLauncher, AppSpec, SiteSpec
from voice_assistant.domain.errors import AppNotFoundError, NotAllowedError


def test_open_app_uses_fixed_argv(launcher: SpyLauncher) -> None:
    assert launcher.open_app("firefox") == "firefox"
    assert launcher.spawned == [("firefox",)]


def test_open_app_not_allowed(launcher: SpyLauncher) -> None:
    with pytest.raises(NotAllowedError):
        launcher.open_app("photoshop")


def test_open_app_missing_binary() -> None:
    launcher = SpyLauncher(which_ok=False)
    with pytest.raises(AppNotFoundError):
        launcher.open_app("firefox")
    assert launcher.spawned == []


def test_open_app_no_command_for_platform() -> None:
    launcher = AllowlistLauncher(
        {"x": AppSpec("x", ("x",), {"windows": ("x.exe",)})},
        {},
        platform_name="linux",
        spawn=lambda a: None,
        open_url=lambda u: True,
    )
    with pytest.raises(AppNotFoundError):
        launcher.open_app("x")


def test_open_site(launcher: SpyLauncher) -> None:
    assert launcher.open_site("youtube") == "https://www.youtube.com"
    assert launcher.opened == ["https://www.youtube.com"]


def test_open_site_not_allowed(launcher: SpyLauncher) -> None:
    with pytest.raises(NotAllowedError):
        launcher.open_site("evil")


def test_invalid_scheme_in_config_rejected() -> None:
    with pytest.raises(NotAllowedError):
        AllowlistLauncher(
            {}, {"f": SiteSpec("f", "file:///etc/passwd", ("f",))}, platform_name="linux"
        )


# ---------------------------------------------------------------- search_site
def test_search_site_encodes_query(launcher: SpyLauncher) -> None:
    url = launcher.search_site("youtube", "sezen aksu gülümse")
    assert url == "https://www.youtube.com/results?search_query=sezen+aksu+g%C3%BCl%C3%BCmse"
    assert launcher.opened == [url]


def test_search_site_query_cannot_break_out_of_template(launcher: SpyLauncher) -> None:
    url = launcher.search_site("youtube", "a&b=c#x/../..?y=1")
    assert url.startswith("https://www.youtube.com/results?search_query=")
    assert "&" not in url.split("=", 1)[1] and "#" not in url and "/" not in url.split("=", 1)[1]


def test_search_site_without_template_is_not_allowed(launcher: SpyLauncher) -> None:
    with pytest.raises(NotAllowedError, match="arama tanımlı değil"):
        launcher.search_site("wikipedia", "atatürk")
    assert launcher.opened == []


def test_search_site_unknown_site(launcher: SpyLauncher) -> None:
    with pytest.raises(NotAllowedError):
        launcher.search_site("instagram", "kedi")


def test_search_site_empty_query_rejected(launcher: SpyLauncher) -> None:
    with pytest.raises(NotAllowedError):
        launcher.search_site("youtube", "   ")


def test_search_site_query_is_truncated(launcher: SpyLauncher) -> None:
    url = launcher.search_site("youtube", "a" * 1000)
    assert url.endswith("=" + "a" * 200)


@pytest.mark.parametrize(
    "template",
    ["https://x.com/search", "https://x.com/{query}/{query}", "ftp://x.com/{query}", "{query}"],
)
def test_bad_search_template_rejected_at_startup(template: str) -> None:
    with pytest.raises(NotAllowedError):
        AllowlistLauncher(
            {},
            {"x": SiteSpec("x", "https://x.com", ("x",), search_url=template)},
            platform_name="linux",
            spawn=lambda a: None,
            open_url=lambda u: True,
        )


def test_searchable_sites(launcher: SpyLauncher) -> None:
    assert launcher.searchable_sites() == {"youtube", "github"}
