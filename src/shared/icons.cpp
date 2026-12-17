#include "ui.h"
#include <algorithm>
#include <cmath>
#include <initializer_list>
#include <vector>

namespace keep::ui {
void icon(HDC target, Icon value, RECT rect, COLORREF foreground, COLORREF background) {
    if (value == Icon::None)
        return;
    int size = std::min(rect.right - rect.left, rect.bottom - rect.top);
    if (size <= 0)
        return;
    // Supersample a tiny, temporary GDI surface (3x). No icon font, image asset,
    // runtime dependency, persistent bitmap cache or animation timer is needed.
    int pixels = size * 3;
    auto dc = CreateCompatibleDC(target);
    if (!dc)
        return;
    auto bitmap = CreateCompatibleBitmap(target, pixels, pixels);
    if (!bitmap) {
        DeleteDC(dc);
        return;
    }
    auto oldBitmap = SelectObject(dc, bitmap);
    fill(dc, {0, 0, pixels, pixels}, background);
    float s = pixels / 24.f;

    struct Pt { float x, y; };
    auto pt = [&](float x, float y) -> POINT {
        return {(LONG)std::lround(x * s), (LONG)std::lround(y * s)};
    };
    auto n = [&](float v) -> LONG { return (LONG)std::lround(v * s); };

    LOGBRUSH lb{BS_SOLID, foreground, 0};
    auto pen = ExtCreatePen(PS_GEOMETRIC | PS_SOLID | PS_ENDCAP_ROUND | PS_JOIN_ROUND,
                            std::max(1L, (LONG)std::lround(1.85f * s)), &lb, 0, nullptr);
    auto oldPen = SelectObject(dc, pen), oldBrush = SelectObject(dc, GetStockObject(NULL_BRUSH));

    auto path = [&](std::initializer_list<Pt> points) {
        std::vector<POINT> p;
        p.reserve(points.size());
        for (const auto &item : points)
            p.push_back(pt(item.x, item.y));
        Polyline(dc, p.data(), (int)p.size());
    };
    auto line = [&](float x1, float y1, float x2, float y2) {
        POINT p[2] = {pt(x1, y1), pt(x2, y2)};
        Polyline(dc, p, 2);
    };
    auto box = [&](float x, float y, float w, float h, float round = 0.f) {
        if (round > 0.01f)
            RoundRect(dc, n(x), n(y), n(x + w), n(y + h), n(round * 2.f), n(round * 2.f));
        else
            Rectangle(dc, n(x), n(y), n(x + w), n(y + h));
    };
    auto circle = [&](float cx, float cy, float r) {
        Ellipse(dc, n(cx - r), n(cy - r), n(cx + r), n(cy + r));
    };
    auto bezier = [&](std::initializer_list<Pt> points) {
        std::vector<POINT> p;
        p.reserve(points.size());
        for (const auto &item : points)
            p.push_back(pt(item.x, item.y));
        PolyBezier(dc, p.data(), (DWORD)p.size());
    };

    switch (value) {
    case Icon::Folder:
        box(3.f, 7.5f, 18.f, 12.5f, 2.f);
        path({{3.f, 9.5f}, {3.f, 5.5f}, {8.5f, 5.5f}, {11.f, 7.5f}, {15.f, 7.5f}});
        break;
    case Icon::Back:
        line(19.f, 12.f, 5.f, 12.f);
        path({{12.f, 5.f}, {5.f, 12.f}, {12.f, 19.f}});
        break;
    case Icon::Forward:
        line(5.f, 12.f, 19.f, 12.f);
        path({{12.f, 5.f}, {19.f, 12.f}, {12.f, 19.f}});
        break;
    case Icon::Outline:
        // Modern document outline / TOC icon
        line(4.f, 6.f, 20.f, 6.f);
        line(8.5f, 12.f, 20.f, 12.f);
        line(12.5f, 18.f, 20.f, 18.f);
        circle(4.5f, 12.f, 1.1f);
        circle(8.5f, 18.f, 1.1f);
        break;
    case Icon::Search:
        circle(10.5f, 10.5f, 6.2f);
        line(15.5f, 15.5f, 20.5f, 20.5f);
        break;
    case Icon::Image:
        box(3.f, 4.f, 18.f, 16.f, 2.2f);
        circle(8.5f, 9.f, 1.8f);
        path({{3.5f, 17.f}, {8.5f, 11.5f}, {13.5f, 16.f}, {16.5f, 13.5f}, {20.5f, 17.f}});
        break;
    case Icon::Minus:
        line(5.f, 12.f, 19.f, 12.f);
        break;
    case Icon::Plus:
        line(5.f, 12.f, 19.f, 12.f);
        line(12.f, 5.f, 12.f, 19.f);
        break;
    case Icon::Sun:
        circle(12.f, 12.f, 4.f);
        line(12.f, 2.5f, 12.f, 5.f);
        line(12.f, 19.f, 12.f, 21.5f);
        line(2.5f, 12.f, 5.f, 12.f);
        line(19.f, 12.f, 21.5f, 12.f);
        line(5.3f, 5.3f, 7.f, 7.f);
        line(17.f, 17.f, 18.7f, 18.7f);
        line(5.3f, 18.7f, 7.f, 17.f);
        line(17.f, 7.f, 18.7f, 5.3f);
        break;
    case Icon::Moon:
        // Lucide-style graceful crescent
        bezier({{12.f, 3.2f}, {17.5f, 3.8f}, {20.8f, 9.f}, {20.8f, 13.5f}});
        bezier({{20.8f, 13.5f}, {20.5f, 18.2f}, {16.2f, 21.f}, {11.5f, 20.8f}});
        bezier({{11.5f, 20.8f}, {16.2f, 17.8f}, {17.f, 10.5f}, {12.f, 3.2f}});
        break;
    case Icon::Width:
        // Page width / horizontal expand
        line(3.5f, 5.f, 3.5f, 19.f);
        line(20.5f, 5.f, 20.5f, 19.f);
        line(6.5f, 12.f, 17.5f, 12.f);
        path({{9.5f, 9.f}, {6.5f, 12.f}, {9.5f, 15.f}});
        path({{14.5f, 9.f}, {17.5f, 12.f}, {14.5f, 15.f}});
        break;
    case Icon::Edit:
        // Lucide SquarePen
        path({{11.f, 4.f}, {5.5f, 4.f}, {4.f, 5.5f}, {4.f, 18.5f}, {5.5f, 20.f}, {18.5f, 20.f}, {20.f, 18.5f}, {20.f, 13.f}});
        path({{18.5f, 3.2f}, {20.8f, 5.5f}, {12.5f, 13.8f}, {9.5f, 14.5f}, {10.2f, 11.5f}, {18.5f, 3.2f}});
        break;
    case Icon::Book:
        line(12.f, 6.5f, 12.f, 20.f);
        bezier({{12.f, 6.5f}, {8.5f, 4.8f}, {5.2f, 5.f}, {3.5f, 6.f}});
        line(3.5f, 6.f, 3.5f, 18.8f);
        bezier({{3.5f, 18.8f}, {5.2f, 17.8f}, {8.5f, 17.8f}, {12.f, 20.f}});
        bezier({{12.f, 6.5f}, {15.5f, 4.8f}, {18.8f, 5.f}, {20.5f, 6.f}});
        line(20.5f, 6.f, 20.5f, 18.8f);
        bezier({{20.5f, 18.8f}, {18.8f, 17.8f}, {15.5f, 17.8f}, {12.f, 20.f}});
        break;
    case Icon::Save:
        path({{4.5f, 20.f}, {19.5f, 20.f}, {19.5f, 7.5f}, {16.5f, 4.5f}, {4.5f, 4.5f}, {4.5f, 20.f}});
        path({{8.f, 4.5f}, {8.f, 9.f}, {14.5f, 9.f}, {14.5f, 4.5f}});
        box(7.5f, 13.f, 9.f, 7.f, 1.2f);
        break;
    case Icon::Split:
        box(3.f, 4.5f, 18.f, 15.f, 2.2f);
        line(12.f, 4.5f, 12.f, 19.5f);
        break;
    case Icon::Prompt:
        path({{4.f, 4.5f}, {20.f, 4.5f}, {20.f, 16.f}, {11.5f, 16.f}, {7.f, 19.5f}, {7.f, 16.f}, {4.f, 16.f}, {4.f, 4.5f}});
        path({{7.5f, 8.5f}, {10.5f, 10.5f}, {7.5f, 12.5f}});
        line(12.5f, 12.5f, 16.5f, 12.5f);
        break;
    case Icon::Text:
        line(4.5f, 6.5f, 19.5f, 6.5f);
        line(12.f, 6.5f, 12.f, 18.5f);
        line(8.5f, 18.5f, 15.5f, 18.5f);
        break;
    case Icon::H1:
    case Icon::H2:
        line(3.5f, 5.5f, 3.5f, 18.5f);
        line(11.5f, 5.5f, 11.5f, 18.5f);
        line(3.5f, 12.f, 11.5f, 12.f);
        if (value == Icon::H1) {
            path({{15.5f, 10.5f}, {18.f, 8.5f}, {18.f, 18.5f}});
            line(15.5f, 18.5f, 20.5f, 18.5f);
        } else {
            path({{14.5f, 10.5f}, {16.5f, 8.8f}, {19.5f, 9.5f}, {20.f, 12.5f}, {14.5f, 18.5f}, {20.5f, 18.5f}});
        }
        break;
    case Icon::Bold:
        line(6.5f, 4.5f, 6.5f, 19.5f);
        bezier({{6.5f, 4.5f}, {13.5f, 4.f}, {15.5f, 7.f}, {14.f, 11.5f}});
        line(14.f, 11.5f, 6.5f, 11.5f);
        bezier({{6.5f, 11.5f}, {15.5f, 11.5f}, {17.2f, 15.5f}, {15.f, 19.5f}});
        line(15.f, 19.5f, 6.5f, 19.5f);
        break;
    case Icon::Italic:
        line(11.f, 5.f, 19.f, 5.f);
        line(5.f, 19.f, 13.f, 19.f);
        line(15.f, 5.f, 9.f, 19.f);
        break;
    case Icon::Bullet:
        circle(4.8f, 6.5f, 1.25f);
        line(9.5f, 6.5f, 20.f, 6.5f);
        circle(4.8f, 12.f, 1.25f);
        line(9.5f, 12.f, 20.f, 12.f);
        circle(4.8f, 17.5f, 1.25f);
        line(9.5f, 17.5f, 20.f, 17.5f);
        break;
    case Icon::Numbered:
        path({{3.5f, 5.5f}, {5.f, 4.8f}, {5.f, 8.f}});
        path({{3.5f, 10.8f}, {5.f, 10.2f}, {5.8f, 11.5f}, {3.5f, 13.5f}, {6.f, 13.5f}});
        path({{3.5f, 16.2f}, {5.8f, 16.2f}, {4.5f, 18.f}, {6.f, 19.5f}, {3.5f, 20.f}});
        line(10.f, 6.5f, 20.f, 6.5f);
        line(10.f, 12.f, 20.f, 12.f);
        line(10.f, 18.f, 20.f, 18.f);
        break;
    case Icon::Quote:
        box(3.5f, 6.5f, 6.f, 6.f, 1.f);
        bezier({{9.5f, 12.5f}, {9.5f, 16.f}, {7.f, 18.f}, {4.f, 18.5f}});
        box(13.5f, 6.5f, 6.f, 6.f, 1.f);
        bezier({{19.5f, 12.5f}, {19.5f, 16.f}, {17.f, 18.f}, {14.f, 18.5f}});
        break;
    case Icon::Code:
        path({{7.5f, 6.5f}, {2.5f, 12.f}, {7.5f, 17.5f}});
        path({{16.5f, 6.5f}, {21.5f, 12.f}, {16.5f, 17.5f}});
        line(14.f, 4.5f, 10.f, 19.5f);
        break;
    case Icon::Diagram:
        box(8.5f, 3.5f, 7.f, 5.f, 1.5f);
        box(2.5f, 15.5f, 7.f, 5.f, 1.5f);
        box(14.5f, 15.5f, 7.f, 5.f, 1.5f);
        line(12.f, 8.5f, 12.f, 12.f);
        line(6.f, 12.f, 18.f, 12.f);
        line(6.f, 12.f, 6.f, 15.5f);
        line(18.f, 12.f, 18.f, 15.5f);
        break;
    case Icon::Keyboard:
        box(2.5f, 5.5f, 19.f, 13.f, 2.5f);
        line(7.5f, 15.2f, 16.5f, 15.2f);
        line(5.5f, 9.f, 7.5f, 9.f);
        line(9.5f, 9.f, 11.5f, 9.f);
        line(13.5f, 9.f, 15.5f, 9.f);
        line(17.5f, 9.f, 18.5f, 9.f);
        line(5.5f, 12.f, 7.5f, 12.f);
        line(9.5f, 12.f, 11.5f, 12.f);
        line(13.5f, 12.f, 15.5f, 12.f);
        line(17.5f, 12.f, 18.5f, 12.f);
        break;
    case Icon::Trash:
        line(3.5f, 6.f, 20.5f, 6.f);
        path({{8.5f, 6.f}, {8.5f, 3.5f}, {15.5f, 3.5f}, {15.5f, 6.f}});
        path({{5.5f, 6.f}, {6.5f, 20.f}, {17.5f, 20.f}, {18.5f, 6.f}});
        line(10.f, 10.f, 10.f, 16.5f);
        line(14.f, 10.f, 14.f, 16.5f);
        break;
    case Icon::Copy:
    case Icon::CopyHide:
        path({{15.5f, 5.5f}, {15.5f, 3.5f}, {4.f, 3.5f}, {4.f, 15.f}, {6.f, 15.f}});
        box(7.5f, 7.5f, 12.5f, 13.f, 2.f);
        if (value == Icon::CopyHide)
            path({{10.5f, 14.f}, {13.5f, 17.f}, {17.5f, 11.5f}});
        break;
    case Icon::Check:
        path({{4.5f, 12.5f}, {9.5f, 17.5f}, {19.5f, 6.5f}});
        break;
    case Icon::Reset:
        path({{3.5f, 4.5f}, {3.5f, 9.5f}, {8.5f, 9.5f}});
        bezier({{3.5f, 9.5f}, {5.5f, 5.f}, {12.f, 3.5f}, {16.5f, 6.f}});
        bezier({{16.5f, 6.f}, {21.f, 9.5f}, {21.5f, 15.5f}, {18.f, 19.5f}});
        bezier({{18.f, 19.5f}, {14.5f, 22.f}, {8.f, 21.f}, {5.5f, 16.5f}});
        break;
    case Icon::Markdown:
        box(2.5f, 5.f, 19.f, 14.f, 2.5f);
        path({{5.5f, 15.f}, {5.5f, 9.f}, {8.5f, 12.f}, {11.5f, 9.f}, {11.5f, 15.f}});
        line(16.5f, 9.f, 16.5f, 15.f);
        path({{14.5f, 13.f}, {16.5f, 15.f}, {18.5f, 13.f}});
        break;
    default:
        break;
    }

    SelectObject(dc, oldBrush);
    SelectObject(dc, oldPen);
    DeleteObject(pen);
    int saved = SaveDC(target);
    SetStretchBltMode(target, HALFTONE);
    SetBrushOrgEx(target, 0, 0, nullptr);
    StretchBlt(target, rect.left + (rect.right - rect.left - size) / 2,
               rect.top + (rect.bottom - rect.top - size) / 2, size, size, dc, 0, 0, pixels, pixels, SRCCOPY);
    RestoreDC(target, saved);
    SelectObject(dc, oldBitmap);
    DeleteObject(bitmap);
    DeleteDC(dc);
}

void icon_face(HDC dc, RECT rect, HFONT font, Icon value, std::wstring_view label, const Palette &p,
               bool primary, bool checked, bool hot, bool pressed, bool disabled, bool focused, float scale) {
    auto bg = primary && !disabled ? (hot || pressed ? p.accentHover : p.accent)
              : checked            ? p.selected
              : pressed            ? p.pressed
              : hot                ? p.hover
                                   : p.background;
    auto fg = disabled ? p.subtle : primary ? p.accentText : checked ? p.accent : p.text;
    if (primary || checked || hot || pressed)
        rounded(dc, rect, bg, bg, (int)(8 * scale));
    else
        fill(dc, rect, bg);
    int size = (int)(16 * scale), offset = pressed ? 1 : 0;
    int x = rect.left + (rect.right - rect.left - size) / 2;
    if (!label.empty() && value != Icon::None) {
        SIZE extent{};
        auto old = SelectObject(dc, font);
        GetTextExtentPoint32W(dc, label.data(), (int)label.size(), &extent);
        SelectObject(dc, old);
        x = rect.left + (rect.right - rect.left - size - (int)(8 * scale) - extent.cx) / 2;
    }
    int y = rect.top + (rect.bottom - rect.top - size) / 2 + offset;
    icon(dc, value, {x, y, x + size, y + size}, fg, bg);
    if (!label.empty()) {
        RECT textRect = rect;
        if (value != Icon::None)
            textRect.left = x + size + (int)(8 * scale);
        OffsetRect(&textRect, 0, offset);
        text(dc, font, label, textRect, fg,
             DT_SINGLELINE | DT_VCENTER | DT_END_ELLIPSIS | DT_NOPREFIX |
                 (value == Icon::None ? DT_CENTER : DT_LEFT));
    }
    if (focused) {
        RECT focus = rect;
        InflateRect(&focus, -3, -3);
        SetTextColor(dc, fg);
        SetBkColor(dc, bg);
        DrawFocusRect(dc, &focus);
    }
}
} // namespace keep::ui
