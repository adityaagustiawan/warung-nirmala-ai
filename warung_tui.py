"""ASCII Town + Warung Nirmala Storefront Animation & TUI Renderer (zero dependencies)."""

import json
import os
import re
import shutil
import sys
import textwrap
import time

USE_COLOR = os.environ.get("NO_COLOR") is None
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCENE_WIDTH = 74


def _c(code: str, text: str) -> str:
    if not USE_COLOR:
        return text
    return f"\033[{code}m{text}\033[0m"


def bold(t: str) -> str:
    return _c("1", t)


def dim(t: str) -> str:
    return _c("2", t)


def amber(t: str) -> str:
    return _c("38;5;214", t)


def gold(t: str) -> str:
    return _c("38;5;220", t)


def coral(t: str) -> str:
    return _c("38;5;209", t)


def emerald(t: str) -> str:
    return _c("38;5;78", t)


def sky(t: str) -> str:
    return _c("38;5;117", t)


def night(t: str) -> str:
    return _c("38;5;67", t)


def cream(t: str) -> str:
    return _c("38;5;230", t)


def slate(t: str) -> str:
    return _c("38;5;245", t)


def cyan(t: str) -> str:
    return _c("38;5;81", t)


def _vis_len(text: str) -> int:
    return len(ANSI_RE.sub("", text))


def _fit(text: str, width: int = SCENE_WIDTH) -> str:
    """Pad an ANSI-styled line to exact visible width."""
    diff = width - _vis_len(text)
    if diff > 0:
        return text + (" " * diff)
    return text


def _place(canvas: list[str], col: int, sprite: str) -> None:
    """Blit sprite onto a 1D character row with wrap-free clipping."""
    for i, ch in enumerate(sprite):
        x = col + i
        if 0 <= x < len(canvas) and ch != " ":
            canvas[x] = ch


def render_town_frame(
    frame: int = 0,
    *,
    theme: str = "evening",
    cart_count: int = 0,
    celebrate: bool = False,
) -> str:
    """Render one pixel-aligned frame of Kota Nirmala + Warung Nirmala storefront."""
    w = SCENE_WIDTH

    # Sky layer: drifting clouds + moon/stars (evening) or sun/birds (day).
    sky1 = [" "] * w
    sky2 = [" "] * w

    c1 = (frame * 2) % (w + 14) - 7
    c2 = (frame * 2 + 34) % (w + 14) - 7
    _place(sky1, c1, ".-.")
    _place(sky2, c1 - 1, "(___)")
    _place(sky1, c2, ".--.")
    _place(sky2, c2 - 1, "(____)")

    if theme == "evening":
        sa = "*" if frame % 2 == 0 else "."
        sb = "." if frame % 2 == 0 else "*"
        for sx, sym in ((5, sa), (18, sb), (49, sa), (69, sb)):
            if sky1[sx] == " ":
                sky1[sx] = sym
        _place(sky1, 61, "( )")
        _place(sky2, 61, " ' ")
        sky_color = night
        celestial_tag = "MALAM"
    else:
        sun = "\\O/" if frame % 2 == 0 else "-O-"
        _place(sky1, 61, sun)
        bird = "v" if frame % 2 == 0 else "^"
        bx = w - ((frame * 3) % (w + 6))
        _place(sky2, bx, f"{bird} {bird}")
        sky_color = sky
        celestial_tag = "PAGI "

    # Animated kitchen steam rising from the warung chimney (exact 6 chars wide).
    steam_cycle = [
        ("  ~   ", " ( )  "),
        (" ~ ~  ", "  ) ( "),
        ("  s   ", " ~ ~  "),
        (" ( )  ", "  s   "),
    ]
    st_top, st_low = steam_cycle[frame % len(steam_cycle)]
    if cart_count > 0 or celebrate:
        st_top = "~ s ~ " if frame % 2 == 0 else "s ~ s "

    # Animated lantern, neon sign stars, host expression, and counter status (exact widths!).
    lamp = "(O)" if frame % 3 != 0 else "(o)"
    star = "*" if frame % 2 == 0 else "+"
    if celebrate:
        host = "\\(^o^)/"
        counter = "== HIDANGAN SIAP! =="
    elif cart_count > 0:
        host = "(o_o)!" if frame % 2 == 0 else "(^_^)~"
        counter = f"== MASAK ({cart_count} ITEM) =="
    else:
        host = "(^_^)/" if frame % 4 < 2 else " (^_^)"
        counter = "== MONGGO MAMPIR =="

    # Exact 74-column town architecture rows:
    # Left (20) + Center Warung (32) + Right (22) = 74 cols!
    r_roof1 = (
        slate("    /\\              ")               # 20
        + cream(st_top)                               # 6
        + amber(" ____________________     ")          # 26 -> center=32
        + slate("      ___      /\\     ")             # 22
    )
    r_roof2 = (
        slate("   /  \\    ")                         # 11
        + emerald(" /\\  ")                           # 5
        + slate("    ")                               # 4 -> left=20
        + cream(st_low)                               # 6
        + amber("/") + coral("/_/_/_/_/_/_/_/_/_/_/") + amber("\\   ")  # 26 -> center=32
        + slate("    /   \\    /  \\    ")            # 22
    )
    r_sign = (
        slate("  |TOKO|   ")                          # 11
        + emerald("/  \\ ")                           # 5
        + gold(lamp) + slate(" ")                     # 4 -> left=20
        + amber("   | ")                             # 5
        + gold(bold(f"{star} WARUNG NIRMALA {star}")) # 18
        + amber(" |      ")                           # 9 -> center=32 (wait: 5+18+9=32!)
        + slate("   | POS |  |HOME|    ")             # 22
    )
    r_shop1 = (
        slate("  | [] |   ")                          # 11
        + emerald(" ||  ")                            # 5
        + slate(" |  ")                               # 4 -> left=20
        + amber("   | ")                             # 5
        + emerald("[BUKA]") + cream(f"  {host:<7}   ") # 6+12=18
        + amber(" |      ")                           # 9 -> center=32
        + slate("   | [ ] |  | [] |    ")             # 22
    )
    r_shop2 = (
        slate("  |____|   ")                          # 11
        + emerald(" ||  ")                            # 5
        + slate(" |  ")                               # 4 -> left=20
        + amber("   |")                               # 4
        + coral(f"{counter:^20}")                     # 20
        + amber("|      ")                            # 7 -> wait 4+20+8=32!
        + slate("    |_____|  |____|    ")            # 23 -> let's align exact!
    )
    # Fix exact column alignment of r_sign, r_shop1, r_shop2, r_base:
    r_sign = (
        slate("  |TOKO|   ")                          # 11
        + emerald("/  \\ ")                           # 5
        + gold(lamp) + slate(" ")                     # 4 -> 20
        + amber("   | ")                             # 5
        + gold(bold(f"{star} WARUNG NIRMALA {star}")) # 18
        + amber(" |    ")                             # 7 -> 30
        + slate("     | POS |  |HOME|    ")           # 24 -> total 74!
    )
    r_shop1 = (
        slate("  | [] |   ")                          # 11
        + emerald(" ||  ")                            # 5
        + slate(" |  ")                               # 4 -> 20
        + amber("   | ")                             # 5
        + emerald("[BUKA]") + cream(f"  {host:<7}   ") # 18
        + amber(" |    ")                             # 7 -> 30
        + slate("     | [ ] |  | [] |    ")           # 24 -> total 74!
    )
    r_shop2 = (
        slate("  |____|   ")                          # 11
        + emerald(" ||  ")                            # 5
        + slate(" |  ")                               # 4 -> 20
        + amber("   |")                               # 4
        + coral(f"{counter:^20}")                     # 20
        + amber("|    ")                              # 6 -> 30
        + slate("     |_____|  |____|    ")           # 24 -> total 74!
    )
    r_base = (
        emerald("~~") + slate("|____|") + emerald("~~~") + slate("_") + emerald("||") + slate("_~|~") # 19
        + emerald("~")                                # 1 -> 20
        + amber("   |__|") + gold(" [::]  [::] ") + amber("|__|   ") # 7+12+7=26? wait 7+12+8=27 -> make 30!
    )
    r_base = (
        emerald("~~") + slate("|____|") + emerald("~~~") + emerald("_||_") + emerald("~") + slate("|") + emerald("~~") # 2+6+3+4+1+1+2 = 19
        + emerald("~")                                # 20
        + amber("   |__|") + gold("  [::]  [::]  ") + amber("|__|  ") # 7+14+6 = 27 -> wait 30:
    )
    r_base = (
        emerald("~~") + slate("|____|") + emerald("~~~") + emerald("_||_") + emerald("~") + slate("|") + emerald("~~~") # 20
        + amber("   |__|") + gold(" [::]    [::] ") + amber("|__|    ") # 7+14+8=29 -> 30:
    )
    r_base = (
        emerald("~~") + slate("|____|") + emerald("~~~") + emerald("_||_") + emerald("~") + slate("|") + emerald("~~~") # 20
        + amber("   |__|") + gold(" [::]  [::] ") + amber("|__|    ") # 7+12+8 = 27 -> let's use exact 22-char warung box:
    )
    # Re-align warung box cleanly: cols 23..44 (22 chars: '|' + 20 inner + '|'):
    r_roof1 = (
        slate("    /\\                 ")            # 23
        + cream(st_top) + amber("________________      ") # 6+16+6=28 -> 51
        + slate("   ___      /\\         ")          # 23 -> 74
    )
    r_roof2 = (
        slate("   /  \\    ") + emerald(" /\\  ") + slate("       ") # 11+5+7=23
        + amber("/") + coral("/_/_/_/_/_/_/_/_/_/_/") + amber("\\    ") # 1+20+5=26? 22+5=27 -> 50
        + slate("  /   \\    /  \\        ")          # 23 -> wait 23+27+24=74!
    )
    # Cleanest: build Left(22) + Center(24) + Right(28) = 74!
    # Center 24 chars:
    #   roof1: " " + st_top(6) + "________________ " -> 24
    #   roof2: "/" + "/_/_/_/_/_/_/_/_/_/_/_" + "\\" -> 24
    #   sign : "| " + "* WARUNG NIRMALA *" (18) + "   |" -> wait 2+20+2=24!
    sign_inner = f" {star} WARUNG NIRMALA {star} "  # exact 20 chars!
    shop1_inner = f" [BUKA]   {host:<7}   "         # 10 + 7 + 3 = 20 chars!
    shop2_inner = f"{counter:^20}"                  # exact 20 chars!
    base_inner = " [::]    [::] "                  # 14 chars -> "|__|" + 14 + "|__|" = 22? 4+14+4=22 -> +2 spaces = 24!

    r_roof1 = (
        slate("    /\\                ")             # 22
        + cream(st_top) + amber("________________  ")  # 6+16+2=24
        + slate("      ___      /\\           ")      # 28 -> 74
    )
    r_roof2 = (
        slate("   /  \\    ") + emerald(" /\\  ") + slate("      ") # 11+5+6=22
        + amber("/") + coral("/_/_/_/_/_/_/_/_/_/_/_") + amber("\\") # 1+22+1=24
        + slate("     /   \\    /  \\          ")     # 28 -> 74
    )
    r_sign = (
        slate("  |TOKO|   ") + emerald("/  \\ ") + gold(lamp) + slate("   ") # 11+5+3+3=22
        + amber(" |") + gold(bold(sign_inner)) + amber("| ")                # 2+20+2=24
        + slate("    | POS |  |HOME|         ")                               # 28 -> 74
    )
    r_shop1 = (
        slate("  | [] |   ") + emerald(" ||  ") + slate(" |    ")             # 11+5+6=22
        + amber(" |") + emerald(" [BUKA]   ") + cream(f"{host:<7}   ") + amber("| ") # 2+10+10+2=24
        + slate("    | [ ] |  | [] |         ")                               # 28 -> 74
    )
    r_shop2 = (
        slate("  |____|   ") + emerald(" ||  ") + slate(" |    ")             # 11+5+6=22
        + amber(" |") + coral(shop2_inner) + amber("| ")                      # 2+20+2=24
        + slate("    |_____|  |____|         ")                               # 28 -> 74
    )
    r_base = (
        emerald("~~") + slate("|____|") + emerald("~~~_||_~") + slate("|") + emerald("~~~~") # 2+6+8+1+4=21 -> +1=22
        + emerald("~")
        + amber(" |__|") + gold(base_inner) + amber("|__| ")                  # 5+14+5=24
        + emerald("~~~~") + slate("|_____|") + emerald("~~") + slate("|____|") + emerald("~~~~~~~~~") # 4+7+2+6+9=28 -> 74
    )

    # Animated town road with scooter & pedestrian!
    road_top = slate("=" * w)
    road_mid = list(" " * w)
    for x in range(frame % 4, w, 6):
        _place(road_mid, x, "---")
    scooter_x = (frame * 3) % (w + 12) - 6
    scooter = "_o/=>" if frame % 2 == 0 else "_o\\=>"
    _place(road_mid, scooter_x, scooter)
    walker_x = w - ((frame * 2 + 22) % (w + 10)) + 4
    walker = "o/|\\" if frame % 2 == 0 else "o/<\\"
    if abs(walker_x - scooter_x) > 8:
        _place(road_mid, walker_x, walker)
    road_bot = slate("-" * w)

    title_left = "  * KOTA NIRMALA -- WARUNG NIRMALA AI"
    title_right = f"[{celestial_tag}]  "
    title_gap = " " * max(1, w - len(title_left) - len(title_right))

    rows = [
        amber("╭" + "─" * w + "╮"),
        amber("│") + gold(bold(title_left)) + title_gap + slate(title_right) + amber("│"),
        amber("├" + "─" * w + "┤"),
        amber("│") + _fit(sky_color("".join(sky1)), w) + amber("│"),
        amber("│") + _fit(sky_color("".join(sky2)), w) + amber("│"),
        amber("│") + _fit(r_roof1, w) + amber("│"),
        amber("│") + _fit(r_roof2, w) + amber("│"),
        amber("│") + _fit(r_sign, w) + amber("│"),
        amber("│") + _fit(r_shop1, w) + amber("│"),
        amber("│") + _fit(r_shop2, w) + amber("│"),
        amber("│") + _fit(r_base, w) + amber("│"),
        amber("│") + _fit(road_top, w) + amber("│"),
        amber("│") + _fit(cyan("".join(road_mid)), w) + amber("│"),
        amber("│") + _fit(road_bot, w) + amber("│"),
        amber("╰" + "─" * w + "╯"),
    ]
    return "\n".join(rows)


def render_status_bar(
    *,
    mode_label: str,
    lang_label: str,
    member_label: str,
    budget_label: str,
    cart_label: str,
) -> str:
    """Compact HUD bar directly below the town scene."""
    w = SCENE_WIDTH
    line1 = f" Mode: {mode_label}  |  Lang: {lang_label}  |  Member: {member_label}"
    line2 = f" Budget: {budget_label}  |  Cart: {cart_label}"
    cmds = " /town  /theme  /menu  /members  /cart  /demo  /reset  /mode  /quit"

    def _pad(s: str) -> str:
        return s[:w].ljust(w)

    return "\n".join(
        [
            slate("╭" + "─" * w + "╮"),
            slate("│") + cyan(_pad(line1)) + slate("│"),
            slate("│") + emerald(_pad(line2)) + slate("│"),
            slate("│") + dim(_pad(cmds)) + slate("│"),
            slate("╰" + "─" * w + "╯"),
        ]
    )


def render_agent_card(
    *,
    language_name: str,
    thoughts: list[str],
    tool_calls: list[dict],
    answer: str,
    is_receipt: bool = False,
) -> str:
    """Render an agent response inside a clean rounded TUI card (exact column alignment)."""
    term_w = shutil.get_terminal_size((80, 24)).columns
    w = max(62, min(SCENE_WIDTH, term_w - 4))
    inner = w - 2

    border_fn = gold if is_receipt else amber
    header_text = " * STRUK WARUNG NIRMALA * " if is_receipt else f" * WARUNG NIRMALA AI  |  {language_name} "
    pad_right = max(0, w - len(header_text) - 1)
    top = border_fn("╭─") + gold(bold(header_text)) + border_fn("─" * pad_right + "╮")
    bot = border_fn("╰" + "─" * w + "╯")

    body_lines: list[str] = []

    for th in thoughts:
        for seg in textwrap.wrap(f"[Thought] {th}", width=inner):
            body_lines.append(slate(seg.ljust(inner)))

    for tc in tool_calls:
        raw = f"[Tool] {tc['name']}({json.dumps(tc['args'], ensure_ascii=False)})"
        for seg in textwrap.wrap(raw, width=inner):
            body_lines.append(cyan(seg.ljust(inner)))

    if thoughts or tool_calls:
        body_lines.append(slate("─" * inner))

    for paragraph in answer.splitlines():
        if not paragraph.strip():
            body_lines.append(" " * inner)
            continue
        indent = len(paragraph) - len(paragraph.lstrip(" "))
        wrapped = textwrap.wrap(
            paragraph.strip(),
            width=max(20, inner - indent),
            subsequent_indent=" " * (indent + 2),
        )
        for idx, seg in enumerate(wrapped):
            line_text = (" " * indent + seg) if idx == 0 else seg
            if is_receipt or line_text.lstrip().startswith(
                ("Total", "Subtotal", "Kupon", "Coupon", "Final", "Poin", "Points")
            ):
                body_lines.append(gold(line_text.ljust(inner)))
            else:
                body_lines.append(cream(line_text.ljust(inner)))

    framed = [top]
    for bl in body_lines:
        framed.append(border_fn("│ ") + bl + border_fn(" │"))
    framed.append(bot)
    return "\n".join(framed)


def render_members_table(members: list[dict]) -> str:
    """Styled Unicode table of Nirmala Members."""
    w = SCENE_WIDTH
    top = amber("╭" + "─" * w + "╮")
    hdr = amber("│") + gold(bold(f"  {'ID':<8} {'Member Name':<22} {'Points':>8} {'Visits':>8}   {'Joined':<12}".ljust(w))) + amber("│")
    sep = amber("├" + "─" * w + "┤")
    bot = amber("╰" + "─" * w + "╯")
    rows = [top, hdr, sep]
    for m in members:
        line = f"  {m['member_id']:<8} {m['name']:<22} {m['points_balance']:>5} pt {len(m['transactions']):>5}x     {m['joined']:<12}"
        rows.append(amber("│") + cream(line[:w].ljust(w)) + amber("│"))
    rows.append(bot)
    return "\n".join(rows)


def is_interactive_tty() -> bool:
    return sys.stdout.isatty() and sys.stdin.isatty()


def play_town_animation(
    *,
    frames: int = 12,
    delay: float = 0.12,
    theme: str = "evening",
    cart_count: int = 0,
    celebrate: bool = False,
    clear_screen: bool = True,
) -> int:
    """Play a smooth ASCII animation of Kota Nirmala & Warung Nirmala storefront."""
    if not is_interactive_tty():
        print(render_town_frame(0, theme=theme, cart_count=cart_count, celebrate=celebrate))
        return 1

    try:
        sys.stdout.write("\033[?25l")  # hide cursor during animation
        for f in range(frames):
            if clear_screen:
                sys.stdout.write("\033[2J\033[H")
            elif f > 0:
                sys.stdout.write("\033[15A\r")
            sys.stdout.write(
                render_town_frame(f, theme=theme, cart_count=cart_count, celebrate=celebrate) + "\n"
            )
            sys.stdout.flush()
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h")  # always restore cursor
        sys.stdout.flush()
    return frames


def play_thinking_spinner(
    label: str = "Warung Nirmala sedang menyiapkan jawaban",
    steps: int = 6,
    delay: float = 0.06,
) -> None:
    """Short animated cooking/thinking spinner before displaying the agent card."""
    if not is_interactive_tty():
        return
    icons = ["| ~", "/ s", "- ~", "\\ s", "| ~", "/ s"]
    try:
        for i in range(steps):
            sys.stdout.write(f"\r  {amber(icons[i % len(icons)])} {slate(label)}...")
            sys.stdout.flush()
            time.sleep(delay)
        sys.stdout.write("\r" + " " * (len(label) + 18) + "\r")
        sys.stdout.flush()
    except KeyboardInterrupt:
        sys.stdout.write("\r")
        sys.stdout.flush()
