"""Connector registry: provider specs with minimal scopes.

Only connectors listed here have a real backend implementation. Everything
else in the web UI stays an honest preview. Credentials come from environment
variables only — never from code, chat, or the repo.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ProviderSpec:
    id: str
    name: str
    auth_url: str
    token_url: str
    api_base: str
    read_scopes: tuple[str, ...]
    write_scopes: tuple[str, ...]
    client_id_env: str
    client_secret_env: str
    extra_auth_params: dict = field(default_factory=dict)
    read_actions: tuple[str, ...] = ()
    write_actions: tuple[str, ...] = ()
    setup_hint: str = ""

    @property
    def client_id(self) -> str:
        return os.environ.get(self.client_id_env, "").strip()

    @property
    def client_secret(self) -> str:
        return os.environ.get(self.client_secret_env, "").strip()

    @property
    def configured(self) -> bool:
        """True only when the owner created a free OAuth app and set env vars."""
        return bool(self.client_id and self.client_secret)

    def public_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name,
            "configured": self.configured,
            "read_scopes": list(self.read_scopes),
            "write_scopes": list(self.write_scopes),
            "read_actions": list(self.read_actions),
            "write_actions": list(self.write_actions),
            "setup_hint": self.setup_hint,
        }


_GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
_GOOGLE_EXTRA = {"access_type": "offline", "prompt": "consent"}

REGISTRY: dict[str, ProviderSpec] = {spec.id: spec for spec in [
    ProviderSpec(
        id="gmail", name="Gmail",
        auth_url=_GOOGLE_AUTH, token_url=_GOOGLE_TOKEN,
        api_base="https://gmail.googleapis.com/gmail/v1",
        read_scopes=("https://www.googleapis.com/auth/gmail.readonly",),
        write_scopes=("https://www.googleapis.com/auth/gmail.send",),
        client_id_env="RISHU_GOOGLE_CLIENT_ID",
        client_secret_env="RISHU_GOOGLE_CLIENT_SECRET",
        extra_auth_params=dict(_GOOGLE_EXTRA),
        read_actions=("list_messages", "search_messages"),
        write_actions=("send_message",),
        setup_hint="Free Google Cloud project → enable Gmail API → OAuth client (web).",
    ),
    ProviderSpec(
        id="calendar", name="Google Calendar",
        auth_url=_GOOGLE_AUTH, token_url=_GOOGLE_TOKEN,
        api_base="https://www.googleapis.com/calendar/v3",
        read_scopes=("https://www.googleapis.com/auth/calendar.readonly",),
        write_scopes=("https://www.googleapis.com/auth/calendar.events",),
        client_id_env="RISHU_GOOGLE_CLIENT_ID",
        client_secret_env="RISHU_GOOGLE_CLIENT_SECRET",
        extra_auth_params=dict(_GOOGLE_EXTRA),
        read_actions=("list_events",),
        write_actions=("create_event",),
        setup_hint="Same free Google OAuth client → enable Calendar API.",
    ),
    ProviderSpec(
        id="drive", name="Google Drive",
        auth_url=_GOOGLE_AUTH, token_url=_GOOGLE_TOKEN,
        api_base="https://www.googleapis.com/drive/v3",
        read_scopes=("https://www.googleapis.com/auth/drive.metadata.readonly",),
        write_scopes=("https://www.googleapis.com/auth/drive.file",),
        client_id_env="RISHU_GOOGLE_CLIENT_ID",
        client_secret_env="RISHU_GOOGLE_CLIENT_SECRET",
        extra_auth_params=dict(_GOOGLE_EXTRA),
        read_actions=("list_files", "search_files"),
        write_actions=("create_file",),
        setup_hint="Same free Google OAuth client → enable Drive API.",
    ),
    ProviderSpec(
        id="github", name="GitHub",
        auth_url="https://github.com/login/oauth/authorize",
        token_url="https://github.com/login/oauth/access_token",
        api_base="https://api.github.com",
        read_scopes=("read:user",),
        write_scopes=("public_repo",),
        client_id_env="RISHU_GITHUB_CLIENT_ID",
        client_secret_env="RISHU_GITHUB_CLIENT_SECRET",
        read_actions=("get_user", "list_repos"),
        write_actions=("create_issue",),
        setup_hint="GitHub Settings → Developer settings → OAuth Apps (free).",
    ),
    ProviderSpec(
        id="spotify", name="Spotify",
        auth_url="https://accounts.spotify.com/authorize",
        token_url="https://accounts.spotify.com/api/token",
        api_base="https://api.spotify.com/v1",
        read_scopes=("user-read-private", "user-top-read",
                     "playlist-read-private"),
        write_scopes=("playlist-modify-private",),
        client_id_env="RISHU_SPOTIFY_CLIENT_ID",
        client_secret_env="RISHU_SPOTIFY_CLIENT_SECRET",
        read_actions=("get_profile", "top_tracks", "list_playlists"),
        write_actions=("create_playlist",),
        setup_hint="developer.spotify.com dashboard → create app (free).",
    ),
]}


def get_spec(connector_id: str) -> ProviderSpec:
    try:
        return REGISTRY[connector_id]
    except KeyError:
        raise KeyError(f"unknown connector: {connector_id}") from None
