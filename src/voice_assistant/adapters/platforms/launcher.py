"""Allowlist tabanlı uygulama ve web sitesi başlatıcı.

Güvenlik ilkeleri:
- Komut satırı yalnızca konfigürasyondan gelen sabit argüman listesidir (shell=False).
- Kullanıcı metni asla komuta eklenmez; URL'ye yalnızca allowlist'teki `search_url`
  şablonunun `{query}` yerine, URL-encode edilmiş ve uzunluğu sınırlı olarak girer.
- Uygulama PATH'te yoksa anlaşılır hata (E_APP_NOT_FOUND).
- webbrowser.open yalnızca "açma isteği gönderildi" anlamına gelir; yüklendi denmez.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import webbrowser
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from urllib.parse import quote_plus, urlparse

from voice_assistant.domain.errors import AppNotFoundError, NotAllowedError

Platform = str  # "linux" | "windows" | "macos"
QUERY_PLACEHOLDER = "{query}"
MAX_QUERY = 200


def current_platform() -> Platform:
    s = platform.system().lower()
    if s.startswith("win"):
        return "windows"
    if s == "darwin":
        return "macos"
    return "linux"


@dataclass(frozen=True)
class AppSpec:
    key: str
    aliases: tuple[str, ...]
    commands: dict[Platform, tuple[str, ...]] = field(default_factory=dict)


@dataclass(frozen=True)
class SiteSpec:
    key: str
    url: str
    aliases: tuple[str, ...]
    search_url: str | None = None  # içinde tam olarak bir `{query}` yer tutucusu olmalı


def _validate_url(url: str) -> str:
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        raise NotAllowedError(f"Allowlist'teki URL geçersiz: {url!r} (yalnızca http/https).")
    return url


def _validate_search_template(key: str, template: str) -> str:
    if template.count(QUERY_PLACEHOLDER) != 1:
        raise NotAllowedError(
            f"'{key}' için search_url tam olarak bir {QUERY_PLACEHOLDER} içermeli: {template!r}"
        )
    _validate_url(template.replace(QUERY_PLACEHOLDER, "x"))
    return template


def build_search_url(template: str, query: str) -> str:
    """Şablondaki yer tutucuyu URL-encode edilmiş sorguyla doldurur; şablonun kendisi değişmez."""
    q = " ".join(query.split())[:MAX_QUERY]
    if not q:
        raise NotAllowedError("Arama sorgusu boş olamaz.")
    return _validate_url(template.replace(QUERY_PLACEHOLDER, quote_plus(q)))


class AllowlistLauncher:
    def __init__(
        self,
        apps: dict[str, AppSpec],
        sites: dict[str, SiteSpec],
        *,
        platform_name: Platform | None = None,
        spawn: Callable[[Sequence[str]], None] | None = None,
        open_url: Callable[[str], bool] | None = None,
        which: Callable[[str], str | None] = shutil.which,
    ) -> None:
        self.apps = apps
        self.sites = sites
        self.platform = platform_name or current_platform()
        self._spawn = spawn or self._default_spawn
        self._open_url = open_url or (lambda u: webbrowser.open(u, new=2))
        self._which = which
        for s in sites.values():
            _validate_url(s.url)
            if s.search_url is not None:
                _validate_search_template(s.key, s.search_url)

    @staticmethod
    def _default_spawn(argv: Sequence[str]) -> None:
        # shell=False; argv sabit; çıktıyı terminale bulaştırma; oturumdan ayır.
        subprocess.Popen(  # noqa: S603 - argv allowlist'ten gelir, kullanıcı girdisi içermez
            list(argv),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    def app_aliases(self) -> dict[str, tuple[str, ...]]:
        return {k: v.aliases for k, v in self.apps.items()}

    def site_aliases(self) -> dict[str, tuple[str, ...]]:
        return {k: v.aliases for k, v in self.sites.items()}

    def searchable_sites(self) -> set[str]:
        return {k for k, v in self.sites.items() if v.search_url is not None}

    def open_app(self, key: str) -> str:
        """Uygulamayı başlatır; başlatılan komutun adını döndürür."""
        spec = self.apps.get(key)
        if spec is None:
            raise NotAllowedError(f"'{key}' izin verilen uygulamalar arasında değil.")
        argv = spec.commands.get(self.platform)
        if not argv:
            raise AppNotFoundError(
                f"'{key}' için {self.platform} platformunda komut tanımlı değil."
            )
        exe = argv[0]
        if self._which(exe) is None:
            raise AppNotFoundError(
                f"'{exe}' bu bilgisayarda bulunamadı. Kurulu değilse kurun ya da "
                "config/apps.json'da yolu düzeltin."
            )
        self._spawn(argv)
        return exe

    def open_site(self, key: str) -> str:
        """Tarayıcıya açma isteği gönderir; URL'yi döndürür. Yüklendiğini garanti etmez."""
        spec = self.sites.get(key)
        if spec is None:
            raise NotAllowedError(f"'{key}' izin verilen siteler arasında değil.")
        url = _validate_url(spec.url)
        ok = self._open_url(url)
        if not ok:
            raise AppNotFoundError("Tarayıcıya açma isteği iletilemedi (webbrowser False döndü).")
        return url

    def search_site(self, key: str, query: str) -> str:
        """Allowlist'teki sitenin arama şablonuyla sonuç sayfasını açar; URL'yi döndürür."""
        spec = self.sites.get(key)
        if spec is None:
            raise NotAllowedError(f"'{key}' izin verilen siteler arasında değil.")
        if spec.search_url is None:
            raise NotAllowedError(
                f"'{key}' için arama tanımlı değil. Arama yapılabilen siteler: "
                f"{', '.join(sorted(self.searchable_sites())) or '(yok)'}"
            )
        url = build_search_url(spec.search_url, query)
        if not self._open_url(url):
            raise AppNotFoundError("Tarayıcıya açma isteği iletilemedi (webbrowser False döndü).")
        return url
