import datetime

from pydantic import BaseModel

# {ts: {client_uuid: {pool_id: {metric_name: count}}}}
MetricCountersPayload = dict[str, dict[str, dict[str, dict[str, int]]]]


class MetricCountersInserted(BaseModel):
    inserted: int


class MetricCountersDataPoint(BaseModel):
    time_period: datetime.datetime
    count: int


class MetricCountersMeta(BaseModel):
    group_by: str
    time_from: datetime.datetime
    time_to: datetime.datetime


class MetricCountersShow(BaseModel):
    meta: MetricCountersMeta
    data: list[MetricCountersDataPoint]
