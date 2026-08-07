import datetime
import uuid

from sqlalchemy import DateTime, Index, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class MetricCounter(Base):
    __tablename__ = "metric_counters"
    __table_args__ = (
        Index(
            "index_metric_counters_on_client_uuid_and_pool_id_and_minute_ts",
            "client_uuid",
            "pool_id",
            "minute_ts",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    pool_id: Mapped[int]
    minute_ts: Mapped[datetime.datetime] = mapped_column(DateTime())
    requests: Mapped[int] = mapped_column(default=0, server_default="0")
    landing: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_total: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_captcha_requested: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_landing_token_expire: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_token_allow_with_captcha: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_token_block_captcha: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_scam: Mapped[int] = mapped_column(default=0, server_default="0")
    api_analyze_scam: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_token_block_signals: Mapped[int] = mapped_column(default=0, server_default="0")
    api_analyze_block_token_signals: Mapped[int] = mapped_column(default=0, server_default="0")
    api_analyze_block_token_behavior: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_block_ua: Mapped[int] = mapped_column(default=0, server_default="0")
    api_register_block_tls: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(), server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(), server_default=func.now(), onupdate=func.now()
    )
    client_uuid: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
