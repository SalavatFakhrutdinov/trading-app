from __future__ import annotations

from datetime import datetime, timezone

from app.domain.enums import SignalDirection
from app.domain.market import MarketState
from app.domain.signal import Signal
from app.notifications.telegram.image_renderer import ImageRenderer


def test_image_renderer_renders_when_data_is_available_and_graceful_when_not() -> None:
    renderer = ImageRenderer()
    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=110,
        low=90,
        close=105,
        volume=1000,
    )
    signal = Signal(
        symbol="ETHUSDT",
        timestamp=market.timestamp,
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={},
        setup_tags=[],
    )
    rendered = renderer.render_signal_chart(market=market, signal=signal)
    missing = renderer.render_signal_chart(market=None, signal=signal)

    assert rendered is not None
    assert rendered.filename == "chart.svg"
    assert rendered.image_bytes.startswith(b"<svg")
    assert missing is None
    assert renderer.render_signal_chart(
        market=market.model_copy(update={"high": 100, "low": 100}),
        signal=signal,
    ) is None
