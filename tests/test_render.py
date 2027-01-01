from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from PIL import ImageFont

from starloom_eink.palette import PALETTE
from starloom_eink.render import (
    BAND,
    BORDER,
    CARD_FOOTER,
    NOTE,
    card_box,
    card_footer,
    fit,
    font,
    note_lines,
    render,
    updated_label,
)
from starloom_eink.homeassistant import ChildStats

NOW = datetime(2026, 10, 11, 9, 46, tzinfo=UTC)
DEFAULT = ["blue", "red", "green", "yellow"]


def kids(n, name="Kid"):
    return [ChildStats(f"{name}{i}", 7, None, None) for i in range(n)]


def colors(img, box=None):
    return {c for _, c in (img.crop(box) if box else img).getcolors(1 << 24)}


def border_intact(img, box):
    x0, y0, x1, y1 = box
    black = PALETTE["black"]
    for x in range(x0, x1):
        for y in [*range(y0, y0 + BORDER), *range(y1 - BORDER, y1)]:
            if img.getpixel((x, y)) != black:
                return False
    for y in range(y0, y1):
        for x in [*range(x0, x0 + BORDER), *range(x1 - BORDER, x1)]:
            if img.getpixel((x, y)) != black:
                return False
    return True


@pytest.mark.parametrize("n", [1, 3, 4])
def test_frame_and_cards(n):
    img = render(kids(n), NOW)
    assert img.size == (800, 480)
    assert img.mode == "RGB"
    assert colors(img) <= set(PALETTE.values())
    for i in range(n):
        box = card_box(i, n)
        assert border_intact(img, box)
        x0, y0 = box[:2]
        assert img.getpixel((x0 + BORDER + 2, y0 + BORDER + 2)) == PALETTE[DEFAULT[i]]


def test_name_text_contrasts_with_band():
    img = render(kids(4), NOW)
    for i, band in enumerate(DEFAULT):
        x0, y0, x1, _ = card_box(i, 4)
        region = (x0 + BORDER, y0 + BORDER, x1 - BORDER, y0 + BORDER + BAND)
        ink = PALETTE["black"] if band == "yellow" else PALETTE["white"]
        assert colors(img, region) == {PALETTE[band], ink}


def test_long_names_truncated_inside_card():
    img = render(kids(4, name="Maximiliane-Charlotte-Wilhelmina-" * 2), NOW)
    for i in range(4):
        assert border_intact(img, card_box(i, 4))


def test_fit_truncates_with_ellipsis():
    f = font(30, bold=True)
    assert fit("Bob", f, 200) == "Bob"
    out = fit("Maximiliane-Charlotte", f, 120)
    assert out.endswith("…")
    assert f.getlength(out) <= 120
    assert isinstance(f, ImageFont.FreeTypeFont)


def test_colors_override():
    img = render(kids(2), NOW, colors=["green", "yellow"])
    for i, band in enumerate(["green", "yellow"]):
        x0, y0 = card_box(i, 2)[:2]
        assert img.getpixel((x0 + BORDER + 2, y0 + BORDER + 2)) == PALETTE[band]


@pytest.mark.parametrize("n", [0, 5])
def test_child_count_out_of_range(n):
    with pytest.raises(ValueError):
        render(kids(n), NOW)


def body(i, n):
    x0, y0, x1, y1 = card_box(i, n)
    return x0 + BORDER, y0 + BORDER + BAND, x1 - BORDER, y1 - BORDER - CARD_FOOTER


@pytest.mark.parametrize("balance", [0, 99999])
def test_total_fits_inside_card(balance):
    children = [ChildStats(f"K{i}", balance, None, None) for i in range(4)]
    img = render(children, NOW)
    for i in range(4):
        assert border_intact(img, card_box(i, 4))
        assert PALETTE["black"] in colors(img, body(i, 4))


def test_star_in_child_color():
    img = render(kids(4), NOW)
    for i, band in enumerate(DEFAULT):
        assert PALETTE[band] in colors(img, body(i, 4))


def test_yellow_star_outlined():
    img = render(kids(4), NOW).crop(body(3, 4))
    yellow = [
        (x, y)
        for y in range(img.height)
        for x in range(img.width)
        if img.getpixel((x, y)) == PALETTE["yellow"]
    ]
    assert yellow
    xs, ys = zip(*yellow)
    halo = img.crop((min(xs) - 2, min(ys) - 2, max(xs) + 3, max(ys) + 3))
    assert PALETTE["black"] in colors(halo)


def test_totals_share_one_digit_size():
    children = [ChildStats("A", 1, None, None), ChildStats("B", 99999, None, None)]
    img = render(children, NOW)
    heights = []
    for i in range(2):
        x0, y0, x1, y1 = body(i, 2)
        digits = img.crop((x0, y0 + 60, x1, y1)).point(lambda v: 255 - v).convert("L")
        top, bottom = digits.getbbox()[1::2]
        heights.append(bottom - top)
    assert abs(heights[0] - heights[1]) <= 8


BERLIN = ZoneInfo("Europe/Berlin")


def test_card_footer_converts_to_local_date():
    child = ChildStats("A", 1, datetime(2026, 10, 10, 23, 30, tzinfo=UTC), None)
    assert card_footer(child, BERLIN, "%d.%m.") == ("Added 11.10.", "Spent -")


def test_card_footer_custom_format():
    stamp = datetime(2026, 10, 8, 7, 5, tzinfo=UTC)
    child = ChildStats("A", 1, stamp, stamp)
    assert card_footer(child, BERLIN, "%d/%m") == ("Added 08/10", "Spent 08/10")


def test_updated_label_local_time():
    assert updated_label(NOW, BERLIN, "%d.%m.") == "Updated 11.10. 11:46"


def test_dates_drawn_inside_cards_and_footer():
    stamp = datetime(2026, 10, 8, 7, 5, tzinfo=UTC)
    children = [ChildStats(f"K{i}", 3, stamp, stamp) for i in range(4)]
    img = render(children, NOW)
    for i in range(4):
        box = card_box(i, 4)
        assert border_intact(img, box)
        x0, _, x1, y1 = box
        zone = (x0 + BORDER, y1 - BORDER - CARD_FOOTER, x1 - BORDER, y1 - BORDER)
        assert PALETTE["black"] in colors(img, zone)
    assert PALETTE["black"] in colors(img, (400, 456, 800, 480))


def star_rows(img, i, n, color):
    x0, y0, x1, y1 = body(i, n)
    rows = [
        y
        for y in range(y0, y1)
        for x in range(x0, x1)
        if img.getpixel((x, y)) == PALETTE[color]
    ]
    return min(rows), max(rows)


def test_star_is_big():
    img = render(kids(4), NOW)
    top, bottom = star_rows(img, 0, 4, "blue")
    assert bottom - top >= 80


def test_digits_have_margin():
    children = [ChildStats(f"K{i}", 99999, None, None) for i in range(4)]
    img = render(children, NOW)
    margin = 24
    for i in range(4):
        x0, y0, x1, y1 = body(i, 4)
        _, star_bottom = star_rows(img, i, 4, DEFAULT[i])
        region = img.crop((x0, star_bottom + 3, x1, y1))
        ink = region.point(lambda v: 255 if v == 0 else 0).convert("L")
        left, top, right, bottom = ink.getbbox()
        assert left >= margin and region.width - right >= margin, i
        assert top >= margin and region.height - bottom >= margin, i


def test_note_lines_short_note_is_one_line():
    assert note_lines("Chore: Make bed", font(16), 176) == ["Chore: Make bed"]


def test_note_lines_long_note_wraps_to_two_with_ellipsis():
    f = font(16)
    lines = note_lines("Helped carry the groceries up all four flights of stairs without complaining", f, 176)
    assert len(lines) == 2
    assert lines[1].endswith("…")
    assert all(f.getlength(line) <= 176 for line in lines)


def test_note_lines_long_word_and_empty():
    f = font(16)
    [line] = note_lines("Donaudampfschifffahrtsgesellschaftskapitän", f, 176)
    assert line.endswith("…") and f.getlength(line) <= 176
    assert note_lines("", f, 176) == []


def note_zone(i, n):
    x0, _, x1, y1 = card_box(i, n)
    bottom = y1 - BORDER - CARD_FOOTER
    return x0 + BORDER, bottom - NOTE, x1 - BORDER, bottom


def test_note_drawn_only_when_present():
    children = [ChildStats("A", 3, NOW, None, "Chore: Make bed"), ChildStats("B", 3, NOW, None)]
    img = render(children, NOW)
    assert PALETTE["black"] in colors(img, note_zone(0, 2))
    assert PALETTE["black"] not in colors(img, note_zone(1, 2))


def test_long_notes_stay_inside_cards():
    children = [ChildStats(f"K{i}", 99999, NOW, NOW, "word " * 40) for i in range(4)]
    img = render(children, NOW)
    for i in range(4):
        assert border_intact(img, card_box(i, 4))
