# -*- coding: utf-8 -*-
"""site_extra — footer decorations rendered through sapic's declarative slots.

A UI-only hook (``__catalog__`` is empty, so :mod:`sapic.libs.ext` reports
``kind: "ui"``). It never enters the upload, storage or auth path; everything it
does is a node tree the host front-end renders on the ``nav`` slot (footer,
anonymous visitors included):

- sponsor entry: a ``dock`` node, i.e. a handle pinned to the lower-left edge
  that shows the text vertically and expands the payment image on hover. The
  image is clickable when ``sponsor_link`` is filled, so the footer keeps its
  layout and the owner can use the full-size original;
- friend links, one per configured line.

All links and image sources go through the host's node cleaner, so a typo or a
``javascript:`` value in the settings is dropped instead of rendered. There is
no action and no database access: this hook only displays what the site already
configured.

:copyright: (c) 2026 by staugur.
:license: Apache 2.0, see LICENSE for more details.
"""

from __future__ import annotations

from urllib.parse import urlparse

__version__ = "0.4.0"
__author__ = "staugur <me@tcw.im>"
__description__ = "站点外挂：左下角赞助悬浮入口与友情链接"
__hookname__ = "站点外挂"
__catalog__ = ""
__state__ = "disabled"
__appversion__ = "2"

#: 一个插槽最多渲染这么多条，避免把页脚挤爆（节点清洗另有总量限制）。
MAX_FRIENDS = 12
#: 只配了图片没写文案时的悬浮手把文字，否则入口没有标签。
DEFAULT_SPONSOR_TEXT = "赞助"
#: 面板里赞助图的展示高度；宽度按原图比例，不强制尺寸。
SPONSOR_IMAGE_HEIGHT = 160

FIELDS = (
    (
        "sponsor_text",
        "input",
        "赞助文案",
        "左下角悬浮手把上的竖排文字，鼠标悬浮展开；留空时显示「赞助」",
        "",
    ),
    (
        "sponsor_link",
        "input",
        "赞助链接",
        "点击展开后的图片跳到这里，留空则图片只是展示，例如 https://afdian.com/a/xxx",
        "",
    ),
    (
        "sponsor_image",
        "input",
        "赞助图片",
        "收款码或宣传图地址；悬浮展开后显示在面板里，不占页面布局",
        "",
    ),
    (
        "friends",
        "textarea",
        "友情链接",
        "每行一条：名称 | https://example.com（用竖线分隔，最多 12 条）",
        "",
    ),
)

#: 自带英文词表：sapic 前端按当前语言合并，站点无需预置译文。
TRANSLATIONS = {
    "en": {
        "title": "Site extras (site-extra)",
        "description": "Floating sponsor dock at the lower-left corner, plus friend links",
        "fields": {
            "sponsor_text": {
                "label": "Sponsor text",
                "placeholder": "Vertical handle text shown at the edge; empty falls back to “Sponsor”",
            },
            "sponsor_link": {
                "label": "Sponsor link",
                "placeholder": "Clicking the expanded image opens this URL; empty keeps it display-only",
            },
            "sponsor_image": {
                "label": "Sponsor image",
                "placeholder": "Payment QR code or promo image shown in the hover panel",
            },
            "friends": {
                "label": "Friend links",
                "placeholder": "One per line: Name | https://example.com (at most 12)",
            },
        },
    },
}


def hook_manifest():
    return {
        "title": "站点外挂（site-extra）",
        "description": "左下角悬浮赞助入口（悬浮展开图片）与页脚友情链接",
        "translations": TRANSLATIONS,
        "config_schema": [
            {
                "type": kind,
                "key": key,
                "label": label,
                "placeholder": hint,
                "default": default,
            }
            for key, kind, label, hint, default in FIELDS
        ],
        "slots": [{"name": "nav"}],
    }


def _config(context) -> dict:
    data = (context or {}).get("config") or {}
    return dict(data) if isinstance(data, dict) else {}


def _text(config, key: str) -> str:
    return str((config or {}).get(key) or "").strip()


def _rows(text, limit: int):
    """Yield ``[name, value, ...]`` rows, skipping blanks and comments."""
    count = 0
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        yield [part.strip() for part in line.split("|")]
        count += 1
        if count >= limit:
            break


def _host_label(url: str) -> str:
    host = urlparse(url).netloc
    return host or url


def _sponsor_nodes(config) -> list[dict]:
    """A floating handle whose panel holds the image (and its link, if any)."""
    text = _text(config, "sponsor_text")
    link = _text(config, "sponsor_link")
    image = _text(config, "sponsor_image")
    if not (text or link or image):
        return []

    label = text or DEFAULT_SPONSOR_TEXT
    panel = []
    if image:
        node = {
            "type": "image",
            "src": image,
            "alt": label,
            "fit": "contain",
            "height": SPONSOR_IMAGE_HEIGHT,
        }
        #: 点图进赞助页；没配链接就只是展示这张图。
        if link:
            node["href"] = link
        panel.append(node)
    elif link:
        panel.append(
            {"type": "link", "text": _host_label(link), "href": link, "target": "blank"}
        )

    #: 只有文案时没有可展开的东西，退回普通文字，别留一个空面板。
    if not panel:
        return [{"type": "text", "text": label}]
    return [{"type": "dock", "text": label, "children": panel}]


def _friend_nodes(config) -> list[dict]:
    nodes = []
    for parts in _rows(_text(config, "friends"), MAX_FRIENDS):
        if not parts:
            continue
        if len(parts) > 1:
            name, href = parts[0], parts[1]
        else:
            name, href = "", parts[0]
        if not href:
            continue
        nodes.append(
            {
                "type": "link",
                "text": name or _host_label(href),
                "href": href,
                "target": "blank",
            }
        )
    return nodes


def slot_nav(context=None, values=None, **kwargs):
    """Footer decorations: sponsor and friend links (anonymous too)."""
    config = _config(context)
    nodes = []

    #: 赞助是左下角的悬浮入口，不属于页脚内容，所以不套 group 标题。
    nodes.extend(_sponsor_nodes(config))

    friends = _friend_nodes(config)
    if friends:
        nodes.append({"type": "group", "title": "友情链接", "children": friends})

    return nodes
