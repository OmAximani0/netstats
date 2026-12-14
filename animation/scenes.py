"""ManimGL (3b1b/manim) explanation scenes for the NetStats project."""

import math
from typing import List, Tuple

from manimlib import (
    DOWN,
    LEFT,
    ORIGIN,
    PI,
    RIGHT,
    TAU,
    UP,
    AnimationGroup,
    Arc,
    Arrow,
    Circle,
    Dot,
    FadeIn,
    FadeOut,
    GrowArrow,
    Indicate,
    LaggedStart,
    Line,
    RoundedRectangle,
    Scene,
    ShowCreation,
    Text,
    Transform,
    VGroup,
    VMobject,
)

from animation.theme import (
    BORDER_MUTED,
    COLOR_ALERT,
    COLOR_BRIDGE,
    COLOR_ICMP,
    COLOR_KERNEL,
    COLOR_OTHER,
    COLOR_RX,
    COLOR_TCP,
    COLOR_TX,
    COLOR_UDP,
    COLOR_USER,
    FONT_MONO,
    FONT_SANS,
    PANEL_DARK,
    PANEL_FILL,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    make_boundary_line,
    make_box,
    make_callout,
    make_code_card,
    make_counter_row,
    make_header,
    make_packet,
)


from animation.voiceover import is_voice_enabled, synthesize_clip


class NetStatsBaseScene(Scene):
    """Base scene providing all modular NetStats explainer chapters."""

    def _speak(self, text: str) -> Tuple[float, float]:
        """Queue an AI voiceover clip at the current timeline position."""
        start_time = self.get_time()
        if not is_voice_enabled():
            return start_time, 0.0

        clip_path, duration = synthesize_clip(text)
        self.add_sound(str(clip_path))
        return start_time, duration

    def _wait_for_speech(
        self,
        start_time: float,
        duration: float,
        pad: float = 0.35,
        silent_wait: float = 0.8,
    ) -> None:
        """Wait until the active narration clip finishes, keeping audio and visuals in sync."""
        if duration <= 0.0:
            if silent_wait > 0.0:
                self.wait(silent_wait)
            return

        remaining = (start_time + duration + pad) - self.get_time()
        if remaining > 0.05:
            self.wait(remaining)

    def _clear_stage(self) -> None:
        removable = [m for m in list(self.mobjects) if m is not self.frame]
        if removable:
            self.play(*[FadeOut(m) for m in removable], run_time=0.6)
            self.remove(*removable)

    def _swap_callout(self, current: VGroup, text: str, accent_color: str = COLOR_RX) -> VGroup:
        new_callout = make_callout(text, accent_color=accent_color)
        self.play(FadeOut(current, run_time=0.22))
        self.play(FadeIn(new_callout, run_time=0.25))
        return new_callout

    # ------------------------------------------------------------------
    # Chapter 1: Big Picture (User Space vs Kernel Space)
    # ------------------------------------------------------------------
    def play_intro(self) -> None:
        header = make_header(
            "Chapter 1  |  Big Picture",
            "What Is NetStats?",
            "A live traffic counter and speedometer built inside the Linux kernel",
        )
        callout = make_callout(
            "Regular apps live in User Space — NetStats plugs directly into Kernel Space to see every packet.",
            accent_color=COLOR_KERNEL,
        )
        t0, d0 = self._speak(
            "NetStats is like a live traffic counter and speedometer for your Linux machine. "
            "Normal apps like web browsers and Python servers live in User Space."
        )
        self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(callout, shift=UP * 0.2), run_time=0.8)

        boundary = make_boundary_line(y=0.15)
        self.play(ShowCreation(boundary), run_time=0.7)

        # User space boxes
        user_label = Text("USER SPACE (Normal Apps)", font=FONT_MONO, font_size=14, color=COLOR_USER)
        user_label.move_to(LEFT * 4.5 + UP * 2.15)

        browser_box = make_box(
            "Web Dashboard",
            "Live HTML5 Canvas Charts",
            width=3.3,
            height=1.15,
            stroke_color=COLOR_USER,
            title_color=COLOR_RX,
        ).move_to(LEFT * 4.0 + UP * 1.25)

        backend_box = make_box(
            "Python Backend",
            "HTTP REST API (:8080)",
            width=3.3,
            height=1.15,
            stroke_color=COLOR_USER,
            title_color=TEXT_PRIMARY,
        ).move_to(UP * 1.25)

        cli_box = make_box(
            "C CLI Debugger",
            "tools/netstats_cli",
            width=3.3,
            height=1.15,
            stroke_color=COLOR_USER,
            title_color=TEXT_PRIMARY,
            mono_subtitle=True,
        ).move_to(RIGHT * 4.0 + UP * 1.25)

        self.play(
            FadeIn(user_label),
            LaggedStart(
                FadeIn(browser_box, shift=DOWN * 0.15),
                FadeIn(backend_box, shift=DOWN * 0.15),
                FadeIn(cli_box, shift=DOWN * 0.15),
                lag_ratio=0.18,
            ),
            run_time=1.0,
        )
        self._wait_for_speech(t0, d0, silent_wait=0.3)

        # Kernel space container
        t1, d1 = self._speak(
            "To measure network traffic at full speed, NetStats loads a tiny plugin called netstats dot k o "
            "directly into Kernel Space, right beside the Linux network stack."
        )
        kernel_bg = RoundedRectangle(
            width=12.0,
            height=2.25,
            corner_radius=0.20,
            fill_color=PANEL_DARK,
            fill_opacity=0.92,
            stroke_color=COLOR_KERNEL,
            stroke_width=2.4,
        ).move_to(DOWN * 1.45)

        kernel_label = Text("KERNEL SPACE (Linux OS Core)", font=FONT_MONO, font_size=14, color=COLOR_KERNEL)
        kernel_label.move_to(kernel_bg.get_top() + DOWN * 0.24 + LEFT * 4.15)

        nic_box = make_box(
            "Network Stack",
            "IPv4 Traffic",
            width=2.8,
            height=1.15,
            stroke_color=BORDER_MUTED,
        ).move_to(LEFT * 4.0 + DOWN * 1.55)

        module_box = make_box(
            "netstats.ko",
            "Custom Kernel Module",
            width=3.6,
            height=1.25,
            stroke_color=COLOR_KERNEL,
            fill_color=PANEL_FILL,
            title_color=COLOR_KERNEL,
        ).move_to(DOWN * 1.55)

        dev_box = make_box(
            "/dev/netstats",
            "Character Device",
            width=2.8,
            height=1.15,
            stroke_color=COLOR_BRIDGE,
            title_color=COLOR_BRIDGE,
            mono_subtitle=False,
        ).move_to(RIGHT * 4.0 + DOWN * 1.55)

        arr_k1 = Arrow(nic_box.get_right(), module_box.get_left(), buff=0.12, stroke_color=COLOR_RX)
        arr_k2 = Arrow(module_box.get_right(), dev_box.get_left(), buff=0.12, stroke_color=COLOR_BRIDGE)

        self.play(
            FadeIn(kernel_bg),
            FadeIn(kernel_label),
            FadeIn(nic_box),
            FadeIn(module_box),
            FadeIn(dev_box),
            GrowArrow(arr_k1),
            GrowArrow(arr_k2),
            run_time=1.1,
        )

        # Animate packets zipping through the kernel module
        pkt1 = make_packet("TCP", "1420B").move_to(nic_box.get_center())
        pkt2 = make_packet("UDP", "512B").move_to(nic_box.get_center())
        self.play(FadeIn(pkt1, scale=0.8), run_time=0.3)
        self.play(pkt1.animate.move_to(module_box.get_center()), run_time=0.65)
        self.play(Indicate(module_box, color=COLOR_KERNEL, scale_factor=1.05), FadeOut(pkt1), run_time=0.45)

        self.play(FadeIn(pkt2, scale=0.8), run_time=0.25)
        self.play(pkt2.animate.move_to(module_box.get_center()), run_time=0.55)
        self.play(Indicate(module_box, color=COLOR_RX, scale_factor=1.05), FadeOut(pkt2), run_time=0.4)

        callout = self._swap_callout(
            callout,
            "Because netstats.ko runs inside Linux itself, it inspects every IPv4 packet with near-zero overhead.",
            accent_color=COLOR_RX,
        )
        self._wait_for_speech(t1, d1, silent_wait=1.2)

    # ------------------------------------------------------------------
    # Chapter 2: Kernel Lifecycle & Netfilter Hooks
    # ------------------------------------------------------------------
    def play_kernel_hooks(self) -> None:
        header = make_header(
            "Chapter 2  |  Kernel Module Core",
            "Traffic Watchers (Netfilter Hooks)",
            "netstats_main.c starts 4 subsystems; netstats_netfilter.c watches every IPv4 packet",
        )
        callout = make_callout(
            "On module load (insmod), netstats_main.c initializes counters, /dev/netstats, hooks, and the timer.",
            accent_color=COLOR_KERNEL,
        )
        t0, d0 = self._speak(
            "When you load the module, netstats main starts four subsystems in order: "
            "the counters, the character device, the Netfilter hooks, and the sampling timer."
        )
        self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(callout, shift=UP * 0.2), run_time=0.7)

        # Top init strip (netstats_main.c)
        init_steps = [
            ("1. Stats", "atomic64_t", COLOR_KERNEL),
            ("2. Device", "/dev/netstats", COLOR_BRIDGE),
            ("3. Hooks", "LOCAL_IN / OUT", COLOR_RX),
            ("4. Timer", "1000 ms tick", COLOR_TX),
        ]
        init_boxes = VGroup(
            *[
                make_box(
                    t,
                    s,
                    width=2.55,
                    height=0.82,
                    stroke_color=c,
                    title_color=c,
                    title_size=17,
                    subtitle_size=13,
                    mono_subtitle=True,
                )
                for t, s, c in init_steps
            ]
        ).arrange(RIGHT, buff=0.48)
        init_boxes.move_to(UP * 1.75)

        init_arrows = VGroup(
            *[
                Arrow(
                    init_boxes[i].get_right(),
                    init_boxes[i + 1].get_left(),
                    buff=0.08,
                    stroke_color=TEXT_MUTED,
                )
                for i in range(3)
            ]
        )

        self.play(
            LaggedStart(*[FadeIn(b, shift=RIGHT * 0.15) for b in init_boxes], lag_ratio=0.2),
            LaggedStart(*[GrowArrow(a) for a in init_arrows], lag_ratio=0.2),
            run_time=1.2,
        )
        self.play(Indicate(init_boxes[2], color=COLOR_RX, scale_factor=1.08), run_time=0.5)
        self._wait_for_speech(t0, d0, silent_wait=0.3)

        # Highway tollbooth metaphor
        t1, d1 = self._speak(
            "Think of Netfilter hooks like invisible tollbooths on the incoming and outgoing highway ramps. "
            "As every IPv4 packet flies by, the hook glances at its protocol and byte size, "
            "then immediately waves it through without slowing it down."
        )
        callout = self._swap_callout(
            callout,
            "Think of Netfilter hooks as invisible tollbooths on the incoming (RX) and outgoing (TX) highway ramps.",
            accent_color=COLOR_RX,
        )

        nic_node = make_box(
            "Network",
            "NIC / Loopback",
            width=2.3,
            height=2.6,
            stroke_color=BORDER_MUTED,
            title_size=20,
        ).move_to(LEFT * 5.0 + DOWN * 0.75)

        app_node = make_box(
            "Local Sockets",
            "Linux Apps",
            width=2.3,
            height=2.6,
            stroke_color=BORDER_MUTED,
            title_size=20,
        ).move_to(RIGHT * 5.0 + DOWN * 0.75)

        rx_hook = make_box(
            "NF_INET_LOCAL_IN",
            "Incoming Watcher (RX)",
            width=3.5,
            height=1.05,
            stroke_color=COLOR_RX,
            title_color=COLOR_RX,
            title_size=17,
            subtitle_size=14,
        ).move_to(UP * 0.05)

        tx_hook = make_box(
            "NF_INET_LOCAL_OUT",
            "Outgoing Watcher (TX)",
            width=3.5,
            height=1.05,
            stroke_color=COLOR_TX,
            title_color=COLOR_TX,
            title_size=17,
            subtitle_size=14,
        ).move_to(DOWN * 1.55)

        rx_in_arr = Arrow(
            nic_node.get_right() + UP * 0.80,
            rx_hook.get_left(),
            buff=0.10,
            stroke_color=COLOR_RX,
        )
        rx_out_arr = Arrow(
            rx_hook.get_right(),
            app_node.get_left() + UP * 0.80,
            buff=0.10,
            stroke_color=COLOR_RX,
        )
        tx_in_arr = Arrow(
            app_node.get_left() + DOWN * 0.80,
            tx_hook.get_right(),
            buff=0.10,
            stroke_color=COLOR_TX,
        )
        tx_out_arr = Arrow(
            tx_hook.get_left(),
            nic_node.get_right() + DOWN * 0.80,
            buff=0.10,
            stroke_color=COLOR_TX,
        )

        self.play(
            FadeIn(nic_node),
            FadeIn(app_node),
            FadeIn(rx_hook),
            FadeIn(tx_hook),
            GrowArrow(rx_in_arr),
            GrowArrow(rx_out_arr),
            GrowArrow(tx_in_arr),
            GrowArrow(tx_out_arr),
            run_time=1.0,
        )

        # Animate packets passing through hooks and getting waved through (NF_ACCEPT)
        accept_badge = Text(
            "peek(iph->protocol, skb->len)  ->  NF_ACCEPT",
            font=FONT_MONO,
            font_size=15,
            color=COLOR_KERNEL,
            weight="BOLD",
        ).move_to(DOWN * 0.75)

        self.play(FadeIn(accept_badge), run_time=0.4)

        rx_pkt = make_packet("TCP", "1420B").move_to(nic_node.get_right() + UP * 0.80 + LEFT * 0.2)
        tx_pkt = make_packet("UDP", "512B").move_to(app_node.get_left() + DOWN * 0.80 + RIGHT * 0.2)
        rx_pkt2 = make_packet("ICMP", "64B").move_to(nic_node.get_right() + UP * 0.80 + LEFT * 0.2)

        self.play(FadeIn(rx_pkt), FadeIn(tx_pkt), run_time=0.3)
        self.play(
            rx_pkt.animate.move_to(rx_hook.get_center() + UP * 0.02),
            tx_pkt.animate.move_to(tx_hook.get_center() + DOWN * 0.02),
            run_time=0.75,
        )
        self.play(
            Indicate(rx_hook, color=COLOR_TCP, scale_factor=1.05),
            Indicate(tx_hook, color=COLOR_UDP, scale_factor=1.05),
            Indicate(accept_badge, color=COLOR_KERNEL, scale_factor=1.06),
            run_time=0.5,
        )
        self.play(
            rx_pkt.animate.move_to(app_node.get_left() + UP * 0.80),
            tx_pkt.animate.move_to(nic_node.get_right() + DOWN * 0.80),
            run_time=0.7,
        )
        self.play(FadeOut(rx_pkt), FadeOut(tx_pkt), FadeIn(rx_pkt2), run_time=0.35)
        self.play(rx_pkt2.animate.move_to(rx_hook.get_center()), run_time=0.55)
        self.play(Indicate(rx_hook, color=COLOR_ICMP, scale_factor=1.05), run_time=0.35)
        self.play(rx_pkt2.animate.move_to(app_node.get_left() + UP * 0.80), run_time=0.55)
        self.play(FadeOut(rx_pkt2), run_time=0.25)

        callout = self._swap_callout(
            callout,
            "Every packet's protocol & byte length are recorded, then immediately waved through (NF_ACCEPT).",
            accent_color=COLOR_KERNEL,
        )
        self._wait_for_speech(t1, d1, silent_wait=1.2)

    # ------------------------------------------------------------------
    # Chapter 3: Concurrency-Safe Atomic Counters
    # ------------------------------------------------------------------
    def play_atomic_counters(self) -> None:
        header = make_header(
            "Chapter 3  |  Thread-Safe Counting",
            "Atomic Tally Clickers (atomic64_t)",
            "netstats_stats.c counts packets safely across multiple CPU cores at once",
        )
        callout = make_callout(
            "Multiple CPU cores handle packets simultaneously — atomic64_t guarantees zero lost counts.",
            accent_color=COLOR_KERNEL,
        )
        t0, d0 = self._speak(
            "Modern CPUs process packets on multiple cores at the exact same time. "
            "To avoid race conditions without heavy locks, NetStats uses atomic sixty-four-bit counters."
        )
        self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(callout, shift=UP * 0.2), run_time=0.7)

        # Left: CPU Cores
        cpu0 = make_box(
            "CPU Core 0",
            "Handling RX TCP",
            width=2.6,
            height=1.15,
            stroke_color=COLOR_RX,
            title_color=COLOR_RX,
        ).move_to(LEFT * 4.7 + UP * 0.95)

        cpu1 = make_box(
            "CPU Core 1",
            "Handling TX UDP",
            width=2.6,
            height=1.15,
            stroke_color=COLOR_TX,
            title_color=COLOR_TX,
        ).move_to(LEFT * 4.7 + DOWN * 1.05)

        # Center: Directional Atomic Counters
        dir_title = Text("Directional (atomic64_t)", font=FONT_MONO, font_size=16, color=COLOR_KERNEL, weight="BOLD")
        row_rx_p = make_counter_row("rx_packets", "100", COLOR_RX, width=3.9)
        row_tx_p = make_counter_row("tx_packets", "80", COLOR_TX, width=3.9)
        row_rx_b = make_counter_row("rx_bytes", "142,000", COLOR_RX, width=3.9)
        row_tx_b = make_counter_row("tx_bytes", "96,000", COLOR_TX, width=3.9)
        dir_panel = VGroup(dir_title, row_rx_p, row_tx_p, row_rx_b, row_tx_b).arrange(DOWN, buff=0.14)
        dir_panel.move_to(LEFT * 0.35 + DOWN * 0.05)

        # Right: Protocol Breakdown Counters
        proto_title = Text("Protocol Buckets", font=FONT_MONO, font_size=16, color=COLOR_BRIDGE, weight="BOLD")
        row_tcp = make_counter_row("TCP", "110 pkts", COLOR_TCP, width=3.6)
        row_udp = make_counter_row("UDP", "52 pkts", COLOR_UDP, width=3.6)
        row_icmp = make_counter_row("ICMP", "14 pkts", COLOR_ICMP, width=3.6)
        row_other = make_counter_row("OTHER", "4 pkts", COLOR_OTHER, width=3.6)
        proto_panel = VGroup(proto_title, row_tcp, row_udp, row_icmp, row_other).arrange(DOWN, buff=0.14)
        proto_panel.move_to(RIGHT * 4.2 + DOWN * 0.05)

        arr_c0 = Arrow(cpu0.get_right(), dir_panel.get_left() + UP * 0.55, buff=0.15, stroke_color=COLOR_RX)
        arr_c1 = Arrow(cpu1.get_right(), dir_panel.get_left() + DOWN * 0.55, buff=0.15, stroke_color=COLOR_TX)
        arr_p = Arrow(dir_panel.get_right(), proto_panel.get_left(), buff=0.15, stroke_color=COLOR_BRIDGE)

        self.play(
            FadeIn(cpu0),
            FadeIn(cpu1),
            FadeIn(dir_panel),
            FadeIn(proto_panel),
            GrowArrow(arr_c0),
            GrowArrow(arr_c1),
            GrowArrow(arr_p),
            run_time=1.0,
        )
        self._wait_for_speech(t0, d0, silent_wait=0.2)

        # Simulate concurrent packet arrivals from both CPU cores
        t1, d1 = self._speak(
            "When Core Zero receives a TCP packet and Core One sends a UDP packet together, "
            "both directional totals and protocol buckets update safely in a single atomic step."
        )
        p_tcp = make_packet("TCP", "1500B").move_to(cpu0.get_right())
        p_udp = make_packet("UDP", "512B").move_to(cpu1.get_right())
        self.play(FadeIn(p_tcp), FadeIn(p_udp), run_time=0.25)
        self.play(
            p_tcp.animate.move_to(row_rx_p.get_left() + LEFT * 0.1),
            p_udp.animate.move_to(row_tx_p.get_left() + LEFT * 0.1),
            run_time=0.7,
        )

        # Update counters atomically
        new_rx_p = make_counter_row("rx_packets", "101", COLOR_RX, width=3.9).move_to(row_rx_p)
        new_tx_p = make_counter_row("tx_packets", "81", COLOR_TX, width=3.9).move_to(row_tx_p)
        new_rx_b = make_counter_row("rx_bytes", "143,500", COLOR_RX, width=3.9).move_to(row_rx_b)
        new_tx_b = make_counter_row("tx_bytes", "96,512", COLOR_TX, width=3.9).move_to(row_tx_b)
        new_tcp = make_counter_row("TCP", "111 pkts", COLOR_TCP, width=3.6).move_to(row_tcp)
        new_udp = make_counter_row("UDP", "53 pkts", COLOR_UDP, width=3.6).move_to(row_udp)

        self.play(
            FadeOut(p_tcp),
            FadeOut(p_udp),
            Transform(row_rx_p, new_rx_p),
            Transform(row_tx_p, new_tx_p),
            Transform(row_rx_b, new_rx_b),
            Transform(row_tx_b, new_tx_b),
            Transform(row_tcp, new_tcp),
            Transform(row_udp, new_udp),
            run_time=0.7,
        )
        self.play(
            Indicate(row_rx_p, color=COLOR_RX, scale_factor=1.04),
            Indicate(row_tx_p, color=COLOR_TX, scale_factor=1.04),
            Indicate(row_tcp, color=COLOR_TCP, scale_factor=1.04),
            Indicate(row_udp, color=COLOR_UDP, scale_factor=1.04),
            run_time=0.55,
        )

        callout = self._swap_callout(
            callout,
            "No heavy locks needed in the packet path — atomic64_inc() and atomic64_add() keep updates fast and safe.",
            accent_color=COLOR_BRIDGE,
        )
        self._wait_for_speech(t1, d1, silent_wait=1.2)

    # ------------------------------------------------------------------
    # Chapter 4: Periodic Sampling Timer & Rate Calculation
    # ------------------------------------------------------------------
    def play_sampling_timer(self) -> None:
        header = make_header(
            "Chapter 4  |  Stopwatch & Speedometer",
            "Periodic Sampling Timer (timer_list)",
            "netstats_timer.c turns raw totals into live Packets/sec and Bytes/sec",
        )
        callout = make_callout(
            "Total counts alone don't show speed — a kernel timer wakes up every 1000 ms (250-5000 ms) to compute rates.",
            accent_color=COLOR_BRIDGE,
        )
        t0, d0 = self._speak(
            "Counting total packets tells you how much traffic passed, not how fast it is moving right now. "
            "So a kernel timer wakes up once every second by default, compares current totals to the previous tick, "
            "and calculates live packets per second and bytes per second."
        )
        self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(callout, shift=UP * 0.2), run_time=0.7)

        # Left: Visual Stopwatch
        dial = Circle(
            radius=1.18,
            stroke_color=COLOR_BRIDGE,
            stroke_width=3.5,
            fill_color=PANEL_DARK,
            fill_opacity=0.95,
        ).move_to(LEFT * 4.85 + UP * 0.15)
        center_dot = Dot(dial.get_center(), radius=0.07, color=COLOR_BRIDGE)
        hand = Line(
            dial.get_center(),
            dial.get_center() + UP * 0.86,
            stroke_color=COLOR_RX,
            stroke_width=4.0,
        )
        ticks = VGroup(
            *[
                Line(
                    dial.get_center() + 0.98 * (math.cos(a) * RIGHT + math.sin(a) * UP),
                    dial.get_center() + 1.13 * (math.cos(a) * RIGHT + math.sin(a) * UP),
                    stroke_color=TEXT_MUTED,
                    stroke_width=2.0,
                )
                for a in [k * TAU / 12 for k in range(12)]
            ]
        )
        timer_caption = Text("timer_list\n1000 ms", font=FONT_MONO, font_size=15, color=COLOR_BRIDGE)
        timer_caption.next_to(dial, DOWN, buff=0.22)
        stopwatch = VGroup(dial, ticks, hand, center_dot, timer_caption)

        # Center: Delta & Rate Math Card
        formula_card = make_code_card(
            "netstats_timer_callback()",
            [
                "delta_pkts  = curr - prev",
                "delta_bytes = curr - prev",
                "",
                "rx_pps = (delta_pkts * 1000) / interval",
                "rx_bps = (delta_bytes * 1000) / interval",
                "",
                "sample_seq++",
            ],
            width=4.55,
            accent_color=COLOR_RX,
            font_size=13,
        ).move_to(LEFT * 0.35 + UP * 0.10)

        # Right: Output Snapshot Card
        snap_card = make_code_card(
            "latest_snapshot",
            [
                "sample_seq : #41",
                "interval_ms: 1000",
                "rx_pps     : 210 pkt/s",
                "tx_pps     : 210 pkt/s",
                "rx_bps     : 120 KB/s",
                "tx_bps     : 120 KB/s",
            ],
            width=3.35,
            accent_color=COLOR_KERNEL,
            font_size=13,
        ).move_to(RIGHT * 4.55 + UP * 0.10)

        arr_t1 = Arrow(dial.get_right(), formula_card.get_left(), buff=0.14, stroke_color=COLOR_BRIDGE)
        arr_t2 = Arrow(formula_card.get_right(), snap_card.get_left(), buff=0.14, stroke_color=COLOR_KERNEL)

        self.play(
            FadeIn(stopwatch),
            FadeIn(formula_card),
            FadeIn(snap_card),
            GrowArrow(arr_t1),
            GrowArrow(arr_t2),
            run_time=1.0,
        )

        # Sweep the stopwatch hand a full revolution and update snapshot to #42
        sweep_arc = Arc(
            radius=1.18,
            start_angle=PI / 2,
            angle=-TAU,
            stroke_color=COLOR_RX,
            stroke_width=4.5,
        ).move_to(dial.get_center())

        self.play(
            ShowCreation(sweep_arc),
            AnimationGroup(
                hand.animate.rotate(-PI, about_point=dial.get_center()),
                run_time=0.6,
            ),
            run_time=1.2,
        )
        self.play(
            hand.animate.rotate(-PI, about_point=dial.get_center()),
            FadeOut(sweep_arc),
            run_time=0.6,
        )

        updated_snap = make_code_card(
            "latest_snapshot",
            [
                "sample_seq : #42",
                "interval_ms: 1000",
                "rx_pps     : 440 pkt/s",
                "tx_pps     : 440 pkt/s",
                "rx_bps     : 241 KB/s",
                "tx_bps     : 241 KB/s",
            ],
            width=3.35,
            accent_color=COLOR_KERNEL,
            font_size=13,
        ).move_to(snap_card.get_center())

        # Pulse wakeup ring
        wake_ring = Circle(
            radius=0.5,
            stroke_color=COLOR_BRIDGE,
            stroke_width=3.0,
        ).move_to(snap_card.get_center())
        wake_label = Text(
            "wake_up_interruptible(&waitq)",
            font=FONT_MONO,
            font_size=15,
            color=COLOR_BRIDGE,
            weight="BOLD",
        ).next_to(snap_card, DOWN, buff=0.28)

        self.play(
            Transform(snap_card, updated_snap),
            Indicate(formula_card, color=COLOR_RX, scale_factor=1.03),
            run_time=0.6,
        )
        self.play(
            FadeIn(wake_label),
            wake_ring.animate.scale(4.2).set_stroke(opacity=0),
            run_time=0.85,
        )
        self.remove(wake_ring)
        self._wait_for_speech(t0, d0, silent_wait=0.2)

        t1, d1 = self._speak(
            "Each tick saves a fresh snapshot, bumps the sequence number, "
            "and wakes up any listening programs waiting for new data."
        )
        callout = self._swap_callout(
            callout,
            "Each tick saves a fresh snapshot, increments sample_seq, and rings a bell to wake waiting readers.",
            accent_color=COLOR_KERNEL,
        )
        self._wait_for_speech(t1, d1, silent_wait=1.2)

    # ------------------------------------------------------------------
    # Chapter 5: Character Device Bridge (/dev/netstats & IOCTL ABI)
    # ------------------------------------------------------------------
    def play_char_device_bridge(self) -> None:
        header = make_header(
            "Chapter 5  |  The Ticket Window",
            "Character Device Interface (/dev/netstats)",
            "netstats_device.c & include/netstats_uapi.h bridge Kernel Space to User Space",
        )
        callout = make_callout(
            "User apps can't read kernel memory directly — /dev/netstats acts as a safe service window.",
            accent_color=COLOR_BRIDGE,
        )
        t0, d0 = self._speak(
            "Regular programs are not allowed to read kernel memory directly. "
            "Instead, NetStats exposes a virtual file at slash dev slash netstats, acting like a safe service window."
        )
        self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(callout, shift=UP * 0.2), run_time=0.7)

        # Left side: User Space <-> /dev/netstats <-> Kernel Space
        boundary = make_boundary_line(y=0.0, width=6.6, label_text=None, gap_width=5.05).move_to(LEFT * 2.9)

        user_app = make_box(
            "User Space App",
            "Python Backend / C CLI",
            width=4.2,
            height=1.05,
            stroke_color=COLOR_USER,
            title_color=COLOR_RX,
        ).move_to(LEFT * 2.9 + UP * 1.65)

        dev_window = make_box(
            "/dev/netstats",
            "mode 0660  |  read() / poll() / ioctl()",
            width=4.8,
            height=1.05,
            stroke_color=COLOR_BRIDGE,
            fill_color=PANEL_DARK,
            title_color=COLOR_BRIDGE,
            mono_subtitle=True,
            subtitle_size=13,
        ).move_to(LEFT * 2.9)

        kernel_drv = make_box(
            "netstats_device.c",
            "copy_to_user()  &  wait_queue",
            width=4.2,
            height=1.05,
            stroke_color=COLOR_KERNEL,
            title_color=COLOR_KERNEL,
            mono_subtitle=True,
            subtitle_size=13,
        ).move_to(LEFT * 2.9 + DOWN * 1.65)

        req_arrow = Arrow(
            user_app.get_bottom() + LEFT * 0.7,
            dev_window.get_top() + LEFT * 0.7,
            buff=0.08,
            stroke_color=COLOR_TX,
        )
        req_arrow_2 = Arrow(
            dev_window.get_bottom() + LEFT * 0.7,
            kernel_drv.get_top() + LEFT * 0.7,
            buff=0.08,
            stroke_color=COLOR_TX,
        )
        resp_arrow = Arrow(
            kernel_drv.get_top() + RIGHT * 0.7,
            dev_window.get_bottom() + RIGHT * 0.7,
            buff=0.08,
            stroke_color=COLOR_KERNEL,
        )
        resp_arrow_2 = Arrow(
            dev_window.get_top() + RIGHT * 0.7,
            user_app.get_bottom() + RIGHT * 0.7,
            buff=0.08,
            stroke_color=COLOR_KERNEL,
        )

        # Right side: IOCTL list & ABI struct card
        ioctl_card = make_code_card(
            "4 IOCTL Commands (netstats_uapi.h)",
            [
                "NETSTATS_IOC_GET_STATS    -> snapshot",
                "NETSTATS_IOC_GET_INFO     -> version/limits",
                "NETSTATS_IOC_RESET_STATS  -> zero counters",
                "NETSTATS_IOC_SET_INTERVAL -> 250..5000 ms",
            ],
            width=5.4,
            accent_color=COLOR_BRIDGE,
            font_size=13,
        ).move_to(RIGHT * 3.35 + UP * 1.15)

        abi_card = make_code_card(
            "struct netstats_snapshot (152 bytes)",
            [
                "u32 version, interval_ms",
                "u64 timestamp_ns, sample_seq",
                "cumulative: rx/tx + tcp/udp/icmp/other",
                "rates     : rx_pps, tx_pps, rx_bps, tx_bps",
            ],
            width=5.4,
            accent_color=COLOR_RX,
            font_size=13,
        ).move_to(RIGHT * 3.35 + DOWN * 1.15)

        self.play(
            ShowCreation(boundary),
            FadeIn(user_app),
            FadeIn(dev_window),
            FadeIn(kernel_drv),
            GrowArrow(req_arrow),
            GrowArrow(req_arrow_2),
            GrowArrow(resp_arrow),
            GrowArrow(resp_arrow_2),
            run_time=1.0,
        )
        self.play(FadeIn(ioctl_card, shift=LEFT * 0.2), FadeIn(abi_card, shift=LEFT * 0.2), run_time=0.8)
        self._wait_for_speech(t0, d0, silent_wait=0.2)

        # Animate a GET_STATS request going down and 152B binary payload returning up
        t1, d1 = self._speak(
            "Apps send ioctl commands to fetch stats, reset counters, or change the timer interval, "
            "and receive an exact 152-byte binary snapshot copied safely across the boundary."
        )
        req_dot = Dot(user_app.get_bottom() + LEFT * 0.7, radius=0.10, color=COLOR_TX)
        resp_dot = Dot(kernel_drv.get_top() + RIGHT * 0.7, radius=0.10, color=COLOR_KERNEL)

        self.play(FadeIn(req_dot), Indicate(ioctl_card, color=COLOR_BRIDGE, scale_factor=1.03), run_time=0.45)
        self.play(req_dot.animate.move_to(kernel_drv.get_top() + LEFT * 0.7), run_time=0.65)
        self.play(FadeOut(req_dot), FadeIn(resp_dot), Indicate(abi_card, color=COLOR_RX, scale_factor=1.03), run_time=0.45)
        self.play(resp_dot.animate.move_to(user_app.get_bottom() + RIGHT * 0.7), run_time=0.65)
        self.play(FadeOut(resp_dot), run_time=0.25)

        callout = self._swap_callout(
            callout,
            "Both C and Python agree on the exact 152-byte binary layout in netstats_uapi.h for fast, zero-parsing transfer.",
            accent_color=COLOR_RX,
        )
        self._wait_for_speech(t1, d1, silent_wait=1.2)

    # ------------------------------------------------------------------
    # Chapter 6: Full-Stack Pipeline (CLI, Backend, Dashboard, Traffic Gen)
    # ------------------------------------------------------------------
    def play_full_stack_pipeline(self) -> None:
        header = make_header(
            "Chapter 6  |  End-to-End System",
            "From Kernel Bytes to Live Charts",
            "How tools/, backend/, and dashboard/ turn /dev/netstats into observability",
        )
        callout = make_callout(
            "The Python backend unpacks binary structs, caches 60 samples, and serves JSON to the live web dashboard.",
            accent_color=COLOR_USER,
        )
        t0, d0 = self._speak(
            "From slash dev slash netstats, the Python backend unpacks those binary snapshots, "
            "keeps a rolling history of sixty samples, and serves a JSON API on port 8080 for the web dashboard."
        )
        self.play(FadeIn(header, shift=DOWN * 0.2), FadeIn(callout, shift=UP * 0.2), run_time=0.7)

        # Main 4-stage pipeline
        stage_kernel = make_box(
            "Kernel Module",
            "/dev/netstats",
            width=2.50,
            height=1.28,
            stroke_color=COLOR_KERNEL,
            title_color=COLOR_KERNEL,
            title_size=18,
            mono_subtitle=True,
        ).move_to(LEFT * 4.85 + UP * 0.65)

        stage_client = make_box(
            "Python Backend",
            "kernel_client + api.py\n(60-sample ring buffer)",
            width=2.60,
            height=1.28,
            stroke_color=COLOR_USER,
            title_color=COLOR_RX,
            title_size=18,
            subtitle_size=13,
        ).move_to(LEFT * 1.62 + UP * 0.65)

        stage_api = make_box(
            "HTTP JSON API",
            "server.py (:8080)\n/api/stats  /api/history",
            width=2.60,
            height=1.28,
            stroke_color=COLOR_BRIDGE,
            title_color=COLOR_BRIDGE,
            title_size=18,
            subtitle_size=13,
            mono_subtitle=True,
        ).move_to(RIGHT * 1.62 + UP * 0.65)

        stage_dash = make_box(
            "Web Dashboard",
            "HTML5 Canvas Charts\n& Protocol Donut",
            width=2.50,
            height=1.28,
            stroke_color=COLOR_RX,
            title_color=TEXT_PRIMARY,
            title_size=18,
            subtitle_size=13,
        ).move_to(RIGHT * 4.85 + UP * 0.65)

        p_arr1 = Arrow(stage_kernel.get_right(), stage_client.get_left(), buff=0.10, stroke_color=COLOR_KERNEL)
        p_arr2 = Arrow(stage_client.get_right(), stage_api.get_left(), buff=0.10, stroke_color=COLOR_USER)
        p_arr3 = Arrow(stage_api.get_right(), stage_dash.get_left(), buff=0.10, stroke_color=COLOR_BRIDGE)

        self.play(
            LaggedStart(
                FadeIn(stage_kernel, shift=UP * 0.15),
                FadeIn(stage_client, shift=UP * 0.15),
                FadeIn(stage_api, shift=UP * 0.15),
                FadeIn(stage_dash, shift=UP * 0.15),
                lag_ratio=0.18,
            ),
            LaggedStart(GrowArrow(p_arr1), GrowArrow(p_arr2), GrowArrow(p_arr3), lag_ratio=0.22),
            run_time=1.3,
        )

        # Supporting tools row
        traffic_box = make_box(
            "Traffic Generator",
            "tools/traffic_gen.py (TCP/UDP/ICMP)",
            width=4.3,
            height=1.05,
            stroke_color=COLOR_ICMP,
            title_color=COLOR_ICMP,
            title_size=18,
            subtitle_size=13,
            mono_subtitle=True,
        ).move_to(LEFT * 3.25 + DOWN * 1.65)

        cli_box = make_box(
            "Direct C CLI Debugger",
            "tools/netstats_cli (--stats / --watch)",
            width=4.3,
            height=1.05,
            stroke_color=COLOR_TX,
            title_color=COLOR_TX,
            title_size=18,
            subtitle_size=13,
            mono_subtitle=True,
        ).move_to(RIGHT * 2.65 + DOWN * 1.65)

        arr_traffic = Arrow(
            traffic_box.get_top() + LEFT * 0.9,
            stage_kernel.get_bottom() + LEFT * 0.3,
            buff=0.12,
            stroke_color=COLOR_ICMP,
        )
        arr_cli = Arrow(
            stage_kernel.get_bottom() + RIGHT * 0.6,
            cli_box.get_left(),
            buff=0.14,
            stroke_color=COLOR_TX,
        )

        self.play(
            FadeIn(traffic_box, shift=UP * 0.15),
            FadeIn(cli_box, shift=UP * 0.15),
            GrowArrow(arr_traffic),
            GrowArrow(arr_cli),
            run_time=0.95,
        )
        self._wait_for_speech(t0, d0, silent_wait=0.2)

        # Animate live data flow pulse from traffic_gen -> kernel -> backend -> API -> dashboard
        t1, d1 = self._speak(
            "A local traffic generator feeds test packets into the kernel, a C CLI lets you debug directly in the terminal, "
            "and the browser draws live throughput and protocol charts — all safely inside a Vagrant virtual machine."
        )
        flow_dot = Dot(traffic_box.get_top() + LEFT * 0.9, radius=0.11, color=COLOR_ICMP)
        self.play(FadeIn(flow_dot), run_time=0.2)
        self.play(flow_dot.animate.move_to(stage_kernel.get_center()).set_color(COLOR_KERNEL), run_time=0.55)
        self.play(Indicate(stage_kernel, color=COLOR_KERNEL, scale_factor=1.04), run_time=0.3)
        self.play(flow_dot.animate.move_to(stage_client.get_center()).set_color(COLOR_RX), run_time=0.55)
        self.play(flow_dot.animate.move_to(stage_api.get_center()).set_color(COLOR_BRIDGE), run_time=0.5)
        self.play(flow_dot.animate.move_to(stage_dash.get_center()).set_color(COLOR_RX), run_time=0.5)
        self.play(Indicate(stage_dash, color=COLOR_RX, scale_factor=1.06), FadeOut(flow_dot), run_time=0.45)

        # Draw a mini live throughput sparkline below the dashboard box
        spark_points: List[Tuple[float, float]] = [
            (3.6, -0.30),
            (3.9, -0.25),
            (4.2, -0.05),
            (4.5, -0.18),
            (4.8, 0.05),
            (5.1, -0.02),
            (5.4, 0.12),
            (5.7, 0.00),
            (6.0, 0.15),
        ]
        sparkline = VMobject(stroke_color=COLOR_RX, stroke_width=3.0)
        sparkline.set_points_as_corners([RIGHT * x + UP * (y - 0.50) for x, y in spark_points])
        spark_label = Text("Live Mbps & PPS", font=FONT_MONO, font_size=13, color=COLOR_RX)
        spark_label.next_to(sparkline, DOWN, buff=0.12)

        self.play(ShowCreation(sparkline), FadeIn(spark_label), run_time=0.8)

        callout = self._swap_callout(
            callout,
            "All safely isolated inside a Vagrant Ubuntu VM — build, load, stream live stats, and unload cleanly.",
            accent_color=COLOR_KERNEL,
        )
        self._wait_for_speech(t1, d1, silent_wait=1.5)


class IntroScene(NetStatsBaseScene):
    """Chapter 1: Big Picture (User Space vs Kernel Space)."""

    def construct(self) -> None:
        self.play_intro()


class KernelHooksScene(NetStatsBaseScene):
    """Chapter 2: Netfilter Traffic Watchers."""

    def construct(self) -> None:
        self.play_kernel_hooks()


class AtomicCountersScene(NetStatsBaseScene):
    """Chapter 3: Concurrency-Safe Atomic Counters."""

    def construct(self) -> None:
        self.play_atomic_counters()


class SamplingTimerScene(NetStatsBaseScene):
    """Chapter 4: Periodic Sampling Timer & Rate Calculation."""

    def construct(self) -> None:
        self.play_sampling_timer()


class CharDeviceBridgeScene(NetStatsBaseScene):
    """Chapter 5: Character Device (/dev/netstats) & IOCTL ABI."""

    def construct(self) -> None:
        self.play_char_device_bridge()


class FullStackPipelineScene(NetStatsBaseScene):
    """Chapter 6: End-to-End Full-Stack Pipeline."""

    def construct(self) -> None:
        self.play_full_stack_pipeline()


class NetStatsFullExplainer(NetStatsBaseScene):
    """Complete end-to-end NetStats explainer animation (all 6 chapters)."""

    def construct(self) -> None:
        # Title card
        title = Text("NetStats", font=FONT_SANS, font_size=64, color=COLOR_RX, weight="BOLD")
        subtitle = Text(
            "How a Linux Kernel Network Monitor Works",
            font=FONT_SANS,
            font_size=28,
            color=TEXT_PRIMARY,
        )
        tagline = Text(
            "Netfilter Hooks  •  Atomic Counters  •  Kernel Timer  •  /dev/netstats  •  Live Dashboard",
            font=FONT_MONO,
            font_size=15,
            color=TEXT_SECONDARY,
        )
        intro_group = VGroup(title, subtitle, tagline).arrange(DOWN, buff=0.35)
        t_open, d_open = self._speak(
            "Welcome to NetStats. Let's walk through how this Linux kernel network monitor works, "
            "from raw packets inside the kernel all the way to live charts in your browser."
        )
        self.play(
            FadeIn(title, shift=UP * 0.2),
            FadeIn(subtitle, shift=UP * 0.15),
            FadeIn(tagline),
            run_time=1.0,
        )
        self._wait_for_speech(t_open, d_open, silent_wait=1.3)
        self._clear_stage()

        chapters = [
            self.play_intro,
            self.play_kernel_hooks,
            self.play_atomic_counters,
            self.play_sampling_timer,
            self.play_char_device_bridge,
            self.play_full_stack_pipeline,
        ]
        for chapter in chapters:
            chapter()
            self._clear_stage()

        # Closing card
        end_title = Text("NetStats — Complete Architecture", font=FONT_SANS, font_size=38, color=COLOR_KERNEL, weight="BOLD")
        end_sub = Text(
            "Fast kernel packet counting  ->  /dev/netstats  ->  Real-time observability",
            font=FONT_MONO,
            font_size=18,
            color=TEXT_PRIMARY,
        )
        end_group = VGroup(end_title, end_sub).arrange(DOWN, buff=0.30)
        t_end, d_end = self._speak(
            "That is NetStats: fast kernel packet counting, exposed through slash dev slash netstats, "
            "powering real-time network observability."
        )
        self.play(FadeIn(end_group, scale=0.95), run_time=0.9)
        self._wait_for_speech(t_end, d_end, pad=0.6, silent_wait=1.5)
