# -*- coding: utf-8 -*-
"""Tests for the site-extra hook: no network, no running sapic instance.

The hook is UI-only, so these cases cover the settings parsing and the node
trees it hands to the host; a few also run the nodes through the host cleaner
when ``sapic`` is importable.
"""

from __future__ import annotations

import pytest

import site_extra


# -- manifest ----------------------------------------------------------
def test_manifest_is_a_pure_ui_hook_without_actions():
    manifest = site_extra.hook_manifest()
    assert site_extra.__catalog__ == ""
    assert "catalog" not in manifest
    assert "actions" not in manifest
    assert [item["name"] for item in manifest["slots"]] == ["nav"]

    kinds = {field["type"] for field in manifest["config_schema"]}
    assert kinds <= {"input", "number", "password", "textarea", "switch", "select", "radio"}


def test_manifest_translations_only_known_languages():
    assert set(site_extra.TRANSLATIONS) <= {"zh", "en"}


def test_manifest_covers_every_field():
    manifest = site_extra.hook_manifest()
    keys = [field["key"] for field in manifest["config_schema"]]
    assert keys == [field[0] for field in site_extra.FIELDS]
    #: 每个字段都要有英文词表，否则英文界面会露出中文标签。
    for key in keys:
        assert key in site_extra.TRANSLATIONS["en"]["fields"]


# -- settings parsing --------------------------------------------------
def test_rows_skip_blanks_and_comments():
    text = "# comment\n\nA | https://a.example.com\nB | https://b.example.com\n"
    assert list(site_extra._rows(text, 10)) == [
        ["A", "https://a.example.com"],
        ["B", "https://b.example.com"],
    ]


def test_rows_stop_at_limit():
    text = "\n".join("N%d | https://n%d.example.com" % (i, i) for i in range(5))
    assert len(list(site_extra._rows(text, 2))) == 2


def test_host_label_falls_back_to_url():
    assert site_extra._host_label("https://blog.example.com/x") == "blog.example.com"
    assert site_extra._host_label("not a url") == "not a url"


# -- nav slot ----------------------------------------------------------
def test_nav_is_empty_without_configuration():
    assert site_extra.slot_nav(context={}) == []


def test_nav_renders_friend_links():
    config = {"friends": "Sapic | https://github.com/sapicd/sapic\nhttps://blog.example.com"}
    nodes = site_extra.slot_nav(context={"config": config})

    friends = nodes[-1]
    assert friends["title"] == "友情链接"
    first, second = friends["children"]
    assert first == {
        "type": "link",
        "text": "Sapic",
        "href": "https://github.com/sapicd/sapic",
        "target": "blank",
    }
    #: 只写地址时名称取域名。
    assert second["text"] == "blog.example.com"


def test_nav_blocks_are_ordered_sponsor_then_friends():
    config = {
        "sponsor_text": "Thanks",
        "sponsor_image": "https://img.example.com/qr.png",
        "friends": "A | https://a.example.com",
    }
    nodes = site_extra.slot_nav(context={"config": config})

    #: 赞助是左下角悬浮块，不套 group 标题，所以不会出现在 titles 里。
    assert nodes[0]["type"] == "dock"
    assert nodes[-1]["title"] == "友情链接"


# -- sponsor -----------------------------------------------------------
def _dock_images(dock):
    """每张图都套了一层 group，保证各占一行；这里把它拆平好断言。"""
    return [child for group in dock["children"] for child in group.get("children", [])]


def test_sponsor_renders_a_dock_with_image_and_link():
    config = {
        "sponsor_text": "Buy me a coffee",
        "sponsor_link": "https://afdian.com/a/example",
        "sponsor_image": "https://img.example.com/qr.png",
    }
    dock = site_extra.slot_nav(context={"config": config})[0]

    assert dock["type"] == "dock"
    #: 贴边竖排的就是这段文案。
    assert dock["text"] == "Buy me a coffee"
    (image,) = _dock_images(dock)
    assert image["type"] == "image"
    assert image["src"] == "https://img.example.com/qr.png"
    assert image["height"] == site_extra.SPONSOR_IMAGE_HEIGHT
    #: 图片本身可点，跳到赞助页。
    assert image["href"] == "https://afdian.com/a/example"


def test_sponsor_renders_multiple_images_in_order():
    config = {
        "sponsor_images": "# 微信\nhttps://img.example.com/wx.png\nhttps://img.example.com/alipay.png",
        "sponsor_link": "https://afdian.com/a/example",
    }
    dock = site_extra.slot_nav(context={"config": config})[0]

    assert dock["type"] == "dock"
    images = _dock_images(dock)
    assert [image["src"] for image in images] == [
        "https://img.example.com/wx.png",
        "https://img.example.com/alipay.png",
    ]
    #: 链接对每张图都生效。
    assert {image["href"] for image in images} == {"https://afdian.com/a/example"}


def test_sponsor_images_stop_at_limit():
    config = {
        "sponsor_images": "\n".join(
            "https://img.example.com/%d.png" % i
            for i in range(site_extra.MAX_SPONSOR_IMAGES + 3)
        )
    }
    dock = site_extra.slot_nav(context={"config": config})[0]
    assert len(_dock_images(dock)) == site_extra.MAX_SPONSOR_IMAGES


def test_sponsor_images_win_over_the_legacy_single_image():
    config = {
        "sponsor_images": "https://img.example.com/new.png",
        "sponsor_image": "https://img.example.com/old.png",
    }
    dock = site_extra.slot_nav(context={"config": config})[0]
    assert [image["src"] for image in _dock_images(dock)] == [
        "https://img.example.com/new.png"
    ]


def test_sponsor_image_without_link_is_display_only():
    dock = site_extra.slot_nav(
        context={"config": {"sponsor_image": "https://img.example.com/qr.png"}}
    )[0]

    (image,) = _dock_images(dock)
    assert "href" not in image
    #: 没写文案时手把用默认文字，入口不会变成一条空条。
    assert dock["text"] == site_extra.DEFAULT_SPONSOR_TEXT


def test_sponsor_link_without_image_shows_a_link_in_the_panel():
    config = {
        "sponsor_text": "Sponsor",
        "sponsor_link": "https://afdian.com/a/example",
    }
    dock = site_extra.slot_nav(context={"config": config})[0]

    assert dock["type"] == "dock"
    assert dock["children"] == [
        {
            "type": "link",
            "text": "afdian.com",
            "href": "https://afdian.com/a/example",
            "target": "blank",
        }
    ]


def test_sponsor_text_alone_stays_plain_text():
    nodes = site_extra.slot_nav(context={"config": {"sponsor_text": "Thanks"}})
    #: 只有文案没有可展开的内容：不做悬浮块，免得展开后面板是空的。
    assert nodes == [{"type": "text", "text": "Thanks"}]


# -- codes -------------------------------------------------------------
def test_codes_use_preview_links_without_layout_images():
    config = {
        "codes": "微信群 | https://img.example.com/group.png\nhttps://img.example.com/site.png",
    }
    nodes = site_extra.slot_nav(context={"config": config})
    group = next(node for node in nodes if node.get("title") == "扫码")

    first, second = group["children"]
    #: 名称是触发点，图片只在光箱里出现，页脚不铺缩略图。
    assert first == {
        "type": "link",
        "text": "微信群",
        "preview_src": "https://img.example.com/group.png",
    }
    assert second["text"] == site_extra.DEFAULT_CODE_TEXT
    assert second["preview_src"] == "https://img.example.com/site.png"


def test_codes_stop_at_limit_and_skip_empty_rows():
    text = "\n".join(
        "C%d | https://img.example.com/%d.png" % (i, i)
        for i in range(site_extra.MAX_CODES + 3)
    )
    nodes = site_extra.slot_nav(context={"config": {"codes": text}})
    group = nodes[0]
    assert len(group["children"]) == site_extra.MAX_CODES

    #: 只有名称没有图片的行走不了光箱，直接跳过。
    assert site_extra.slot_nav(context={"config": {"codes": "空 |"}}) == []


# -- thanks ------------------------------------------------------------
def test_thanks_render_one_inline_line():
    config = {"thanks": "Alice | 赞助 50 元\nBob\n| 匿名咖啡"}
    nodes = site_extra.slot_nav(context={"config": config})
    group = next(node for node in nodes if node.get("title") == "鸣谢")

    #: 一条 text 节点并排显示，别一行一个把页脚拉长。
    assert group["children"] == [
        {
            "type": "text",
            "text": "Alice（赞助 50 元）、Bob、匿名咖啡",
            "muted": True,
        }
    ]


def test_thanks_stop_at_limit():
    text = "\n".join("N%d | 说明" % i for i in range(site_extra.MAX_THANKS + 3))
    nodes = site_extra.slot_nav(context={"config": {"thanks": text}})
    (line,) = nodes[0]["children"]

    assert line["text"].endswith("N%d（说明）" % (site_extra.MAX_THANKS - 1))
    assert "N%d" % site_extra.MAX_THANKS not in line["text"]


def test_nav_block_order_is_sponsor_codes_friends_thanks():
    config = {
        "sponsor_images": "https://img.example.com/qr.png",
        "codes": "群 | https://img.example.com/group.png",
        "friends": "A | https://a.example.com",
        "thanks": "Alice | 咖啡",
    }
    nodes = site_extra.slot_nav(context={"config": config})
    assert nodes[0]["type"] == "dock"
    assert [node.get("title") for node in nodes[1:]] == ["扫码", "友情链接", "鸣谢"]


# -- host cleaner (needs the sapic source tree on PYTHONPATH) -----------
def test_nav_nodes_pass_host_cleaner_and_drop_unsafe_links():
    ui = pytest.importorskip("sapic.libs.ui")
    config = {
        "friends": "Bad | javascript:alert(1)\nProto | //evil.example.com\nGood | https://ok.example.com",
    }
    nodes = site_extra.slot_nav(context={"config": config})
    cleaned = ui.clean_tree(nodes, actions=set(), values=None, context={})

    assert cleaned, "block nodes must survive the cleaner"
    titles = [node.get("title") for node in cleaned]
    assert "友情链接" in titles

    friends = next(node for node in cleaned if node.get("title") == "友情链接")
    assert [item["href"] for item in friends["children"]] == ["https://ok.example.com"]


def test_sponsor_dock_survives_the_host_cleaner():
    ui = pytest.importorskip("sapic.libs.ui")
    nodes = site_extra.slot_nav(
        context={
            "config": {
                "sponsor_text": "Sponsor",
                "sponsor_link": "https://afdian.com/a/example",
                "sponsor_images": "/raw/qr.png\nhttps://img.example.com/pay.png",
            }
        }
    )
    dock = ui.clean_tree(nodes)[0]

    assert dock["type"] == "dock"
    assert dock["text"] == "Sponsor"
    images = _dock_images(dock)
    assert [image["src"] for image in images] == [
        "/raw/qr.png",
        "https://img.example.com/pay.png",
    ]
    assert {image["href"] for image in images} == {"https://afdian.com/a/example"}


def test_unsafe_sponsor_image_leaves_an_empty_panel():
    ui = pytest.importorskip("sapic.libs.ui")
    nodes = site_extra.slot_nav(
        context={"config": {"sponsor_text": "Sponsor", "sponsor_image": "javascript:alert(1)"}}
    )
    cleaned = ui.clean_tree(nodes)

    #: 伪协议地址过不了校验，图片被丢掉；悬浮块本身还留着，只是没有内容。
    assert cleaned[0]["type"] == "dock"
    assert _dock_images(cleaned[0]) == []


def test_codes_and_thanks_survive_the_host_cleaner():
    ui = pytest.importorskip("sapic.libs.ui")
    nodes = site_extra.slot_nav(
        context={
            "config": {
                "codes": "OK | https://img.example.com/ok.png\nBad | javascript:alert(1)",
                "thanks": "Alice | 赞助 50 元",
            }
        }
    )
    cleaned = ui.clean_tree(nodes, actions=set())

    codes = next(node for node in cleaned if node.get("title") == "扫码")
    #: 伪协议图片过不了清洗，整条链接被丢掉。
    assert [item["preview_src"] for item in codes["children"]] == [
        "https://img.example.com/ok.png"
    ]
    assert codes["children"][0]["target"] == "self"

    thanks = next(node for node in cleaned if node.get("title") == "鸣谢")
    assert thanks["children"] == [
        {"type": "text", "text": "Alice（赞助 50 元）", "muted": True}
    ]
