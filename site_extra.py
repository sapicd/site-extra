# -*- coding: utf-8 -*-
"""site_extra — footer decorations rendered through sapic's declarative slots.

A UI-only hook (``__catalog__`` is empty, so :mod:`sapic.libs.ext` reports
``kind: "ui"``). It never enters the upload, storage or auth path; everything it
does is a node tree the host front-end renders on the ``nav`` slot (footer,
anonymous visitors included):

- sponsor entry: a ``dock`` node, i.e. a handle pinned to the lower-left edge
  that shows the text vertically and expands the payment images on hover. Every
  image is clickable when ``sponsor_link`` is filled, so the footer keeps its
  layout and the owner can use the full-size original;
- QR codes (公众号 / 群 / 站点): the name is the trigger, clicking it opens the
  full image in the host lightbox, so the footer carries no thumbnails;
- friend links, one per configured line;
- thanks line: every sponsor joined into one muted sentence (name plus an
  optional note), so the footer stays one line instead of a stack of rows.

All links and image sources go through the host's node cleaner, so a typo or a
``javascript:`` value in the settings is dropped instead of rendered. There is
no action and no database access: this hook only displays what the site already
configured.

:copyright: (c) 2026 by staugur.
:license: Apache 2.0, see LICENSE for more details.
"""

from __future__ import annotations

from urllib.parse import urlparse

__version__ = "0.5.1"
__author__ = "staugur <me@tcw.im>"
__description__ = "站点外挂：赞助手把、二维码、友情链接与鸣谢"
__hookname__ = "站点外挂"
__catalog__ = ""
__state__ = "disabled"
__appversion__ = "2"

#: 一个插槽最多渲染这么多条，避免把页脚挤爆（节点清洗另有总量限制）。
MAX_FRIENDS = 12
MAX_CODES = 8
MAX_THANKS = 12
#: 多张赞助图在面板里上下排列，太多了要滚动才能看全。
MAX_SPONSOR_IMAGES = 6
#: 只配了图片没写文案时的悬浮手把文字，否则入口没有标签。
DEFAULT_SPONSOR_TEXT = "赞助"
#: 二维码只写图片地址、没写名称时的点击文案。
DEFAULT_CODE_TEXT = "扫码查看"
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
        "sponsor_images",
        "textarea",
        "赞助图片",
        "每行一个收款码或宣传图地址，悬浮展开后从上到下排列（最多 6 张）；"
        "旧的单图配置仍会兜底显示",
        "",
    ),
    (
        "codes",
        "textarea",
        "二维码",
        "每行一条：名称 | 图片地址（最多 8 条）。页脚只显示名称，点击在宿主光箱里看大图",
        "",
    ),
    (
        "friends",
        "textarea",
        "友情链接",
        "每行一条：名称 | https://example.com（用竖线分隔，最多 12 条）",
        "",
    ),
    (
        "thanks",
        "textarea",
        "鸣谢名单",
        "每行一条：名称 | 说明（说明可留空，最多 12 条），按填写顺序显示",
        "",
    ),
)

#: 自带英文词表：sapic 前端按当前语言合并，站点无需预置译文。
TRANSLATIONS = {
    "en": {
        "title": "Site extras (site-extra)",
        "description": "Sponsor dock, QR codes, friend links and a thanks list",
        "fields": {
            "sponsor_text": {
                "label": "Sponsor text",
                "placeholder": "Vertical handle text shown at the edge; empty falls back to “Sponsor”",
            },
            "sponsor_link": {
                "label": "Sponsor link",
                "placeholder": "Clicking an expanded image opens this URL; empty keeps it display-only",
            },
            "sponsor_images": {
                "label": "Sponsor images",
                "placeholder": "One image URL per line, stacked in the hover panel (at most 6)",
            },
            "codes": {
                "label": "QR codes",
                "placeholder": "One per line: Name | image URL (at most 8); the name opens the image",
            },
            "friends": {
                "label": "Friend links",
                "placeholder": "One per line: Name | https://example.com (at most 12)",
            },
            "thanks": {
                "label": "Thanks list",
                "placeholder": "One per line: Name | note (note optional, at most 12)",
            },
        },
    },
}


def hook_manifest():
    return {
        "title": "站点外挂（site-extra）",
        "description": "左下角悬浮赞助入口（多图）、二维码、友情链接与鸣谢名单",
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


def _lines(text, limit: int):
    """Yield plain lines, skipping blanks and ``#`` comments."""
    count = 0
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        yield line
        count += 1
        if count >= limit:
            break


def _host_label(url: str) -> str:
    host = urlparse(url).netloc
    return host or url


def _sponsor_images(config) -> list[str]:
    """Image URLs in display order; falls back to the old single-image key."""
    images = list(_lines(_text(config, "sponsor_images"), MAX_SPONSOR_IMAGES))
    if images:
        return images
    legacy = _text(config, "sponsor_image")
    return [legacy] if legacy else []


def _sponsor_nodes(config) -> list[dict]:
    """A floating handle whose panel holds the images (and their link)."""
    text = _text(config, "sponsor_text")
    link = _text(config, "sponsor_link")
    images = _sponsor_images(config)
    if not (text or link or images):
        return []

    label = text or DEFAULT_SPONSOR_TEXT
    panel = []
    for src in images:
        node = {
            "type": "image",
            "src": src,
            "alt": label,
            "fit": "contain",
            "height": SPONSOR_IMAGE_HEIGHT,
        }
        #: 点图进赞助页；没配链接就只是展示这张图。
        if link:
            node["href"] = link
        #: 只给高度的图片是 inline-block（宽度按原图比例），多张会并排挤在一行；
        #: 每张套一层 group，让它们各占一行并留出 8px 间距。
        panel.append({"type": "group", "children": [node]})
    #: 只配了链接没配图：面板里直接放一个跳转链接。
    if not panel and link:
        panel.append(
            {"type": "link", "text": _host_label(link), "href": link, "target": "blank"}
        )

    #: 只有文案时没有可展开的东西，退回普通文字，别留一个空面板。
    if not panel:
        return [{"type": "text", "text": label}]
    return [{"type": "dock", "text": label, "children": panel}]


def _code_nodes(config) -> list[dict]:
    """QR code rows: the name is the trigger, the image opens in the lightbox."""
    nodes = []
    for parts in _rows(_text(config, "codes"), MAX_CODES):
        if not parts:
            continue
        if len(parts) > 1:
            name, src = parts[0], parts[1]
        else:
            name, src = "", parts[0]
        if not src:
            continue
        #: ``preview_src`` 让文案当触发点、点开看原图，页脚里不铺缩略图。
        nodes.append(
            {"type": "link", "text": name or DEFAULT_CODE_TEXT, "preview_src": src}
        )
    return nodes


def _thanks_nodes(config) -> list[dict]:
    """All sponsors on one muted line, side by side.

    ``text`` 节点是块级的，一行一个会把页脚拉得很长；``link``/``badge`` 也各有
    边框或跳转语义，所以直接拼成一整句：``Alice（赞助 50 元）、Bob``，条目多了
    由浏览器自动折行。``list_item`` 更不能用——那是面板里的全宽卡片。
    """
    entries = []
    for parts in _rows(_text(config, "thanks"), MAX_THANKS):
        if not parts:
            continue
        name = parts[0]
        note = " | ".join(part for part in parts[1:] if part)
        #: 只写了说明没写名称：把说明当文案，别渲染一个空名字。
        if name and note:
            entries.append("%s（%s）" % (name, note))
        elif name or note:
            entries.append(name or note)
    if not entries:
        return []
    return [{"type": "text", "text": "、".join(entries), "muted": True}]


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
    """Footer decorations: sponsor, codes, friends and thanks (anonymous too)."""
    config = _config(context)
    nodes = []

    #: 赞助是左下角的悬浮入口，不属于页脚内容，所以不套 group 标题。
    nodes.extend(_sponsor_nodes(config))

    codes = _code_nodes(config)
    if codes:
        nodes.append({"type": "group", "title": "扫码", "children": codes})

    friends = _friend_nodes(config)
    if friends:
        nodes.append({"type": "group", "title": "友情链接", "children": friends})

    thanks = _thanks_nodes(config)
    if thanks:
        nodes.append({"type": "group", "title": "鸣谢", "children": thanks})

    return nodes
