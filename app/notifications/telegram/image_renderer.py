"""Simple local image rendering for Telegram notifications.

This is a convenience renderer only. It is not a charting subsystem and
gracefully returns no image when inputs are insufficient.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.market import MarketState
from app.domain.signal import Signal


@dataclass(frozen=True, slots=True)
class RenderedImage:
    image_bytes: bytes
    filename: str
    mime_type: str


class ImageRenderer:
    """Produce a compact SVG chart-style snapshot when enough data exists.

    Rendering is optional notification convenience only. It is not part of the
    core pipeline, not a charting subsystem, and not a decision input.
    """

    def render_signal_chart(
        self,
        *,
        market: MarketState | None,
        signal: Signal | None = None,
    ) -> RenderedImage | None:
        """Render a small notification image or return ``None`` when unavailable."""

        if market is None:
            return None

        width = 360
        height = 180
        high = market.high
        low = market.low
        if high <= low:
            return None

        def y(price: float) -> float:
            ratio = (price - low) / (high - low)
            return height - (ratio * (height - 20)) - 10

        entries = []
        if signal is not None:
            entries = [
                ("Entry", signal.entry_price, "#1f77b4"),
                ("SL", signal.stop_loss, "#d62728"),
                ("TP", signal.take_profit, "#2ca02c"),
            ]

        lines = "".join(
            f"<line x1='40' x2='{width - 20}' y1='{y(price):.1f}' y2='{y(price):.1f}' stroke='{color}' stroke-width='2' />"
            f"<text x='{width - 90}' y='{y(price) - 4:.1f}' font-size='12' fill='{color}'>{label}</text>"
            for label, price, color in entries
        )
        svg = (
            f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}'>"
            "<rect width='100%' height='100%' fill='white'/>"
            f"<text x='20' y='20' font-size='14' fill='black'>{market.symbol} {market.timeframe}</text>"
            f"<line x1='80' x2='80' y1='{y(market.low):.1f}' y2='{y(market.high):.1f}' stroke='black' stroke-width='2' />"
            f"<rect x='60' y='{min(y(market.open), y(market.close)):.1f}' width='40' "
            f"height='{max(abs(y(market.close) - y(market.open)), 2):.1f}' fill='#4c78a8' />"
            f"{lines}"
            "</svg>"
        )
        return RenderedImage(image_bytes=svg.encode("utf-8"), filename="chart.svg", mime_type="image/svg+xml")
